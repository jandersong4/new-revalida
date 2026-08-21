from __future__ import annotations

from pathlib import Path
import sys
import zipfile

import numpy as np
from openpyxl import Workbook
import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from grade_entities_analysis import (  # noqa: E402
    HUMAN_CODES,
    calculate_krippendorff_alpha,
    calculate_mae,
    calculate_spearman,
    heatmap_frame,
    human_name_from_filename,
    prepare_analysis_data,
)


HUMAN_NAMES = ("Alexandre", "Arthur", "Helena", "Laura", "Martina")


def _write_workbook(path: Path, question_id: str, priorities: list[int | None]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Validate_Entities"
    sheet.append(["Mention_ID", "Question_ID", "Preannotated_mention", "Priority", "Validate_entity"])
    for index, priority in enumerate(priorities, start=1):
        sheet.append([f"{question_id}_E{index:03d}", question_id, f"menção {index}", priority, "No"])
    workbook.save(path)


def _add_question(
    archive: zipfile.ZipFile,
    tmp_path: Path,
    folder: str,
    human_priorities: dict[str, list[int | None]],
) -> None:
    question_id = f"revalida_{folder}"
    files: list[tuple[str, list[int | None]]] = [
        (f"revalida_{folder}.xlsx", [None] * len(next(iter(human_priorities.values()))))
    ]
    files.extend((f"{folder}_{name}.xlsx", priorities) for name, priorities in human_priorities.items())
    files.append((f"{folder}_InsiraNome.xlsx", [None] * len(next(iter(human_priorities.values())))))
    for filename, priorities in files:
        path = tmp_path / filename
        _write_workbook(path, question_id, priorities)
        archive.write(path, f"Planilhas/{folder}/{filename}")


def _build_sources(
    tmp_path: Path,
    questions: dict[str, dict[str, list[int | None]]],
    models: dict[str, dict[str, list[int | None]]],
) -> tuple[Path, Path]:
    zip_path = tmp_path / "humanos.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        for folder, human_priorities in questions.items():
            _add_question(archive, tmp_path, folder, human_priorities)
    results_root = tmp_path / "llm_results"
    for model_id, model_questions in models.items():
        directory = results_root / model_id
        directory.mkdir(parents=True)
        for folder, priorities in model_questions.items():
            question_id = f"revalida_{folder}"
            _write_workbook(directory / f"{folder}_{model_id}.xlsx", question_id, priorities)
    return zip_path, results_root


def _human_scores(*, fifth: list[int | None] | None = None) -> dict[str, list[int | None]]:
    return {
        "Alexandre": [1, 5],
        "Arthur": [2, 4],
        "Helena": [3, 3],
        "Laura": [4, 2],
        "Martina": fifth if fifth is not None else [5, 1],
    }


def test_human_name_detection_normalizes_spaces_and_ignores_non_humans() -> None:
    assert human_name_from_filename("2025_84_Martina .xlsx") == "Martina"
    assert human_name_from_filename("2025_84_Alexandre.xlsx") == "Alexandre"
    assert human_name_from_filename("revalida_2025_84.xlsx") is None
    assert human_name_from_filename("2025_84_revalida.xlsx") is None
    assert human_name_from_filename("2025_84_InsiraNome.xlsx") is None
    assert human_name_from_filename("2025_84_Martina3.xlsx") is None


def test_prepare_excludes_question_with_human_without_valid_priority(tmp_path: Path) -> None:
    blank = _human_scores(fifth=[None, None])
    valid = _human_scores()
    zip_path, results_root = _build_sources(
        tmp_path,
        {"2024_1": blank, "2024_2": valid},
        {"model-complete": {"2024_2": [2, 3]}},
    )

    dataset = prepare_analysis_data(zip_path, results_root)

    assert dataset.eligible_questions == ("revalida_2024_2",)
    ignored = dataset.question_audit.loc[
        dataset.question_audit["question_id"].eq("revalida_2024_1")
    ].iloc[0]
    assert ignored["status"] == "ignored"
    assert "H5: nenhuma prioridade válida" in ignored["reason"]


def test_prepare_preserves_entities_and_uses_available_human_scores(tmp_path: Path) -> None:
    zip_path, results_root = _build_sources(
        tmp_path,
        {"2024_1": _human_scores(fifth=[None, 1])},
        {"model-complete": {"2024_1": [2, 3]}},
    )

    dataset = prepare_analysis_data(zip_path, results_root)

    assert tuple(dataset.data["Mention_ID"]) == (
        "revalida_2024_1_E001",
        "revalida_2024_1_E002",
    )
    assert dataset.data.loc[0, "human_n"] == 4
    assert dataset.data.loc[0, "human_mean"] == pytest.approx(2.5)
    assert dataset.data.loc[1, "human_n"] == 5
    assert dataset.data.loc[1, "human_mean"] == pytest.approx(3.0)
    assert tuple(dataset.data.loc[:, HUMAN_CODES].columns) == HUMAN_CODES
    assert dataset.model_ids == ("model-complete",)
    assert dataset.data.loc[0, "llm_consensus"] == 2


def test_prepare_ignores_model_without_all_eligible_questions(tmp_path: Path) -> None:
    zip_path, results_root = _build_sources(
        tmp_path,
        {"2024_1": _human_scores(), "2024_2": _human_scores()},
        {
            "complete": {"2024_1": [2, 3], "2024_2": [2, 3]},
            "incomplete": {"2024_1": [2, 3]},
        },
    )

    dataset = prepare_analysis_data(zip_path, results_root)

    assert dataset.model_ids == ("complete",)
    audit = dataset.model_audit.set_index("model_id")
    assert audit.loc["incomplete", "status"] == "ignored"
    assert "questões ausentes" in audit.loc["incomplete", "reason"]


def test_heatmap_frame_uses_humans_models_and_consensus_in_order(tmp_path: Path) -> None:
    zip_path, results_root = _build_sources(
        tmp_path,
        {"2024_1": _human_scores()},
        {"model-complete": {"2024_1": [2, 3]}},
    )
    dataset = prepare_analysis_data(zip_path, results_root)

    frame = heatmap_frame(dataset, "revalida_2024_1")

    assert tuple(frame.columns) == (*HUMAN_CODES, "model-complete", "llm_consensus")
    assert "[revalida_2024_1_E001]" in frame.index[0]


def test_mae_reports_macro_and_pooled_results(tmp_path: Path) -> None:
    zip_path, results_root = _build_sources(
        tmp_path,
        {"2024_1": _human_scores()},
        {"model-complete": {"2024_1": [2, 3]}},
    )
    metrics = calculate_mae(prepare_analysis_data(zip_path, results_root))

    by_question = metrics.by_question.iloc[0]
    assert by_question["n_entities"] == 2
    assert by_question["mae"] == pytest.approx(0.5)
    summary = metrics.summary.iloc[0]
    assert summary["macro_mae"] == pytest.approx(0.5)
    assert summary["pooled_mae"] == pytest.approx(0.5)


def test_spearman_marks_constant_model_as_not_calculable(tmp_path: Path) -> None:
    zip_path, results_root = _build_sources(
        tmp_path,
        {"2024_1": _human_scores()},
        {"model-constant": {"2024_1": [2, 2]}},
    )
    metrics = calculate_spearman(prepare_analysis_data(zip_path, results_root))

    result = metrics.by_question.iloc[0]
    assert result["status"] == "constant_input"
    assert np.isnan(result["spearman"])


def test_krippendorff_alpha_uses_three_approved_groups_when_available(tmp_path: Path) -> None:
    pytest.importorskip("krippendorff")
    zip_path, results_root = _build_sources(
        tmp_path,
        {"2024_1": _human_scores()},
        {
            "model-a": {"2024_1": [2, 3]},
            "model-b": {"2024_1": [3, 2]},
        },
    )

    metrics = calculate_krippendorff_alpha(prepare_analysis_data(zip_path, results_root))

    assert tuple(metrics.summary["group"]) == ("Humans", "LLMs", "Humans + LLMs")
    assert set(metrics.by_question["group"]) == {"Humans", "LLMs", "Humans + LLMs"}
