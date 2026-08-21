from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
import pandas as pd
import openai
import os
import json
from google import genai
from google.genai import types


class LLM(ABC):
    def __init__(self, api_key: str):
        self.api_key = api_key
        
    @abstractmethod
    def send_single_api_request() -> str:
        "implementar"
    
    @abstractmethod
    def send_batch_api_request() ->  None:
        "Implementar"
    
    def get_prompts_from_df(df_path: str, column_name: str) -> list[str]:
        file_extension = os.path.splitext(df_path)[1]
        if(file_extension == '.xlsx' or file_extension == '.csv'):
            df = pd.read_excel(df_path)
            prompts = df[column_name].to_list()
            return prompts

class Open_ia_llm(LLM):
    BATCH_ENDPOINT = "/v1/chat/completions"
    BATCH_INPUT_PATH = Path("open_ia_batch_file.jsonl")
    BATCH_INFO_PATH = Path("open_ia_batch_infos.json")
    BATCH_OUTPUT_PATH = Path("open_ia_batch_response.jsonl")

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.client = self.__set_client()

    def __set_client(self) -> openai.OpenAI:
        return openai.OpenAI(api_key=self.api_key)

    @staticmethod
    def _normalize_model_identifier(model_identifier: str) -> str:
        if not model_identifier or not model_identifier.strip():
            raise ValueError("model_identifier não pode ser vazio.")

        return (
            model_identifier.split("/", maxsplit=1)[1]
            if "/" in model_identifier
            else model_identifier
        )

    @staticmethod
    def _validate_prompts(prompts: list[str]) -> None:
        if not isinstance(prompts, list):
            raise TypeError("prompts deve ser uma lista de strings.")

        if not prompts:
            raise ValueError("A lista de prompts não pode estar vazia.")

        invalid_indexes = [
            index
            for index, prompt in enumerate(prompts)
            if not isinstance(prompt, str) or not prompt.strip()
        ]

        if invalid_indexes:
            raise ValueError(
                "Todos os prompts devem ser strings não vazias. "
                f"Índices inválidos: {invalid_indexes[:10]}"
            )

    @staticmethod
    def _save_json(path: str | Path, data: dict[str, Any]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    @staticmethod
    def _read_json(path: str | Path) -> dict[str, Any]:
        with Path(path).open("r", encoding="utf-8") as file:
            return json.load(file)

    def create_jsonl_batch_file(
        self,
        model_identifier: str,
        temperature: float,
        prompts: list[str],
        file_path: str | Path = BATCH_INPUT_PATH,
        max_tokens: int = 4096,
        include_logprobs: bool = True,
        top_logprobs: int | None = 15,
        custom_ids: list[str] | None = None,
        response_format: dict[str, Any] | None = None,
        reasoning_effort: str | None = None,
        max_completion_tokens: int | None = None,
    ) -> Path:
        """Cria entrada Batch para Chat Completions.

        ``reasoning_effort`` é emitido como o parâmetro homônimo da API de
        Chat Completions. Em níveis acima de ``none``, a API não aceita os
        controles de amostragem ``temperature`` e ``logprobs``; portanto eles
        são omitidos automaticamente. ``max_completion_tokens`` deve ser usado
        para modelos de reasoning, pois contabiliza tokens visíveis e de
        reasoning. A ausência dos dois parâmetros novos preserva o contrato
        anterior com ``max_tokens``.
        """
        self._validate_prompts(prompts)
        if custom_ids is not None and (len(custom_ids) != len(prompts) or len(set(custom_ids)) != len(custom_ids) or any(not item for item in custom_ids)):
            raise ValueError("custom_ids deve conter um ID único e não vazio por prompt.")
        if reasoning_effort is not None and reasoning_effort not in {
            "none", "minimal", "low", "medium", "high", "xhigh", "max",
        }:
            raise ValueError("reasoning_effort inválido para Chat Completions.")
        if max_tokens <= 0:
            raise ValueError("max_tokens deve ser positivo.")
        if max_completion_tokens is not None and max_completion_tokens <= 0:
            raise ValueError("max_completion_tokens deve ser positivo.")

        model_name = self._normalize_model_identifier(model_identifier)
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with file_path.open("w", encoding="utf-8") as file:
            for index, prompt in enumerate(prompts):
                body: dict[str, Any] = {
                    "model": model_name,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                }

                if reasoning_effort is None or reasoning_effort == "none":
                    body["temperature"] = temperature
                else:
                    body["reasoning_effort"] = reasoning_effort

                if max_completion_tokens is not None:
                    body["max_completion_tokens"] = max_completion_tokens
                else:
                    body["max_tokens"] = max_tokens

                if include_logprobs and (reasoning_effort is None or reasoning_effort == "none"):
                    body["logprobs"] = True

                    if top_logprobs is not None:
                        body["top_logprobs"] = top_logprobs
                if response_format is not None:
                    body["response_format"] = response_format

                request = {
                    "custom_id": custom_ids[index] if custom_ids is not None else f"request-{index}",
                    "method": "POST",
                    "url": self.BATCH_ENDPOINT,
                    "body": body,
                }

                file.write(json.dumps(request, ensure_ascii=False) + "\n")

        return file_path

    def upload_batch_input_file(self, jsonl_file_path: str | Path) -> Any:
        jsonl_file_path = Path(jsonl_file_path)

        if not jsonl_file_path.exists():
            raise FileNotFoundError(f"Arquivo JSONL não encontrado: {jsonl_file_path}")

        with jsonl_file_path.open("rb") as file:
            return self.client.files.create(
                file=file,
                purpose="batch",
            )

    def create_batch(
        self,
        batch_input_file: Any,
        batch_name: str = "ic-llm",
        batch_info_path: str | Path | None = BATCH_INFO_PATH,
    ) -> Any:
        if not getattr(batch_input_file, "id", None):
            raise ValueError("batch_input_file precisa ter um atributo 'id' válido.")

        batch = self.client.batches.create(
            input_file_id=batch_input_file.id,
            endpoint=self.BATCH_ENDPOINT,
            completion_window="24h",
            metadata={
                "description": batch_name,
            },
        )

        if batch_info_path is not None:
            self._save_json(batch_info_path, batch.model_dump())
        return batch

    def check_batch_status(
        self,
        batch_id: str | None = None,
        batch_info_path: str | Path | None = BATCH_INFO_PATH,
    ) -> Any:
        if batch_id is None:
            if batch_info_path is None:
                raise ValueError("batch_id é obrigatório sem batch_info_path.")
            batch_info = self._read_json(batch_info_path)
            batch_id = batch_info["id"]

        batch_status = self.client.batches.retrieve(batch_id)
        if batch_info_path is not None:
            self._save_json(batch_info_path, batch_status.model_dump())

        return batch_status

    def download_batch_output(
        self,
        batch_id: str | None = None,
        output_path: str | Path | None = BATCH_OUTPUT_PATH,
        batch_info_path: str | Path | None = BATCH_INFO_PATH,
    ) -> list[dict[str, Any]]:
        if batch_id is None:
            if batch_info_path is None:
                raise ValueError("batch_id é obrigatório sem batch_info_path.")
            batch_info = self._read_json(batch_info_path)
            batch_id = batch_info["id"]

        batch = self.client.batches.retrieve(batch_id)

        if batch.status != "completed":
            raise RuntimeError(
                "O batch ainda não foi concluído. "
                f"Status atual: {batch.status}"
            )

        if not batch.output_file_id:
            raise RuntimeError("Batch concluído, mas sem output_file_id disponível.")

        file_response = self.client.files.content(batch.output_file_id)
        output_text = file_response.text

        if output_path is not None:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(output_text, encoding="utf-8")

        return [
            json.loads(line)
            for line in output_text.splitlines()
            if line.strip()
        ]

    @staticmethod
    def extract_answers_from_batch_results(
        results: list[dict[str, Any]],
    ) -> dict[str, str | None]:
        answers: dict[str, str | None] = {}

        for result in results:
            custom_id = result.get("custom_id")

            if not custom_id:
                continue

            if result.get("error") is not None:
                answers[custom_id] = None
                continue

            choices = (
                result.get("response", {})
                .get("body", {})
                .get("choices", [])
            )

            if not choices:
                answers[custom_id] = None
                continue

            answers[custom_id] = choices[0]["message"]["content"]

        return answers

    def send_single_api_request(
        self,
        model_identifier: str,
        userPrompt: str,
        temperature: float,
    ) -> str:
        model_name = self._normalize_model_identifier(model_identifier)

        response = self.client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "user",
                    "content": userPrompt,
                }
            ],
            temperature=temperature,
            max_tokens=8000,
        )

        return response.choices[0].message.content

    def send_batch_api_request(
        self,
        model_identifier: str,
        temperature: float,
        prompts: list[str],
        batch_name: str = "ic-llm",
    ) -> Any:
        jsonl_file_path = self.create_jsonl_batch_file(
            model_identifier=model_identifier,
            temperature=temperature,
            prompts=prompts,
        )

        batch_input_file = self.upload_batch_input_file(jsonl_file_path)

        return self.create_batch(
            batch_input_file=batch_input_file,
            batch_name=batch_name,
        )

