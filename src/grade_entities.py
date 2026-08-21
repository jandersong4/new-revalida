"""Preparação e validação do experimento de prioridade de entidades."""

from __future__ import annotations

from collections import Counter, defaultdict
from copy import copy
from dataclasses import dataclass
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
from typing import Any, Iterable
import zipfile

import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter, range_boundaries

REQUIRED_SHEETS = ("Validate_Entities", "Config_Lists", "Mention_Counts", "Questions_Separated")
REQUIRED_ENTITY_COLUMNS = ("Mention_ID", "Question_ID", "Sentence_ID", "Preannotated_mention", "UD_token_IDs", "Priority")
QUESTION_COLUMNS = ("question_id", "enunciado", "A", "B", "C", "D")


@dataclass(frozen=True)
class BaseWorkbook:
    folder: str
    member_name: str

    @property
    def question_id(self) -> str:
        return f"revalida_{self.folder}"


@dataclass(frozen=True)
class PreparedQuestion:
    question_id: str
    workbook: BaseWorkbook
    mention_ids: tuple[str, ...]
    prompt: str


@dataclass(frozen=True)
class ValidationSummary:
    valid: dict[str, dict[str, dict[str, Any]]]
    invalid: list[dict[str, Any]]


def load_questions(csv_directory: Path) -> pd.DataFrame:
    paths = sorted(csv_directory.glob("*.csv"))
    if not paths:
        raise FileNotFoundError(f"Nenhum CSV encontrado em {csv_directory}.")
    frames = []
    for path in paths:
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        missing = set(QUESTION_COLUMNS) - set(frame.columns)
        if missing:
            raise ValueError(f"{path.name}: colunas ausentes: {sorted(missing)}")
        if "E" not in frame:
            frame["E"] = ""
        frames.append(frame)
    all_questions = pd.concat(frames, ignore_index=True)
    ids = all_questions["question_id"]
    if ids.str.strip().eq("").any() or ids.duplicated().any():
        raise ValueError("question_id ausente, vazio ou duplicado nos CSVs.")
    return all_questions


def get_question(all_questions: pd.DataFrame, question_id: str) -> pd.Series:
    rows = all_questions.loc[all_questions["question_id"] == question_id]
    if len(rows) != 1:
        raise ValueError(f"Questão {question_id} não encontrada inequivocamente.")
    return rows.iloc[0]


def select_base_workbooks(zip_path: Path) -> list[BaseWorkbook]:
    grouped: dict[str, list[str]] = defaultdict(list)
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.namelist():
            path = PurePosixPath(member)
            if path.suffix.lower() == ".xlsx" and re.fullmatch(r"\d{4}_\d+", path.parent.name):
                grouped[path.parent.name].append(member)
    selected = []
    for folder, members in grouped.items():
        if len(members) != 7:
            continue
        bases = [m for m in members if PurePosixPath(m).name.strip().lower().startswith("revalida")]
        if len(bases) != 1:
            raise ValueError(f"{folder}: esperada exatamente uma planilha-base.")
        selected.append(BaseWorkbook(folder, bases[0]))
    return sorted(selected, key=lambda item: tuple(map(int, item.folder.split("_"))))


