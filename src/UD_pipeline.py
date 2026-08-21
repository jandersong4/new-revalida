#!/usr/bin/env python3
"""Extract Revalida question statements and annotate them with UDPipe."""

from __future__ import annotations

import ssl
import argparse
import concurrent.futures
import csv
import http.client
import json
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


EXPECTED_YEARS = (2011, 2012, 2013, 2014, 2015, 2016, 2017, 2020, 2021, 2022, 2023, 2024, 2025) #Podemos mudar para usar todas as provas encontradas e não os anos
EXPECTED_QUESTIONS_PER_YEAR = 100 #Usar o tamanho dos csvs e não uma quantidade fixa de questões
MIN_SENTENCE_LENGTH = 3 #??

REPO_ROOT = Path(__file__).resolve().parents[1] #path relativo da pasta do projeto (No meu caso -> /home/janderson/Documentos/new-revalida)
PROJECT_DIR = Path(__file__).resolve().parent #path relativo da pasta de outut (No meu caso -> /home/janderson/Documentos/new-revalida/src)
DEFAULT_JSON_DIR = REPO_ROOT / "data" / "json-questions" # Diretorio do JSON com as questões parseadas
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "outputs" # pasta de output dos conllu
DEFAULT_LEGACY_TXT_DIR = REPO_ROOT / "revalida_analise_ling" / "Frases_prova_ano(txt)" # Diretorio legado com os txt
DEFAULT_UDPIPE_MODEL = "portuguese-porttinari-ud-2.17-251125" # Modelo a ser usado
DEFAULT_UDPIPE_SERVER = "https://lindat.mff.cuni.cz/services/udpipe/api" # Servidor UDpipe
DEFAULT_REQUEST_RETRIES = 4 # Quantidades de retentativas

# class PipelineError(RuntimeError):
#     """Raised when the extraction or annotation pipeline cannot continue."""

# @dataclass(frozen=True)
# class QuestionRecord:
#     year: int
#     question_number: int
#     question_id: str
#     statement_raw: str
#     statement_normalized: str

# #conteiner que guarda info de cada frase individual extraida das questões
# @dataclass(frozen=True)
# class SentenceRecord:
#     year: int
#     question_number: int
#     question_id: str
#     sentence_index: int
#     sent_id: str
#     text_raw: str
#     text_clean: str

# #função permite que script receba parâmetros diretamente do terminal(???)
# def parse_args() -> argparse.Namespace:
#     parser = argparse.ArgumentParser(
#         description=(
#             "Extract Revalida question statements, write sentence files, "
#             "and generate validated CoNLL-U with UDPipe."
#         )
#     )
#     parser.add_argument("--json-dir", type=Path, default=DEFAULT_JSON_DIR)
#     parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
#     parser.add_argument("--legacy-txt-dir", type=Path, default=DEFAULT_LEGACY_TXT_DIR)
#     parser.add_argument("--udpipe-model", default=DEFAULT_UDPIPE_MODEL)
#     parser.add_argument("--udpipe-server", default=DEFAULT_UDPIPE_SERVER)
#     parser.add_argument("--request-workers", type=int, default=4)
#     parser.add_argument("--request-retries", type=int, default=DEFAULT_REQUEST_RETRIES)
#     parser.add_argument("--years", type=int, nargs="+", default=list(EXPECTED_YEARS))
#     parser.add_argument(
#         "--skip-udpipe",
#         action="store_true",
#         help=(
#             "Write txt and metadata only. UDPipe online tokenization is still used; "
#             "CoNLL-U generation, tagging, parsing, and validation are skipped."
#         ),
#     )
#     return parser.parse_args()

# #retorna texto normalizado(limpo)
# def normalize_statement(text: str) -> str:
#     text = re.sub(r"\[image_box\]|image_box", " ", text, flags=re.IGNORECASE)
#     text = text.replace("\n", " ")
#     return re.sub(r"\s+", " ", text).strip()


# def load_questions(json_path: Path) -> list[dict]:
#     if not json_path.exists():
#         raise PipelineError(f"JSON file not found: {json_path}")

#     with json_path.open("r", encoding="utf-8") as file_obj:
#         data = json.load(file_obj)

#     questions = data.get("questions") if isinstance(data, dict) else data
#     if not isinstance(questions, list):
#         raise PipelineError(f"Expected a list of questions in {json_path}")