class Google_llm(LLM):
    BATCH_INPUT_PATH = Path("google_ia_batch_file.jsonl")
    BATCH_INFO_PATH = Path("google_ia_batch_infos.json")
    BATCH_OUTPUT_PATH = Path("google_ia_batch_output.json")
    BATCH_ERROR_PATH = Path("google_ia_batch_errors.json")

    COMPLETED_STATES = {
        "JOB_STATE_SUCCEEDED",
        "JOB_STATE_FAILED",
        "JOB_STATE_CANCELLED",
        "JOB_STATE_PAUSED",
    }

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.client = self.__set_client()

    def __set_client(self):
        return genai.Client(api_key=self.api_key)

    @staticmethod
    def _normalize_model_identifier(model_identifier: str) -> str:
        if not model_identifier or not model_identifier.strip():
            raise ValueError("model_identifier não pode ser vazio.")

        return (
            model_identifier.split("/", maxsplit=1)[1]
            if "/" in model_identifier
            else model_identifier
        )

    @staticmethod
    def _validate_prompts(prompts: list[str]) -> None:
        if not isinstance(prompts, list):
            raise TypeError("prompts deve ser uma lista de strings.")

        if not prompts:
            raise ValueError("A lista de prompts não pode estar vazia.")

        invalid_indexes = [
            index
            for index, prompt in enumerate(prompts)
            if not isinstance(prompt, str) or not prompt.strip()
        ]

        if invalid_indexes:
            raise ValueError(
                "Todos os prompts devem ser strings não vazias. "
                f"Índices inválidos: {invalid_indexes[:10]}"
            )

    @staticmethod
    def _save_json(path: str | Path, data: Any) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    @staticmethod
    def _read_json(path: str | Path) -> dict[str, Any]:
        with Path(path).open("r", encoding="utf-8") as file:
            return json.load(file)

    def create_jsonl_batch_file(
        self,
        temperature: float,
        prompts: list[str],
        file_path: str | Path = BATCH_INPUT_PATH,
    ) -> Path:
        self._validate_prompts(prompts)

        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with file_path.open("w", encoding="utf-8") as file:
            for index, prompt in enumerate(prompts):
                jsonl = {
                    "key": f"request-{index}",
                    "request": {
                        "contents": [
                            {
                                "role": "user",
                                "parts": [
                                    {
                                        "text": prompt,
                                    }
                                ],
                            }
                        ],
                        "generation_config": {
                            "temperature": temperature,
                            "response_modalities": ["TEXT"],
                        },
                    },
                }
                file.write(json.dumps(jsonl, ensure_ascii=False) + "\n")

        return file_path

    def upload_batch_input_file(
        self,
        json_file_path: str | Path,
        display_name: str = "google-batch-requests",
    ) -> Any:
        json_file_path = Path(json_file_path)

        if not json_file_path.exists():
            raise FileNotFoundError(f"Arquivo JSONL não encontrado: {json_file_path}")

        return self.client.files.upload(
            file=str(json_file_path),
            config=types.UploadFileConfig(
                display_name=display_name,
                mime_type="jsonl",
            ),
        )

    def create_batch(
        self,
        model_identifier: str,
        batch_input_file: Any,
        batch_name: str = "file-upload-job-1",
        batch_info_path: str | Path = BATCH_INFO_PATH,
    ) -> Any:
        model_name = self._normalize_model_identifier(model_identifier)

        file_name = getattr(batch_input_file, "name", None)
        if not file_name:
            raise ValueError("batch_input_file precisa ter um atributo 'name' válido.")

        batch = self.client.batches.create(
            model=model_name,
            src=file_name,
            config={
                "display_name": batch_name,
            },
        )

        raw_data = batch.model_dump() if hasattr(batch, "model_dump") else batch
        self._save_json(batch_info_path, raw_data)
        return batch

    def check_batch_status(
        self,
        batch_name: str | None = None,
        batch_info_path: str | Path = BATCH_INFO_PATH,
    ) -> Any:
        if batch_name is None:
            batch_info = self._read_json(batch_info_path)
            batch_name = batch_info["name"]

        batch_job = self.client.batches.get(name=batch_name)

        raw_data = batch_job.model_dump() if hasattr(batch_job, "model_dump") else batch_job
        self._save_json(batch_info_path, raw_data)

        return batch_job

    def download_batch_output(
        self,
        batch_name: str | None = None,
        output_path: str | Path = BATCH_OUTPUT_PATH,
        error_path: str | Path = BATCH_ERROR_PATH,
        batch_info_path: str | Path = BATCH_INFO_PATH,
    ) -> dict[str, Any]:
        batch_job = self.check_batch_status(
            batch_name=batch_name,
            batch_info_path=batch_info_path,
        )

        state = getattr(batch_job, "state", None)
        if state not in self.COMPLETED_STATES:
            raise RuntimeError(
                "O batch ainda não terminou. "
                f"Estado atual: {state}"
            )

        raw_data = batch_job.model_dump() if hasattr(batch_job, "model_dump") else batch_job

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self._save_json(output_path, raw_data)

        metadata = raw_data.get("metadata", {}) if isinstance(raw_data, dict) else {}

        if state != "JOB_STATE_SUCCEEDED":
            error_payload = {
                "state": state,
                "metadata": metadata,
                "batch_job": raw_data,
            }
            self._save_json(error_path, error_payload)

        return raw_data

    @staticmethod
    def extract_answers_from_batch_results(
        batch_results: dict[str, Any],
    ) -> dict[str, str | None]:
        """
        Extrai respostas de um batch concluído.
        A estrutura exata do payload pode variar por versão do SDK/API,
        então esta função tenta alguns caminhos comuns.
        """
        answers: dict[str, str | None] = {}

        if not isinstance(batch_results, dict):
            return answers

        # Caminho 1: respostas inline em metadata.dest.responses
        metadata = batch_results.get("metadata", {})
        dest = metadata.get("dest", {}) if isinstance(metadata, dict) else {}
        responses = dest.get("responses", []) if isinstance(dest, dict) else []

        for item in responses:
            key = item.get("key")
            response_obj = item.get("response", {})
            if not key:
                continue

            text_value = None

            # Estrutura comum de generateContent
            candidates = response_obj.get("candidates", [])
            if candidates:
                content = candidates[0].get("content", {})
                parts = content.get("parts", [])
                if parts:
                    text_value = parts[0].get("text")

            answers[key] = text_value

        # Caminho 2: fallback genérico se existir outro campo parecido
        if answers:
            return answers

        # Alguns payloads podem ter src/dest mas sem responses inline.
        # Nesse caso, devolvemos vazio e você inspeciona o JSON salvo.
        return answers

    def send_single_api_request(self, model_identifier: str, userPrompt: str, temperature: int):
        model_name = self._normalize_model_identifier(model_identifier)

        contents = [
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(text=userPrompt),
                ],
            ),
        ]

        generate_content_config = types.GenerateContentConfig(
            temperature=temperature,
        )

        response = self.client.models.generate_content(
            model=model_name,
            contents=contents,
            config=generate_content_config,
        )

        return response.text

    def send_batch_api_request(
        self,
        model_identifier: str,
        temperature: float,
        prompts: list[str],
        batch_name: str = "google-batch-job",
    ) -> Any:
        jsonl_file_path = self.create_jsonl_batch_file(
            temperature=temperature,
            prompts=prompts,
        )

        batch_input_file = self.upload_batch_input_file(
            json_file_path=jsonl_file_path,
            display_name=batch_name,
        )

        return self.create_batch(
            model_identifier=model_identifier,
            batch_input_file=batch_input_file,
            batch_name=batch_name,
        )