def _entity_records(zip_path: Path, workbook: BaseWorkbook) -> list[dict[str, Any]]:
    with zipfile.ZipFile(zip_path) as archive:
        data = archive.read(workbook.member_name)
    book = load_workbook(BytesIO(data), read_only=True, data_only=False)
    if not set(REQUIRED_SHEETS).issubset(book.sheetnames):
        raise ValueError(f"{workbook.folder}: abas obrigatórias ausentes.")
    sheet = book["Validate_Entities"]
    rows = sheet.iter_rows(values_only=True)
    headers = list(next(rows))
    missing = set(REQUIRED_ENTITY_COLUMNS) - set(headers)
    if missing:
        raise ValueError(f"{workbook.folder}: colunas ausentes: {sorted(missing)}")
    records = [dict(zip(headers, row)) for row in rows if any(value is not None for value in row)]
    for column in ("Mention_ID", "Question_ID", "Sentence_ID", "Preannotated_mention", "UD_token_IDs"):
        if any(record.get(column) is None or str(record[column]).strip() == "" for record in records):
            raise ValueError(f"{workbook.folder}: {column} ausente.")
    if len({record["Mention_ID"] for record in records}) != len(records):
        raise ValueError(f"{workbook.folder}: Mention_ID duplicado.")
    if {record["Question_ID"] for record in records} != {workbook.question_id}:
        raise ValueError(f"{workbook.folder}: Question_ID inconsistente.")
    return records


def _conllu_sentences(conllu_directory: Path, years: Iterable[str]) -> dict[str, tuple[str, dict[int, tuple[int, int]]]]:
    output: dict[str, tuple[str, dict[int, tuple[int, int]]]] = {}
    for year in set(years):
        blocks = (conllu_directory / f"Frases_prova_{year}.conllu").read_text(encoding="utf-8").strip().split("\n\n")
        for block in blocks:
            lines = block.splitlines(); sid = next((x[12:] for x in lines if x.startswith("# sent_id = ")), None); text = next((x[9:] for x in lines if x.startswith("# text = ")), None)
            if not sid or text is None or sid in output: raise ValueError(f"sent_id inválido ou duplicado: {sid}")
            rows = [line.split("\t") for line in lines if "\t" in line]
            covered: set[int] = set(); surface = []
            for row in rows:
                token = row[0]
                if re.fullmatch(r"\d+-\d+", token):
                    start, end = map(int, token.split("-")); ids = list(range(start, end + 1)); covered.update(ids); surface.append((ids, row[1], row[9]))
                elif token.isdigit() and int(token) not in covered: surface.append(([int(token)], row[1], row[9]))
            built = ""; spans: dict[int, tuple[int, int]] = {}
            for ids, form, misc in surface:
                start = len(built); built += form; end = len(built)
                for token_id in ids: spans[token_id] = (start, end)
                if "SpaceAfter=No" not in misc: built += " "
            if built.rstrip(" ") != text: raise ValueError(f"{sid}: # text não corresponde aos tokens.")
            output[sid] = (text, spans)
    return output


def _marked_context(text: str, spans: dict[int, tuple[int, int]], mention: str, raw_ids: Any) -> str:
    try: ids = [int(value.strip()) for value in str(raw_ids).split(",")]
    except ValueError as error: raise ValueError(f"UD_token_IDs inválido: {raw_ids}") from error
    if not ids or any(token_id not in spans for token_id in ids): raise ValueError(f"UD_token_IDs não encontrados: {raw_ids}")
    token_span = (min(spans[i][0] for i in ids), max(spans[i][1] for i in ids))
    matches = [(m.start(), m.end()) for m in re.finditer(re.escape(mention), text)]
    matches = [match for match in matches if min(match[1], token_span[1]) > max(match[0], token_span[0])]
    if len(matches) != 1: raise ValueError(f"Menção não associada inequivocamente: {mention!r}")
    start, end = matches[0]
    return f"{text[:start]}<entidade>{text[start:end]}</entidade>{text[end:]}"


def response_format() -> dict[str, Any]:
    schema = {
        "type": "object", "additionalProperties": False,
        "required": ["question_id", "entities"],
        "properties": {
            "question_id": {"type": "string"},
            "entities": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["Mention_ID", "Priority", "justification"],
                "properties": {
                    "Mention_ID": {"type": "string"},
                    "Priority": {"type": "integer", "minimum": 1, "maximum": 5},
                    "justification": {"type": "string"},
                },
            }},
        },
    }
    return {"type": "json_schema", "json_schema": {"name": "grade_entities_response", "strict": True, "schema": schema}}


