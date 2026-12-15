#!/usr/bin/env python3
"""Extract Revalida question statements and annotate them with UDPipe."""

from __future__ import annotations

import pandas as pd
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

REPO_ROOT = Path(__file__).resolve().parents[1] #path relativo da pasta do projeto (No meu caso -> /home/janderson/Documentos/new-revalida)
PROJECT_DIR = Path(__file__).resolve().parent #path relativo da pasta de outut (No meu caso -> /home/janderson/Documentos/new-revalida/src)
ALL_QUESTIONS_CSV_DIR = REPO_ROOT / "data" / "csv-questions" / "all_questions.csv" # Diretorio do CSV com todas as questões
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "outputs" # pasta de output dos conllu
DEFAULT_UDPIPE_MODEL = "portuguese-porttinari-ud-2.17-251125" # Modelo a ser usado
DEFAULT_UDPIPE_SERVER = "https://lindat.mff.cuni.cz/services/udpipe/api" # Servidor UDpipe
DEFAULT_REQUEST_RETRIES = 4 # Quantidades de retentativas
WRITE_CONLLU =True
DEFAULT_REQUEST_WORKERS = 4 # Quantidade de workers para requisições simultaneas
DEFAULT_UDPIPE_SEGMENT_DELAY = 0.5 #pausa entre segmentos
def get_test_years(path: str | Path) -> list[int]:
    csv_questions_path = Path(path)
    years = pd.read_csv(
        csv_questions_path,
        usecols=["revalida_id"],
    )

    return sorted(years["revalida_id"].dropna().unique().tolist())

class PipelineError(RuntimeError):
    """Raised when the extraction or annotation pipeline cannot continue."""

@dataclass(frozen=True)
class QuestionRecord:
    year: int
    question_number: int
    question_id: str
    statement_raw: str
    segments: list[tuple[str, str, str]] #rotulo, texto brto, texto normal
# #conteiner que guarda info de cada frase individual extraida das questões
@dataclass(frozen=True)
class SentenceRecord:
    year: int
    question_number: int
    question_id: str
    sentence_index: int
    sent_id: str
    segment: str
    text_raw: str
    text_clean: str

_BOLD_ITALIC_RE = re.compile(r"(?<![\w*])\*\*_(?!\s)((?:(?!\n\s*\n)[\s\S])+?)(?<!\s)_\*\*(?![\w*])")
_BOLD_RE = re.compile(r"(?<![\w*])\*\*(?!\s)((?:(?!\n\s*\n)[\s\S])+?)(?<!\s)\*\*(?![\w*])")
_ITALIC_STAR_RE = re.compile(r"(?<![\w*])\*(?!\s)((?:(?!\n\s*\n)[^*])+?)(?<!\s)\*(?![\w*])")
_ITALIC_UNDERSCORE_RE = re.compile(r"(?<![\w_])_(?!\s)((?:(?!\n\s*\n)[^_])+?)(?<!\s)_(?![\w_])")
#lacuna para preencher: duas ou mais sublinhas seguidas
_LACUNA_RE = re.compile(r"_{2,}")

#retorna texto normalizado(limpo)
def normalize_statement(text: str) -> str:
    #removendo amrcadores de lista markdown, apos quebra de linha(queremos manter os travessões que indicam fala ou semantica)
    text = re.sub(r"(?m)^[ \t]*-[ \t]+", "", text)
    #removendo sequencias de quatro ou mais pontos seguidos(preserva reticencias)
    text = re.sub(r"\.{4,}", " ", text)
    #padronizando aspas( '' vira ")
    text = text.translate(str.maketrans({
        "\u201c": '"', "\u201d": '"',
        "\u2018": "'", "\u2019": "'",
    }))
    #remove lacunas ANTES do italico com _, para que "______" nao seja lido como formatacao
    text = _LACUNA_RE.sub(" ", text)
    #remove combinação de negrito com italico **__**
    text = _BOLD_ITALIC_RE.sub(r"\1", text)
    #removendo negrito, manter texto
    text = _BOLD_RE.sub(r"\1", text)
    #remove italico _, mantendo texto
    text = _ITALIC_UNDERSCORE_RE.sub(r"\1", text)
    #remove italico *
    text = _ITALIC_STAR_RE.sub(r"\1", text)

    #mantem limpeza antiga
    text = re.sub(r"\[image_box\]|image_box", " ", text, flags=re.IGNORECASE)
    text = text.replace("\n", " ")
    return re.sub(r"\s+", " ", text).strip()