#     if len(questions) != EXPECTED_QUESTIONS_PER_YEAR:
#         raise PipelineError(
#             f"{json_path.name} has {len(questions)} questions; expected {EXPECTED_QUESTIONS_PER_YEAR}."
#         )

#     invalid = [idx for idx, question in enumerate(questions, start=1) if not isinstance(question, dict)]
#     if invalid:
#         raise PipelineError(f"{json_path.name} has non-dict question entries at positions: {invalid[:10]}")

#     return questions


# def load_question_records(
#     json_dir: Path,
#     years: Iterable[int],
# ) -> dict[int, list[QuestionRecord]]:
#     questions_by_year: dict[int, list[QuestionRecord]] = {}

#     for year in years:
#         questions = load_questions(json_dir / f"{year}.json")
#         year_questions: list[QuestionRecord] = []

#         for fallback_number, question in enumerate(questions, start=1):
#             question_number = int(question.get("question_number") or fallback_number)
#             statement = str(question.get("enunciado") or "").strip()
#             alternativas = [str(question.get(alt) or "").strip() for alt in ["A", "B", "C", "D", "E"]]
#             #alternativas_texto = " ".join([f"{alt.upper()}: {text}" for alt, text, in zip("ABCDE", alternativas) if text])  # UNUSED

#             full_text = f"{statement}\n" + "\n".join([alt for alt in alternativas if alt])

#             if not full_text.strip():
#                 raise PipelineError(f"{year}.json question {question_number} is empty.")

#             normalized = normalize_statement(full_text)
#             if not normalized:
#                 raise PipelineError(f"{year}.json question {question_number} is empty after normalization.")

#             question_id = f"revalida_{year}_q{question_number:03d}"
#             year_questions.append(
#                 QuestionRecord(
#                     year=year,
#                     question_number=question_number,
#                     question_id=question_id,
#                     statement_raw=statement,
#                     statement_normalized=normalized,
#                 )
#             )

#         questions_by_year[year] = year_questions

#     return questions_by_year


# def write_metadata(records_by_year: dict[int, list[SentenceRecord]], metadata_dir: Path) -> None:
#     metadata_dir.mkdir(parents=True, exist_ok=True)
#     output_path = metadata_dir / "sentence_index.csv"
#     fieldnames = (
#         "year",
#         "question_number",
#         "question_id",
#         "sentence_index",
#         "sent_id",
#         "text_raw",
#         "text_clean",
#     )

#     with output_path.open("w", encoding="utf-8", newline="") as csv_file:
#         writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
#         writer.writeheader()
#         for records in records_by_year.values():
#             for record in records:
#                 writer.writerow({field: getattr(record, field) for field in fieldnames})


# def call_udpipe_online(text: str, model: str, server: str, parse: bool, retries: int) -> str:
    
#     ctx = ssl.create_default_context()
#     ctx.check_hostname = False
#     ctx.verify_mode = ssl.CERT_NONE

#     params = {
#         "model": model,
#         "tokenizer": "",
#         "data": text,
#         "output": "conllu",
#     }
#     if parse:
#         params["tagger"] = ""
#         params["parser"] = ""

#     endpoint = server.rstrip("/") + "/process"
#     request_data = urllib.parse.urlencode(params).encode("utf-8")
#     request = urllib.request.Request(endpoint, data=request_data, method="POST")

#     last_error: Exception | None = None
#     for attempt in range(max(1, retries)):
#         try:
#             with urllib.request.urlopen(request, timeout=120, context=ctx) as response:
#                 payload = json.loads(response.read().decode("utf-8"))
#             break
#         except (
#             urllib.error.URLError,
#             http.client.RemoteDisconnected,
#             TimeoutError,
#             socket.timeout,
#         ) as exc:
#             last_error = exc
#             if attempt + 1 >= max(1, retries):
#                 raise PipelineError(f"Could not reach UDPipe REST service at {endpoint}: {exc}") from exc
#             time.sleep(2 * (attempt + 1))
#         except json.JSONDecodeError as exc:
#             raise PipelineError(f"UDPipe REST service returned invalid JSON for model {model}.") from exc
#     else:
#         raise PipelineError(f"Could not reach UDPipe REST service at {endpoint}: {last_error}")

#     if "error" in payload:
#         raise PipelineError(f"UDPipe REST service failed for model {model}: {payload['error']}")