def render_prompt(template_path: Path, question: pd.Series, entities: list[dict[str, str]]) -> str:
    alternatives = "\n".join(f"{key}) {question[key]}" for key in "ABCDE" if key in question and str(question[key]).strip())
    values = {"question_id": question["question_id"], "enunciado": question["enunciado"], "alternativas": alternatives, "entities_json": json.dumps(entities, ensure_ascii=False)}
    prompt = template_path.read_text(encoding="utf-8")
    for key, value in values.items(): prompt = prompt.replace("{{" + key + "}}", str(value))
    if re.search(r"{{[^}]+}}", prompt): raise ValueError("Placeholder não preenchido no prompt.")
    return prompt


def prepare_questions(zip_path: Path, csv_directory: Path, conllu_directory: Path, template_path: Path) -> list[PreparedQuestion]:
    all_questions = load_questions(csv_directory); workbooks = select_base_workbooks(zip_path)
    sentences = _conllu_sentences(conllu_directory, (item.folder[:4] for item in workbooks)); prepared = []
    for workbook in workbooks:
        question = get_question(all_questions, workbook.question_id); entities = []
        for record in _entity_records(zip_path, workbook):
            year, number = workbook.folder.split("_"); sentence_id = f"revalida_{year}_q{int(number):03d}-s{int(float(record['Sentence_ID'])):02d}"
            if sentence_id not in sentences: raise ValueError(f"Sentença ausente: {sentence_id}")
            text, spans = sentences[sentence_id]
            entities.append({"Mention_ID": record["Mention_ID"], "Preannotated_mention": record["Preannotated_mention"], "context": _marked_context(text, spans, record["Preannotated_mention"], record["UD_token_IDs"])})
        prepared.append(PreparedQuestion(workbook.question_id, workbook, tuple(entity["Mention_ID"] for entity in entities), render_prompt(template_path, question, entities)))
    return prepared


def validate_batch_results(results: list[dict[str, Any]], prepared: Iterable[PreparedQuestion]) -> ValidationSummary:
    expected = {item.question_id: set(item.mention_ids) for item in prepared}; by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for result in results: by_id[result.get("custom_id", "")].append(result)
    valid: dict[str, dict[str, dict[str, Any]]] = {}; invalid = []
    for question_id, mention_ids in expected.items():
        items = by_id.pop(question_id, [])
        if len(items) != 1: invalid.append({"question_id": question_id, "raw_response": items, "reason": "resultado ausente ou duplicado"}); continue
        item = items[0]; body = item.get("response", {}).get("body", {}); choices = body.get("choices", [])
        content = choices[0].get("message", {}).get("content") if len(choices) == 1 else None
        if item.get("error") or body.get("error") or not content or choices[0].get("message", {}).get("refusal"):
            invalid.append({"question_id": question_id, "raw_response": item, "reason": "erro, recusa ou conteúdo ausente"}); continue
        try: payload = json.loads(content); entities = payload["entities"]
        except (json.JSONDecodeError, KeyError, TypeError) as error: invalid.append({"question_id": question_id, "raw_response": item, "reason": f"JSON inválido: {error}"}); continue
        if set(payload) != {"question_id", "entities"} or payload["question_id"] != question_id or not isinstance(entities, list): invalid.append({"question_id": question_id, "raw_response": item, "reason": "contrato de resposta inválido"}); continue
        assessments: dict[str, dict[str, Any]] = {}; error = None
        for entity in entities:
            if set(entity) != {"Mention_ID", "Priority", "justification"} or not isinstance(entity.get("Mention_ID"), str): error = "entidade inválida"; break
            priority = entity.get("Priority")
            justification = entity.get("justification")
            if isinstance(priority, bool) or not isinstance(priority, int) or not 1 <= priority <= 5 or entity["Mention_ID"] in assessments: error = "prioridade ou Mention_ID inválido"; break
            if not isinstance(justification, str) or not justification.strip(): error = "justification ausente ou vazia"; break
            assessments[entity["Mention_ID"]] = {"Priority": priority, "justification": justification}
        if error or set(assessments) != mention_ids: invalid.append({"question_id": question_id, "raw_response": item, "reason": error or "Mention_IDs divergentes"})
        else: valid[question_id] = assessments
    for unknown, items in by_id.items(): invalid.append({"question_id": unknown, "raw_response": items, "reason": "custom_id desconhecido"})
    return ValidationSummary(valid, invalid)