#Regra para decidir se a alternativa A completa o enunciado.
#Verbos de comando e inicios interrogativos que indicam ordem/pergunta.
#So sao consultados quando o enunciado termina em ":". Listas editaveis.
COMMAND_VERBS = (
    "assinale", "marque", "indique", "responda", "escolha", "identifique",
    "aponte", "selecione", "cite", "informe", "determine", "defina",
)
INTERROGATIVE_STARTS = (
    "qual", "quais", "quanto", "quantos", "quantas",
    "como", "quando", "onde", "por que", "o que",
)
_ELLIPSIS_END_RE = re.compile(r"(\.\.\.|\u2026)$")
#fechamentos que podem vir depois da pontuacao final: aspas, parenteses, colchetes
_TRAILING_CLOSERS = "\"')]}"
#referencia entre parenteses no fim, ex.: "Qual a conduta? (adaptado)"
_TRAILING_PAREN_RE = re.compile(r"\s*\([^()]*\)$")


def _strip_trailing_closers(text: str) -> str:
    """Remove aspas/parenteses de fechamento e referencias finais entre parenteses,
    para que a pontuacao final real do enunciado fique exposta."""
    text = text.rstrip()
    while True:
        without_paren = _TRAILING_PAREN_RE.sub("", text)
        #so descarta o parentese final se, sem ele, sobra uma pontuacao final
        if without_paren != text and without_paren.rstrip(_TRAILING_CLOSERS).endswith(("?", ".", "!", ":", "\u2026")):
            text = without_paren.rstrip()
            continue
        stripped = text.rstrip(_TRAILING_CLOSERS).rstrip()
        if stripped == text:
            return text
        text = stripped


def _last_sentence(text: str) -> str:
    parts = re.split(r"(?<=[.?!])\s+", text)
    return parts[-1] if parts else text


def _is_command(sentence: str) -> bool:
    lower = sentence.lower()
    if any(re.search(rf"\b{verb}\b", lower) for verb in COMMAND_VERBS):
        return True
    return lower.startswith(INTERROGATIVE_STARTS)


#retorna True quando o enunciado pede para completar a frase
def enunciado_pede_completar(enunciado_normalizado: str) -> bool:
    text = _strip_trailing_closers(enunciado_normalizado)
    if _ELLIPSIS_END_RE.search(text):
        return True  #reticencias no fim = completar
    if text.endswith(("?", ".", "!")):
        return False
    if text.endswith(":"):
        #dois-pontos: ordem/pergunta se a ultima frase tiver verbo de comando
        #ou comecar com palavra interrogativa; caso contrario, completar
        return not _is_command(_last_sentence(text))
    return True

#monta o texto enunciado+A, tirando reticencias ou dois-pontos do fim do enunciado
def concatenar_enunciado_com_a(enunciado: str, alternativa_a: str) -> str:
    base = _ELLIPSIS_END_RE.sub("", enunciado.rstrip()).rstrip()
    base = re.sub(r":$", "", base).rstrip()
    return f"{base} {alternativa_a}"
 
def load_questions(csv_path: Path) -> pd.DataFrame:
    """Lê as colunas necessárias do CSV consolidado de questões."""
    if not csv_path.exists():
        raise PipelineError(f"CSV file not found: {csv_path}")
    
    QUESTION_COLUMNS = [ "revalida_id", "question_number", "question_id", "enunciado", "A", "B", "C", "D","E"]
    TEXT_COLUMNS = ["enunciado", "A", "B", "C", "D", "E"]

    try:
        questions = pd.read_csv(
            csv_path,
            usecols=QUESTION_COLUMNS,
            dtype={
                "revalida_id": "Int64",
                "question_number": "Int64",
                "question_id": "string",
            },
        )
    except ValueError as exc:
        raise PipelineError(
            f"{csv_path.name} não possui todas as colunas esperadas: "
            f"{QUESTION_COLUMNS}"
        ) from exc

    required_identifiers = ["revalida_id", "question_number", "question_id"]
    if questions[required_identifiers].isna().any().any():
        raise PipelineError(
            f"{csv_path.name} possui identificadores obrigatórios vazios."
        )

    questions[TEXT_COLUMNS] = questions[TEXT_COLUMNS].fillna("")

    return questions

    #mudanca aqui: antes, concatenavamos todas as alternativas, o que as juntava em uma única árvore sintática.
    #Agora, vamos manter o sent_id global, porem vamos separar cada alternativa em uma arvore sintática
    #Mudanças:
    #    - o enunciado e alternativas chegam como textos independentes na call_udpipe_online
    #    - precisamos segmentar o processo e entao iterar sobre segmentos chamando call_udpipe_online
        
    #Importante: Atualmente, chamamos UDPIPE 100 vezes, uma vez por questão. POrem, com a mundaça, teremos 6 segmentos (enun + A+B+C+D+E), ou seja, chamaremos 600 vezes.
    #Para previnir sobrecarga, vamos adicionar uma espera entre chamadas para amenizar o risco
   