#     result = payload.get("result")
#     if not isinstance(result, str) or not result.strip():
#         raise PipelineError(f"UDPipe REST service returned no CoNLL-U result for model {model}.")

#     return result


# def conllu_blocks(conllu_text: str) -> list[str]:
#     return [block for block in conllu_text.split("\n\n") if block.strip()]


# def rewrite_conllu_block(block: str, sent_id: str) -> tuple[str, str]:
#     lines: list[str] = []
#     text = ""
#     has_sent_id = False

#     for line in block.splitlines():
#         if line.startswith("# generator =") or line.startswith("# udpipe_model =") or line.startswith(
#             "# udpipe_model_licence ="
#         ):
#             continue
#         if line.startswith("# sent_id ="):
#             lines.append(f"# sent_id = {sent_id}")
#             has_sent_id = True
#             continue
#         if line.startswith("# text ="):
#             text = line.split("=", 1)[1].strip()
#         lines.append(line)

#     if not has_sent_id:
#         lines.insert(0, f"# sent_id = {sent_id}")
#     if not text:
#         raise PipelineError(f"UDPipe returned a sentence block without '# text' for {sent_id}.")

#     return "\n".join(lines), text


# def process_question_with_udpipe(
#     question: QuestionRecord,
#     udpipe_model: str,
#     udpipe_server: str,
#     request_retries: int,
#     write_conllu: bool,
# ) -> list[tuple[str, SentenceRecord]]:
#     parsed_conllu = call_udpipe_online(
#         text=question.statement_normalized,
#         model=udpipe_model,
#         server=udpipe_server,
#         parse=write_conllu,
#         retries=request_retries,
#     )

#     records: list[tuple[str, SentenceRecord]] = []
#     for block in conllu_blocks(parsed_conllu):
#         sentence_index = len(records) + 1
#         sent_id = f"{question.question_id}-s{sentence_index:02d}"
#         rewritten_block, text = rewrite_conllu_block(block, sent_id)
#         if not text or len(text) <= MIN_SENTENCE_LENGTH:
#             continue

#         records.append(
#             (
#                 rewritten_block,
#                 SentenceRecord(
#                     year=question.year,
#                     question_number=question.question_number,
#                     question_id=question.question_id,
#                     sentence_index=sentence_index,
#                     sent_id=sent_id,
#                     text_raw=text,
#                     text_clean=text,
#                 ),
#             )
#         )

#     if not records:
#         raise PipelineError(f"{question.question_id} produced no sentences.")

#     return records


# def run_udpipe_pipeline(
#     questions_by_year: dict[int, list[QuestionRecord]],
#     txt_dir: Path,
#     metadata_dir: Path,
#     conllu_dir: Path,
#     udpipe_model: str,
#     udpipe_server: str,
#     request_workers: int,
#     request_retries: int,
#     write_conllu: bool,
# ) -> dict[int, list[SentenceRecord]]:
#     """Segment, tokenize, tag, and parse with the selected UDPipe REST model."""
#     records_by_year: dict[int, list[SentenceRecord]] = {}
#     txt_dir.mkdir(parents=True, exist_ok=True)
#     metadata_dir.mkdir(parents=True, exist_ok=True)
#     if write_conllu:
#         conllu_dir.mkdir(parents=True, exist_ok=True)
#     request_workers = max(1, request_workers)

#     for year, questions in questions_by_year.items():
#         records_by_year[year] = []
#         txt_path = txt_dir / f"Frases_prova_{year}.txt"
#         conllu_path = conllu_dir / f"Frases_prova_{year}.conllu"

#         question_results: dict[int, list[tuple[str, SentenceRecord]]] = {}
#         with concurrent.futures.ThreadPoolExecutor(max_workers=request_workers) as executor:
#             future_to_index = {
#                 executor.submit(
#                     process_question_with_udpipe,
#                     question,
#                     udpipe_model,
#                     udpipe_server,
#                     request_retries,
#                     write_conllu,
#                 ): index
#                 for index, question in enumerate(questions)
#             }
#             for future in concurrent.futures.as_completed(future_to_index):
#                 question_results[future_to_index[future]] = future.result()