def write_invalid_responses(path: Path, invalid: list[dict[str, Any]]) -> None:
    if not invalid: return
    with path.open("x", encoding="utf-8") as file:
        for item in invalid: file.write(json.dumps(item, ensure_ascii=False) + "\n")


def output_directory(root: Path, model_id: str) -> Path:
    if not model_id or Path(model_id).name != model_id: raise ValueError("MODEL_ID deve ser um componente de caminho seguro.")
    return root / model_id


def next_retry_directory(model_directory: Path) -> Path:
    retries = model_directory / "retries"
    number = 1
    while (retries / f"retry_{number:02d}").exists(): number += 1
    return retries / f"retry_{number:02d}"


def generate_workbooks(zip_path: Path, prepared: Iterable[PreparedQuestion], valid: dict[str, dict[str, dict[str, Any]]], destination: Path, model_id: str) -> list[Path]:
    lookup = {item.question_id: item for item in prepared}; outputs = []
    with zipfile.ZipFile(zip_path) as archive:
        for question_id, assessments in valid.items():
            item = lookup[question_id]; path = destination / f"{item.workbook.folder}_{model_id}.xlsx"
            if path.exists(): raise FileExistsError(path)
            book = load_workbook(BytesIO(archive.read(item.workbook.member_name))); sheet = book["Validate_Entities"]
            headers = {sheet.cell(1, col).value: col for col in range(1, sheet.max_column + 1)}
            for row in range(2, sheet.max_row + 1):
                assessment = assessments[sheet.cell(row, headers["Mention_ID"]).value]
                sheet.cell(row, headers["Priority"]).value = assessment["Priority"]
            if "Suggested_priority" in headers:
                removed = headers["Suggested_priority"]
                widths = {column: sheet.column_dimensions[get_column_letter(column)].width for column in range(removed, sheet.max_column + 1)}
                old_max_column = sheet.max_column
                sheet.delete_cols(removed)
                for column in range(removed, old_max_column):
                    sheet.column_dimensions[get_column_letter(column)].width = widths[column + 1]
            headers = {sheet.cell(1, col).value: col for col in range(1, sheet.max_column + 1)}
            justification_column = headers.get("model_justification")
            if justification_column is None:
                priority_column = headers["Priority"]
                justification_column = priority_column + 1
                sheet.insert_cols(justification_column)
                for row in range(1, sheet.max_row + 1):
                    sheet.cell(row, justification_column)._style = copy(sheet.cell(row, priority_column)._style)
                    sheet.cell(row, justification_column).number_format = sheet.cell(row, priority_column).number_format
                sheet.cell(1, justification_column).value = "model_justification"
                sheet.column_dimensions[get_column_letter(justification_column)].width = 60
            headers = {sheet.cell(1, col).value: col for col in range(1, sheet.max_column + 1)}
            for row in range(2, sheet.max_row + 1):
                mention_id = sheet.cell(row, headers["Mention_ID"]).value
                sheet.cell(row, headers["model_justification"]).value = assessments[mention_id]["justification"]
            sheet.auto_filter.ref = f"A1:{get_column_letter(sheet.max_column)}{sheet.max_row}"
            buffer = BytesIO(); book.save(buffer); load_workbook(BytesIO(buffer.getvalue()))
            with path.open("xb") as file: file.write(buffer.getvalue())
            outputs.append(path)
    return outputs