def load_question_records(csv_path: Path, years: Iterable[int]) -> dict[int, list[QuestionRecord]]:
    requested_years = list(dict.fromkeys(years))
    questions = load_questions(csv_path)

    selected_questions = questions[
        questions["revalida_id"].isin(requested_years)
    ].sort_values(["revalida_id", "question_number"])

    questions_by_year: dict[int, list[QuestionRecord]] = {
        year: [] for year in requested_years
    }

    for row in selected_questions.itertuples(index=False):
        year = int(row.revalida_id)
        question_number = int(row.question_number)
        statement = row.enunciado.strip()

        #montando lista de segmentos brutos
        raw_segments=[("enunciado", statement)]+[
            (option, getattr(row, option).strip())
            for option in ["A", "B", "C", "D", "E"]
        ]
        if not any(text for _, text in raw_segments):
            raise PipelineError(
                f"{year} questao {question_number} está vazia"
            )

                #normalizando cada segmento individialmente: (rotulo, bruto, normalizado)
        segments = [
            (label, text, normalize_statement(text))
            for label, text in raw_segments
            if text
        ]
        segments = [(label, raw, clean) for label, raw, clean in segments if clean]

        if not segments:
            raise PipelineError(
                f"{year} questao{question_number} está vazia apos normalização"
            )
        #enunciado que pede completar a frase: junta com a alternativa A; B..E ficam soltas.
        #enunciado que e ordem/pergunta completa: todas as alternativas ficam soltas.
        if (
            len(segments) >= 2
            and segments[0][0] == "enunciado"
            and segments[1][0] == "A"
            and enunciado_pede_completar(segments[0][2])
        ):
            merged_raw = f"{segments[0][1]} {segments[1][1]}"
            merged_clean = concatenar_enunciado_com_a(segments[0][2], segments[1][2])
            segments = [("enunciado+A", merged_raw, merged_clean)] + segments[2:]

        questions_by_year[year].append(
            QuestionRecord(
                year=year,
                question_number = question_number,
                question_id = row.question_id,
                statement_raw=statement,
                segments=segments,
            )
        )

    return questions_by_year

def write_metadata(records_by_year: dict[int, list[SentenceRecord]], metadata_dir: Path) -> None:
    metadata_dir.mkdir(parents=True, exist_ok=True)
    output_path = metadata_dir / "sentence_index.csv"
    fieldnames = (
        "year",
        "question_number",
        "question_id",
        "sentence_index",
        "sent_id",
        "segment",
        "text_raw",
        "text_clean",
    )

    with output_path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for records in records_by_year.values():
            for record in records:
                writer.writerow({field: getattr(record, field) for field in fieldnames})



def _ssl_context() -> ssl.SSLContext:
    """Contexto SSL com verificacao de certificado ligada.
    Usa o pacote certifi, se estiver instalado (resolve o erro
    CERTIFICATE_VERIFY_FAILED comum no macOS/ambientes sem certificados do sistema)."""
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def call_udpipe_online(text: str, model: str, server: str, parse: bool, retries: int) -> str:
    ctx = _ssl_context()

    params = {
        "model": model,
        "tokenizer": "",
        "data": text,
        "output": "conllu",
    }
    if parse:
        params["tagger"] = ""
        params["parser"] = ""

    endpoint = server.rstrip("/") + "/process"
    request_data = urllib.parse.urlencode(params).encode("utf-8")
    request = urllib.request.Request(endpoint, data=request_data, method="POST")

    last_error: Exception | None = None
    for attempt in range(max(1, retries)):
        try:
            with urllib.request.urlopen(request, timeout=120, context=ctx) as response:
                payload = json.loads(response.read().decode("utf-8"))
            break
        except (
            urllib.error.URLError,
            http.client.RemoteDisconnected,
            TimeoutError,
            socket.timeout,
        ) as exc:
            last_error = exc
            if attempt + 1 >= max(1, retries):
                raise PipelineError(f"Could not reach UDPipe REST service at {endpoint}: {exc}") from exc
            time.sleep(2 * (attempt + 1))
        except json.JSONDecodeError as exc:
            raise PipelineError(f"UDPipe REST service returned invalid JSON for model {model}.") from exc
    else:
        raise PipelineError(f"Could not reach UDPipe REST service at {endpoint}: {last_error}")

    if "error" in payload:
        raise PipelineError(f"UDPipe REST service failed for model {model}: {payload['error']}")

    result = payload.get("result")
    if not isinstance(result, str) or not result.strip():
        raise PipelineError(f"UDPipe REST service returned no CoNLL-U result for model {model}.")

    return result


