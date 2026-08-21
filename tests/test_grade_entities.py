from io import BytesIO
import json
from pathlib import Path
import zipfile

import pandas as pd
import pytest
from openpyxl import Workbook

from scripts.grade_entities import (
    PreparedQuestion, BaseWorkbook, _marked_context, load_questions,
    response_format, validate_batch_results,
)
from llm_calls import Open_ia_llm


def test_load_questions_accepts_optional_e_and_rejects_duplicates(tmp_path: Path) -> None:
    pd.DataFrame([{"question_id": "revalida_2020_1", "enunciado": "x", "A": "a", "B": "b", "C": "c", "D": "d"}]).to_csv(tmp_path / "a.csv", index=False)
    frame = load_questions(tmp_path)
    assert frame.loc[0, "E"] == ""
    pd.DataFrame([{"question_id": "revalida_2020_1", "enunciado": "x", "A": "a", "B": "b", "C": "c", "D": "d"}]).to_csv(tmp_path / "b.csv", index=False)
    with pytest.raises(ValueError, match="duplicado"):
        load_questions(tmp_path)


def test_marked_context_uses_tokens_to_select_repeated_surface() -> None:
    text = "aciclovir antes e aciclovir depois."
    spans = {1: (0, 9), 2: (10, 15), 3: (16, 17), 4: (18, 27), 5: (28, 34)}
    assert _marked_context(text, spans, "aciclovir", "4") == "aciclovir antes e <entidade>aciclovir</entidade> depois."


def test_response_schema_is_strict() -> None:
    schema = response_format()["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["entities"]["items"]["properties"]["Priority"]["maximum"] == 5
    assert "justification" in schema["properties"]["entities"]["items"]["required"]


def test_validate_batch_results_rejects_boolean_priority() -> None:
    item = PreparedQuestion("revalida_2020_1", BaseWorkbook("2020_1", "base.xlsx"), ("E1",), "prompt")
    result = {"custom_id": item.question_id, "response": {"body": {"choices": [{"message": {"content": json.dumps({"question_id": item.question_id, "entities": [{"Mention_ID": "E1", "Priority": True}]})}}]}}}
    summary = validate_batch_results([result], [item])
    assert not summary.valid and summary.invalid


def test_validate_batch_results_preserves_justification() -> None:
    item = PreparedQuestion("revalida_2020_1", BaseWorkbook("2020_1", "base.xlsx"), ("E1",), "prompt")
    payload = {"question_id": item.question_id, "entities": [{"Mention_ID": "E1", "Priority": 4, "justification": "Informação necessária para a decisão."}]}
    result = {"custom_id": item.question_id, "response": {"body": {"choices": [{"message": {"content": json.dumps(payload)}}]}}}
    summary = validate_batch_results([result], [item])
    assert summary.valid[item.question_id]["E1"]["justification"] == "Informação necessária para a decisão."


def test_jsonl_accepts_explicit_ids_and_response_format(tmp_path: Path) -> None:
    client = Open_ia_llm("test")
    output = client.create_jsonl_batch_file("gpt-4.1", 0, ["p"], tmp_path / "input.jsonl", 10000, False, None, ["question"], response_format())
    line = json.loads(output.read_text(encoding="utf-8"))
    assert line["custom_id"] == "question"
    assert line["body"]["response_format"]["type"] == "json_schema"
    assert "logprobs" not in line["body"]


def test_jsonl_uses_reasoning_compatible_parameters(tmp_path: Path) -> None:
    client = Open_ia_llm("test")
    output = client.create_jsonl_batch_file(
        "gpt-5.6-sol", 0, ["p"], tmp_path / "input.jsonl", 10000,
        True, 15, ["question"], response_format(), "high", 10000,
    )
    body = json.loads(output.read_text(encoding="utf-8"))["body"]
    assert body["model"] == "gpt-5.6-sol"
    assert body["reasoning_effort"] == "high"
    assert body["max_completion_tokens"] == 10000
    assert "max_tokens" not in body
    assert "temperature" not in body
    assert "logprobs" not in body