class Maritaca_llm(LLM):
    BATCH_ENDPOINT = "/v1/chat/completions"
    BATCH_INPUT_PATH = Path("maritaca_batch_file.jsonl")
    BATCH_INFO_PATH = Path("maritaca_batch_infos.json")
    BATCH_OUTPUT_PATH = Path("maritaca_batch_response.jsonl")
    BATCH_ERROR_PATH = Path("maritaca_batch_errors.jsonl")

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.client = self.__set_client()

    def __set_client(self):
        return openai.OpenAI(
            api_key=self.api_key,
            base_url="https://chat.maritaca.ai/api",
        )

    @staticmethod
    def _normalize_model_identifier(model_identifier: str) -> str:
        if not model_identifier or not model_identifier.strip():
            raise ValueError("model_identifier não pode ser vazio.")

        return (
            model_identifier.split("/", maxsplit=1)[1]
            if "/" in model_identifier
            else model_identifier
        )

    @staticmethod
    def _validate_prompts(prompts: list[str]) -> None:
        if not isinstance(prompts, list):
            raise TypeError("prompts deve ser uma lista de strings.")

        if not prompts:
            raise ValueError("A lista de prompts não pode estar vazia.")

        invalid_indexes = [
            index
            for index, prompt in enumerate(prompts)
            if not isinstance(prompt, str) or not prompt.strip()
        ]

        if invalid_indexes:
            raise ValueError(
                "Todos os prompts devem ser strings não vazias. "
                f"Índices inválidos: {invalid_indexes[:10]}"
            )

    @staticmethod
    def _save_json(path: str | Path, data: dict[str, Any]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    @staticmethod
    def _read_json(path: str | Path) -> dict[str, Any]:
        with Path(path).open("r", encoding="utf-8") as file:
            return json.load(file)

    def create_jsonl_batch_file(
        self,
        model_identifier: str,
        temperature: float,
        prompts: list[str],
        file_path: str | Path = BATCH_INPUT_PATH,
        max_tokens: int = 4096,
    ) -> Path:
        self._validate_prompts(prompts)

        model_name = self._normalize_model_identifier(model_identifier)
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with file_path.open("w", encoding="utf-8") as file:
            for index, prompt in enumerate(prompts):
                request = {
                    "custom_id": f"request-{index}",
                    "method": "POST",
                    "url": self.BATCH_ENDPOINT,
                    "body": {
                        "model": model_name,
                        "messages": [
                            {
                                "role": "user",
                                "content": prompt,
                            }
                        ],
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                }
                file.write(json.dumps(request, ensure_ascii=False) + "\n")

        return file_path

    def upload_batch_input_file(self, jsonl_file_path: str | Path) -> Any:
        jsonl_file_path = Path(jsonl_file_path)

        if not jsonl_file_path.exists():
            raise FileNotFoundError(f"Arquivo JSONL não encontrado: {jsonl_file_path}")

        with jsonl_file_path.open("rb") as file:
            return self.client.files.create(
                file=file,
                purpose="batch",
            )

    def create_batch(
        self,
        batch_input_file: Any,
        batch_name: str = "ic-llm",
        completion_window: str = "24h",
        batch_info_path: str | Path = BATCH_INFO_PATH,
    ) -> Any:
        if not getattr(batch_input_file, "id", None):
            raise ValueError("batch_input_file precisa ter um atributo 'id' válido.")

        # Em algumas versões do SDK, batches pode estar em client.beta.batches.
        batches_api = getattr(self.client, "batches", None)
        if batches_api is None and hasattr(self.client, "beta"):
            batches_api = self.client.beta.batches

        if batches_api is None:
            raise RuntimeError("O SDK atual não expõe batches/create.")

        batch = batches_api.create(
            input_file_id=batch_input_file.id,
            endpoint=self.BATCH_ENDPOINT,
            completion_window=completion_window,
            metadata={
                "description": batch_name,
            },
        )

        self._save_json(batch_info_path, batch.model_dump())
        return batch

    def check_batch_status(
        self,
        batch_id: str | None = None,
        batch_info_path: str | Path = BATCH_INFO_PATH,
    ) -> Any:
        if batch_id is None:
            batch_info = self._read_json(batch_info_path)
            batch_id = batch_info["id"]

        batches_api = getattr(self.client, "batches", None)
        if batches_api is None and hasattr(self.client, "beta"):
            batches_api = self.client.beta.batches

        if batches_api is None:
            raise RuntimeError("O SDK atual não expõe batches/retrieve.")

        batch_status = batches_api.retrieve(batch_id)
        self._save_json(batch_info_path, batch_status.model_dump())

        return batch_status

    def cancel_batch(self, batch_id: str) -> Any:
        batches_api = getattr(self.client, "batches", None)
        if batches_api is None and hasattr(self.client, "beta"):
            batches_api = self.client.beta.batches

        if batches_api is None:
            raise RuntimeError("O SDK atual não expõe batches/cancel.")

        return batches_api.cancel(batch_id)

    def list_batches(self, limit: int = 10) -> Any:
        batches_api = getattr(self.client, "batches", None)
        if batches_api is None and hasattr(self.client, "beta"):
            batches_api = self.client.beta.batches

        if batches_api is None:
            raise RuntimeError("O SDK atual não expõe batches/list.")

        return batches_api.list(limit=limit)

    def download_batch_output(
        self,
        batch_id: str | None = None,
        output_path: str | Path = BATCH_OUTPUT_PATH,
        error_path: str | Path = BATCH_ERROR_PATH,
        batch_info_path: str | Path = BATCH_INFO_PATH,
    ) -> dict[str, list[dict[str, Any]]]:
        if batch_id is None:
            batch_info = self._read_json(batch_info_path)
            batch_id = batch_info["id"]

        batch = self.check_batch_status(batch_id=batch_id, batch_info_path=batch_info_path)
        print(batch.status)
        if batch.status != "completed":
            raise RuntimeError(
                "O batch ainda não foi concluído. "
                f"Status atual: {batch.status}"
            )

        results: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []

        if getattr(batch, "output_file_id", None):
            file_response = self.client.files.content(batch.output_file_id)
            output_text = file_response.text

            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(output_text, encoding="utf-8")

            results = [
                json.loads(line)
                for line in output_text.splitlines()
                if line.strip()
            ]

        if getattr(batch, "error_file_id", None):
            error_response = self.client.files.content(batch.error_file_id)
            error_text = error_response.text

            error_path = Path(error_path)
            error_path.parent.mkdir(parents=True, exist_ok=True)
            error_path.write_text(error_text, encoding="utf-8")

            errors = [
                json.loads(line)
                for line in error_text.splitlines()
                if line.strip()
            ]

        return {
            "results": results,
            "errors": errors,
        }

    @staticmethod
    def extract_answers_from_batch_results(
        results: list[dict[str, Any]],
    ) -> dict[str, str | None]:
        answers: dict[str, str | None] = {}

        for result in results:
            custom_id = result.get("custom_id")
            if not custom_id:
                continue

            if result.get("error") is not None:
                answers[custom_id] = None
                continue

            choices = (
                result.get("response", {})
                .get("body", {})
                .get("choices", [])
            )

            if not choices:
                answers[custom_id] = None
                continue

            answers[custom_id] = choices[0]["message"]["content"]

        return answers

    def send_single_api_request(self, model_identifier: str, userPrompt: str, temperature: int):
        model_name = self._normalize_model_identifier(model_identifier)

        response = self.client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "user",
                    "content": userPrompt,
                }
            ],
            temperature=temperature,
            max_tokens=8000,
        )

        return response.choices[0].message.content

    def send_batch_api_request(
        self,
        model_identifier: str,
        temperature: float,
        prompts: list[str],
        batch_name: str = "ic-llm",
        completion_window: str = "24h",
    ) -> Any:
        jsonl_file_path = self.create_jsonl_batch_file(
            model_identifier=model_identifier,
            temperature=temperature,
            prompts=prompts,
        )

        batch_input_file = self.upload_batch_input_file(jsonl_file_path)

        return self.create_batch(
            batch_input_file=batch_input_file,
            batch_name=batch_name,
            completion_window=completion_window,
        )
        
        
 