def conllu_blocks(conllu_text: str) -> list[str]:
    return [block for block in conllu_text.split("\n\n") if block.strip()]


def rewrite_conllu_block(block: str, sent_id: str, segment: str) -> tuple[str, str]:
    lines: list[str] = []
    text = ""
    has_sent_id = False

    for line in block.splitlines():
        if line.startswith("# generator =") or line.startswith("# udpipe_model =") or line.startswith(
            "# udpipe_model_licence ="
        ):
            continue
        if line.startswith("# sent_id ="):
            lines.append(f"# sent_id = {sent_id}")
            lines.append(f"# segment = {segment}")
            has_sent_id = True
            continue
        if line.startswith("# text ="):
            text = line.split("=", 1)[1].strip()
        lines.append(line)

    if not has_sent_id:
        lines[0:0] = [f"# sent_id = {sent_id}", f"# segment = {segment}"]
    if not text:
        raise PipelineError(f"UDPipe returned a sentence block without '# text' for {sent_id}.")

    return "\n".join(lines), text


def process_question_with_udpipe(
    question: QuestionRecord,
    udpipe_model: str,
    udpipe_server: str,
    request_retries: int,
    write_conllu: bool,
    segment_delay:float,
) -> list[tuple[str, SentenceRecord]]:

    records: list[tuple[str,SentenceRecord]] = [] #estrutura que armazenara os registros de cada sentença processada
    for segment_index, (label, segment_raw, segment_text) in enumerate(question.segments):
        if segment_index >0:
            time.sleep(segment_delay)

        parsed_conllu = call_udpipe_online(
            text = segment_text,
            model = udpipe_model,
            server=udpipe_server,
            parse=write_conllu,
            retries=request_retries,
        )
        for block in conllu_blocks(parsed_conllu): #iterando sobre os blocos conllu gerados no parsing desse segmento
            sentence_index = len(records) + 1
            sent_id = f"{question.question_id}-s{sentence_index:02d}" #identificador chave da sentenca: tem id da questao e a sentenca

            rewritten_block, text = rewrite_conllu_block(block, sent_id, label) #reescreve bloco na conllu,extraindo o text e adicionado sent_id e segment
            records.append(
                (
                    rewritten_block,
                    SentenceRecord(
                    year = question.year,
                    question_number=question.question_number,
                    question_id=question.question_id,
                    sentence_index = sentence_index,
                    sent_id=sent_id,
                    segment=label,
                    text_raw=segment_raw,
                    text_clean=text,
                    ),
                )
            )
    if not records:
         raise PipelineError(f"{question.question_id} produced no sentences.") #caso alguma questão lance o pipelineerrror, propagamos para fora da questão e a questão toda é abortada
    return records