#         with txt_path.open("w", encoding="utf-8", newline="\n") as txt_file:
#             conllu_file = conllu_path.open("w", encoding="utf-8", newline="\n") if write_conllu else None
#             try:
#                 if write_conllu:
#                     conllu_file.write("# generator = UDPipe 2, https://lindat.mff.cuni.cz/services/udpipe\n")
#                     conllu_file.write(f"# udpipe_model = {udpipe_model}\n")
#                     conllu_file.write("# udpipe_model_licence = CC BY-NC-SA\n")

#                 for index in range(len(questions)):
#                     for rewritten_block, record in question_results[index]:
#                         if write_conllu:
#                             conllu_file.write(rewritten_block + "\n\n")
#                         txt_file.write(record.text_clean + "\n")
#                         records_by_year[year].append(record)
#             finally:
#                 if conllu_file is not None:
#                     conllu_file.close()

#     write_metadata(records_by_year, metadata_dir)
#     return records_by_year


# def expected_file_count(directory: Path, pattern: str, expected: int) -> None:
#     actual = len(list(directory.glob(pattern)))
#     if actual != expected:
#         raise PipelineError(f"{directory} has {actual} files matching {pattern}; expected {expected}.")


# def read_txt_sentence_count(path: Path) -> int:
#     return sum(1 for line in path.open("r", encoding="utf-8") if line.strip())


# def validate_conllu_file(path: Path, expected_sentences: int) -> set[str]:
#     text = path.read_text(encoding="utf-8")
#     blocks = [block for block in text.split("\n\n") if block.strip()]
#     sent_ids: set[str] = set()
#     token_lines_total = 0
#     broken_placeholder_lines = 0

#     if len(blocks) != expected_sentences:
#         raise PipelineError(
#             f"{path.name} has {len(blocks)} CoNLL-U sentence blocks; expected {expected_sentences}."
#         )

#     for block_index, block in enumerate(blocks, start=1):
#         lines = [line for line in block.splitlines() if line.strip()]
#         comment_map: dict[str, str] = {}
#         token_lines: list[list[str]] = []

#         for line in lines:
#             if line.startswith("#"):
#                 if "=" in line:
#                     key, value = line[1:].split("=", 1)
#                     comment_map[key.strip()] = value.strip()
#                 continue

#             columns = line.split("\t")
#             if len(columns) != 10:
#                 raise PipelineError(f"{path.name} block {block_index} has a non-10-column token line: {line}")
#             token_lines.append(columns)

#         sent_id = comment_map.get("sent_id")
#         if not sent_id:
#             raise PipelineError(f"{path.name} block {block_index} is missing '# sent_id'.")
#         if "text" not in comment_map:
#             raise PipelineError(f"{path.name} block {block_index} is missing '# text'.")
#         if sent_id in sent_ids:
#             raise PipelineError(f"{path.name} has duplicated sent_id: {sent_id}")

#         integer_token_lines = [cols for cols in token_lines if cols[0].isdigit()]
#         root_count = sum(1 for cols in integer_token_lines if cols[6] == "0" and cols[7] == "root")
#         if root_count != 1:
#             raise PipelineError(f"{path.name} sentence {sent_id} has {root_count} root tokens; expected 1.")

#         token_lines_total += len(integer_token_lines)
#         broken_placeholder_lines += sum(
#             1 for cols in integer_token_lines if cols[3] == "_" and cols[6] == "0" and cols[7] == "_"
#         )
#         sent_ids.add(sent_id)

#     if token_lines_total and broken_placeholder_lines == token_lines_total:
#         raise PipelineError(f"{path.name} looks unannotated: all token lines are placeholder UD values.")

#     return sent_ids


# def compare_with_legacy(records_by_year: dict[int, list[SentenceRecord]], legacy_txt_dir: Path) -> list[str]:
#     warnings: list[str] = []
#     if not legacy_txt_dir.exists():
#         return warnings

#     for year, records in records_by_year.items():
#         legacy_path = legacy_txt_dir / f"Frases_prova_{year}.txt"
#         if not legacy_path.exists():
#             warnings.append(f"No legacy txt file found for {year}: {legacy_path}")
#             continue

#         legacy_count = read_txt_sentence_count(legacy_path)
#         new_count = len(records)
#         if legacy_count != new_count:
#             warnings.append(f"{year}: legacy has {legacy_count} sentences; new extraction has {new_count}.")

#     return warnings