def run_udpipe_pipeline(
    questions_by_year: dict[int, list[QuestionRecord]],
    txt_dir: Path,
    metadata_dir: Path,
    conllu_dir: Path,
    udpipe_model: str,
    udpipe_server: str,
    request_workers: int,
    request_retries: int,
    write_conllu: bool,
    segment_delay:float,
) -> dict[int, list[SentenceRecord]]:
    """Segment, tokenize, tag, and parse with the selected UDPipe REST model."""
    records_by_year: dict[int, list[SentenceRecord]] = {} # estrutura para armazenar os registros de sentenças por ano
    txt_dir.mkdir(parents=True, exist_ok=True) # cria o diretório para os arquivos de texto
    metadata_dir.mkdir(parents=True, exist_ok=True) # cria o diretório para os arquivos de metadados
    if write_conllu: # cria o diretório para os arquivos CoNLL-U, se a opção estiver habilitada
        conllu_dir.mkdir(parents=True, exist_ok=True)
    request_workers = max(1, request_workers) # garante que haja pelo menos um trabalhador para processar as requisições

    for year, questions in questions_by_year.items(): # itera sobre os anos e as questões correspondentes
        records_by_year[year] = []  # inicializa a lista de registros de sentenças para o ano atual
        txt_path = txt_dir / f"Frases_prova_{year}.txt" # define o caminho do arquivo de texto para o ano atual
        conllu_path = conllu_dir / f"Frases_prova_{year}.conllu" # define o caminho do arquivo CoNLL-U para o ano atual

        question_results: dict[int, list[tuple[str, SentenceRecord]]] = {} # estrutura para armazenar os resultados do processamento das questões
        with concurrent.futures.ThreadPoolExecutor(max_workers=request_workers) as executor: # cria um pool de threads para processar as questões em paralelo
            future_to_index = { # mapeia cada questão para um futuro que representa o resultado do processamento
                executor.submit(
                    process_question_with_udpipe,
                    question,
                    udpipe_model,
                    udpipe_server,
                    request_retries,
                    write_conllu,
                    segment_delay,
                ): index
                for index, question in enumerate(questions)
            }
            for future in concurrent.futures.as_completed(future_to_index):
                question_results[future_to_index[future]] = future.result()

        with txt_path.open("w", encoding="utf-8", newline="\n") as txt_file: # abre o arquivo de texto para escrita
            conllu_file = conllu_path.open("w", encoding="utf-8", newline="\n") if write_conllu else None # abre o arquivo CoNLL-U para escrita, se a opção estiver habilitada
            try:
                if write_conllu:
                    conllu_file.write("# generator = UDPipe 2, https://lindat.mff.cuni.cz/services/udpipe\n")
                    conllu_file.write(f"# udpipe_model = {udpipe_model}\n")
                    conllu_file.write("# udpipe_model_licence = CC BY-NC-SA\n")

                for index in range(len(questions)):
                    for rewritten_block, record in question_results[index]:
                        if write_conllu:
                            conllu_file.write(rewritten_block + "\n\n")
                        txt_file.write(record.text_clean + "\n")
                        records_by_year[year].append(record)
            finally:
                if conllu_file is not None:
                    conllu_file.close()

    write_metadata(records_by_year, metadata_dir)
    return records_by_year


def expected_file_count(directory: Path, pattern: str, expected: int) -> None:
    actual = len(list(directory.glob(pattern)))
    if actual != expected:
        raise PipelineError(f"{directory} has {actual} files matching {pattern}; expected {expected}.")


def read_txt_sentence_count(path: Path) -> int:
    return sum(1 for line in path.open("r", encoding="utf-8") if line.strip())


def validate_conllu_file(path: Path, expected_sentences: int) -> set[str]:
    text = path.read_text(encoding="utf-8")
    blocks = [block for block in text.split("\n\n") if block.strip()]
    sent_ids: set[str] = set()
    token_lines_total = 0
    broken_placeholder_lines = 0

    if len(blocks) != expected_sentences:
        raise PipelineError(
            f"{path.name} has {len(blocks)} CoNLL-U sentence blocks; expected {expected_sentences}."
        )

    for block_index, block in enumerate(blocks, start=1):
        lines = [line for line in block.splitlines() if line.strip()]
        comment_map: dict[str, str] = {}
        token_lines: list[list[str]] = []

        for line in lines:
            if line.startswith("#"):
                if "=" in line:
                    key, value = line[1:].split("=", 1)
                    comment_map[key.strip()] = value.strip()
                continue

            columns = line.split("\t")
            if len(columns) != 10:
                raise PipelineError(f"{path.name} block {block_index} has a non-10-column token line: {line}")
            token_lines.append(columns)

        sent_id = comment_map.get("sent_id")
        if not sent_id:
            raise PipelineError(f"{path.name} block {block_index} is missing '# sent_id'.")
        if "text" not in comment_map:
            raise PipelineError(f"{path.name} block {block_index} is missing '# text'.")
        if sent_id in sent_ids:
            raise PipelineError(f"{path.name} has duplicated sent_id: {sent_id}")

        integer_token_lines = [cols for cols in token_lines if cols[0].isdigit()]
        root_count = sum(1 for cols in integer_token_lines if cols[6] == "0" and cols[7] == "root")
        if root_count != 1:
            raise PipelineError(f"{path.name} sentence {sent_id} has {root_count} root tokens; expected 1.")

        token_lines_total += len(integer_token_lines)
        broken_placeholder_lines += sum(
            1 for cols in integer_token_lines if cols[3] == "_" and cols[6] == "0" and cols[7] == "_"
        )
        sent_ids.add(sent_id)

    if token_lines_total and broken_placeholder_lines == token_lines_total:
        raise PipelineError(f"{path.name} looks unannotated: all token lines are placeholder UD values.")

    return sent_ids

def validate_outputs(
    records_by_year: dict[int, list[SentenceRecord]],
    output_dir: Path,
    years: tuple[int, ...],
    validate_conllu: bool,
) -> list[str]:
    warnings: list[str] = []
    txt_dir = output_dir / "frases_txt"
    conllu_dir = output_dir / "conllu"

    #a pasta pode conter arquivos de execucoes anteriores (outros anos);
    #por isso validamos so os anos pedidos, e nao a quantidade total de arquivos
    all_sent_ids: set[str] = set()
    for year in years:
        txt_path = txt_dir / f"Frases_prova_{year}.txt"
        if not txt_path.exists():
            raise PipelineError(f"Missing txt output: {txt_path}")

        txt_count = read_txt_sentence_count(txt_path)
        expected_count = len(records_by_year[year])
        if txt_count != expected_count:
            raise PipelineError(f"{txt_path.name} has {txt_count} sentences; expected {expected_count}.")

        for record in records_by_year[year]:
            if record.sent_id in all_sent_ids:
                raise PipelineError(f"Duplicated sent_id across corpus: {record.sent_id}")
            all_sent_ids.add(record.sent_id)

    if validate_conllu:
        conllu_sent_ids: set[str] = set()
        for year in years:
            conllu_path = conllu_dir / f"Frases_prova_{year}.conllu"
            if not conllu_path.exists():
                raise PipelineError(f"Missing CoNLL-U output: {conllu_path}")

            txt_count = read_txt_sentence_count(txt_dir / f"Frases_prova_{year}.txt")
            file_sent_ids = validate_conllu_file(conllu_path, txt_count)
            overlap = conllu_sent_ids.intersection(file_sent_ids)
            if overlap:
                raise PipelineError(f"Duplicated sent_id across CoNLL-U files: {sorted(overlap)[:5]}")
            conllu_sent_ids.update(file_sent_ids)

        if all_sent_ids != conllu_sent_ids:
            missing = sorted(all_sent_ids - conllu_sent_ids)[:5]
            extra = sorted(conllu_sent_ids - all_sent_ids)[:5]
            raise PipelineError(f"CoNLL-U sent_id mismatch. Missing={missing}; extra={extra}")
    return warnings


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--years", type=int, nargs="+",
        help="Anos a processar (ex.: --years 2012 2013). Padrao: todos os anos do CSV.",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR,
        help=f"Pasta de saida. Padrao: {DEFAULT_OUTPUT_DIR}",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    available_years = get_test_years(ALL_QUESTIONS_CSV_DIR)
    if args.years:
        missing = sorted(set(args.years) - set(available_years))
        if missing:
            raise PipelineError(f"Anos nao encontrados no CSV: {missing}")
        years = sorted(set(args.years))
    else:
        years = available_years
    output_dir = args.output_dir
    txt_dir = output_dir / "frases_txt"
    conllu_dir = output_dir / "conllu"
    metadata_dir = output_dir / "metadata"
    
    questions_by_year = load_question_records(ALL_QUESTIONS_CSV_DIR, years)
    
    records_by_year = run_udpipe_pipeline(
        questions_by_year=questions_by_year,
        txt_dir=txt_dir,
        metadata_dir=metadata_dir,
        conllu_dir=conllu_dir,
        udpipe_model=DEFAULT_UDPIPE_MODEL,
        udpipe_server=DEFAULT_UDPIPE_SERVER,
        request_workers=DEFAULT_REQUEST_WORKERS,
        request_retries=DEFAULT_REQUEST_RETRIES,
        write_conllu=WRITE_CONLLU,
        segment_delay=DEFAULT_UDPIPE_SEGMENT_DELAY,
    )

    warnings = validate_outputs(
        records_by_year=records_by_year,
        output_dir=output_dir,
        years=years,
        validate_conllu=WRITE_CONLLU,
    )


    sentence_total = sum(len(records) for records in records_by_year.values())
    print(f"Processed {len(years)} years and {sentence_total} sentences.")
    print(f"UDPipe model: {DEFAULT_UDPIPE_MODEL}")
    print(f"TXT output: {txt_dir}")
    print(f"Metadata: {metadata_dir / 'sentence_index.csv'}")
    if WRITE_CONLLU:
        print(f"CoNLL-U output: {conllu_dir}")
    else:
        print("CoNLL-U output skipped (WRITE_CONLLU = False).")

    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