# def validate_outputs(
#     records_by_year: dict[int, list[SentenceRecord]],
#     output_dir: Path,
#     years: tuple[int, ...],
#     validate_conllu: bool,
#     legacy_txt_dir: Path,
# ) -> list[str]:
#     txt_dir = output_dir / "frases_txt"
#     conllu_dir = output_dir / "conllu"

#     expected_file_count(txt_dir, "Frases_prova_*.txt", len(years))

#     all_sent_ids: set[str] = set()
#     for year in years:
#         txt_path = txt_dir / f"Frases_prova_{year}.txt"
#         if not txt_path.exists():
#             raise PipelineError(f"Missing txt output: {txt_path}")

#         txt_count = read_txt_sentence_count(txt_path)
#         expected_count = len(records_by_year[year])
#         if txt_count != expected_count:
#             raise PipelineError(f"{txt_path.name} has {txt_count} sentences; expected {expected_count}.")

#         for record in records_by_year[year]:
#             if record.sent_id in all_sent_ids:
#                 raise PipelineError(f"Duplicated sent_id across corpus: {record.sent_id}")
#             all_sent_ids.add(record.sent_id)

#     if validate_conllu:
#         expected_file_count(conllu_dir, "Frases_prova_*.conllu", len(years))
#         conllu_sent_ids: set[str] = set()
#         for year in years:
#             conllu_path = conllu_dir / f"Frases_prova_{year}.conllu"
#             if not conllu_path.exists():
#                 raise PipelineError(f"Missing CoNLL-U output: {conllu_path}")

#             txt_count = read_txt_sentence_count(txt_dir / f"Frases_prova_{year}.txt")
#             file_sent_ids = validate_conllu_file(conllu_path, txt_count)
#             overlap = conllu_sent_ids.intersection(file_sent_ids)
#             if overlap:
#                 raise PipelineError(f"Duplicated sent_id across CoNLL-U files: {sorted(overlap)[:5]}")
#             conllu_sent_ids.update(file_sent_ids)

#         if all_sent_ids != conllu_sent_ids:
#             missing = sorted(all_sent_ids - conllu_sent_ids)[:5]
#             extra = sorted(conllu_sent_ids - all_sent_ids)[:5]
#             raise PipelineError(f"CoNLL-U sent_id mismatch. Missing={missing}; extra={extra}")

#     return compare_with_legacy(records_by_year, legacy_txt_dir)


# def main() -> int:
#     args = parse_args()
#     years = tuple(args.years)
#     output_dir = args.output_dir.resolve()
#     txt_dir = output_dir / "frases_txt"
#     conllu_dir = output_dir / "conllu"
#     metadata_dir = output_dir / "metadata"

#     try:
#         if years != EXPECTED_YEARS:
#             missing = sorted(set(EXPECTED_YEARS) - set(years))
#             if missing:
#                 raise PipelineError(f"Missing expected years: {missing}")

#         questions_by_year = load_question_records(args.json_dir.resolve(), years)
#         records_by_year = run_udpipe_pipeline(
#             questions_by_year=questions_by_year,
#             txt_dir=txt_dir,
#             metadata_dir=metadata_dir,
#             conllu_dir=conllu_dir,
#             udpipe_model=args.udpipe_model,
#             udpipe_server=args.udpipe_server,
#             request_workers=args.request_workers,
#             request_retries=args.request_retries,
#             write_conllu=not args.skip_udpipe,
#         )

#         warnings = validate_outputs(
#             records_by_year=records_by_year,
#             output_dir=output_dir,
#             years=years,
#             validate_conllu=not args.skip_udpipe,
#             legacy_txt_dir=args.legacy_txt_dir.resolve(),
#         )

#     except PipelineError as exc:
#         print(f"ERROR: {exc}", file=sys.stderr)
#         return 1

#     sentence_total = sum(len(records) for records in records_by_year.values())
#     print(f"Processed {len(years)} years and {sentence_total} sentences.")
#     print(f"UDPipe model: {args.udpipe_model}")
#     print(f"TXT output: {txt_dir}")
#     print(f"Metadata: {metadata_dir / 'sentence_index.csv'}")
#     if args.skip_udpipe:
#         print("CoNLL-U output skipped (--skip-udpipe).")
#     else:
#         print(f"CoNLL-U output: {conllu_dir}")

#     for warning in warnings:
#         print(f"WARNING: {warning}", file=sys.stderr)

#     return 0


# if __name__ == "__main__":
#     raise SystemExit(main())
