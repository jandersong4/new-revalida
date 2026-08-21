"""Preparação e métricas descritivas das prioridades de entidades.

As funções deste módulo leem planilhas apenas para consulta e mantêm os dados
consolidados em memória. Nenhuma função persiste tabelas, gráficos ou planilhas.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from importlib import metadata
from io import BytesIO
from pathlib import Path, PurePosixPath
import re
from typing import Any, Iterable
import zipfile

import matplotlib.pyplot as plt
from matplotlib.colors import Colormap
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from scipy.stats import spearmanr


HUMAN_NAME_TO_CODE = {
    "Alexandre": "H1",
    "Arthur": "H2",
    "Helena": "H3",
    "Laura": "H4",
    "Martina": "H5",
}
HUMAN_CODES = tuple(HUMAN_NAME_TO_CODE.values())
REQUIRED_COLUMNS = (
    "Mention_ID",
    "Question_ID",
    "Preannotated_mention",
    "Priority",
)
QUESTION_FOLDER_PATTERN = re.compile(r"\d{4}_\d+")


@dataclass(frozen=True)
class AnalysisDataset:
    """Dados e metadados de auditoria para os notebooks de análise."""

    data: pd.DataFrame
    model_ids: tuple[str, ...]
    question_audit: pd.DataFrame
    model_audit: pd.DataFrame
    human_file_audit: pd.DataFrame
    missing_by_rater: pd.DataFrame
    library_versions: dict[str, str]

    @property
    def eligible_questions(self) -> tuple[str, ...]:
        return tuple(
            self.question_audit.loc[
                self.question_audit["status"].eq("eligible"), "question_id"
            ].tolist()
        )


@dataclass(frozen=True)
class MetricTables:
    """Tabelas associadas a uma métrica por entidade, questão e resumo."""

    by_entity: pd.DataFrame
    by_question: pd.DataFrame
    summary: pd.DataFrame


def human_name_from_filename(filename: str | PurePosixPath) -> str | None:
    """Retorna um nome humano reconhecido ou ``None`` para arquivos ignorados."""

    path = PurePosixPath(filename)
    stem = path.stem.strip()
    if stem.lower().startswith("revalida_") or "_" not in stem:
        return None
    candidate = stem.rsplit("_", 1)[-1].strip()
    if candidate.lower() == "revalida":
        return None
    return candidate if candidate in HUMAN_NAME_TO_CODE else None


def _as_valid_priority(value: Any, *, source: str) -> float:
    """Converte uma prioridade válida a ``float`` ou retorna ``np.nan``."""

    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan
    if isinstance(value, bool):
        raise ValueError(f"{source}: prioridade booleana inválida: {value!r}")
    if isinstance(value, (int, np.integer)):
        numeric = int(value)
    elif isinstance(value, (float, np.floating)) and float(value).is_integer():
        numeric = int(value)
    else:
        raise ValueError(f"{source}: prioridade inválida: {value!r}")
    if not 1 <= numeric <= 5:
        raise ValueError(f"{source}: prioridade fora da escala 1–5: {numeric}")
    return float(numeric)


def _read_workbook(data: bytes, *, source: str) -> pd.DataFrame:
    """Lê a aba analítica de uma planilha e valida seus identificadores."""

    book = load_workbook(BytesIO(data), read_only=True, data_only=True)
    if "Validate_Entities" not in book.sheetnames:
        raise ValueError(f"{source}: aba Validate_Entities ausente.")
    sheet = book["Validate_Entities"]
    iterator = sheet.iter_rows(values_only=True)
    try:
        headers = tuple(next(iterator))
    except StopIteration as error:
        raise ValueError(f"{source}: aba Validate_Entities vazia.") from error
    missing = set(REQUIRED_COLUMNS) - set(headers)
    if missing:
        raise ValueError(f"{source}: colunas ausentes: {sorted(missing)}")
    rows = [
        dict(zip(headers, row))
        for row in iterator
        if any(value is not None for value in row)
    ]
    frame = pd.DataFrame(rows, columns=headers)
    if frame.empty:
        raise ValueError(f"{source}: não há entidades na planilha.")
    for column in ("Mention_ID", "Question_ID", "Preannotated_mention"):
        values = frame[column]
        if values.isna().any() or values.astype(str).str.strip().eq("").any():
            raise ValueError(f"{source}: {column} ausente ou vazio.")
    if frame["Mention_ID"].duplicated().any():
        raise ValueError(f"{source}: Mention_ID duplicado.")
    question_ids = frame["Question_ID"].astype(str).unique()
    if len(question_ids) != 1:
        raise ValueError(f"{source}: Question_ID não é único.")
    return frame.loc[:, list(REQUIRED_COLUMNS)].copy()


def _question_id_from_folder(folder: str) -> str:
    return f"revalida_{folder}"


def _validate_priority_column(frame: pd.DataFrame, *, source: str) -> pd.DataFrame:
    output = frame.copy()
    output["Priority"] = [
        _as_valid_priority(value, source=source) for value in output["Priority"]
    ]
    return output


def _archive_members_by_question(zip_path: Path) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.namelist():
            path = PurePosixPath(member)
            if path.suffix.lower() != ".xlsx":
                continue
            if QUESTION_FOLDER_PATTERN.fullmatch(path.parent.name):
                grouped[path.parent.name].append(member)
    return grouped


def _base_member(members: Iterable[str]) -> str | None:
    bases = [
        member
        for member in members
        if PurePosixPath(member).name.strip().lower().startswith("revalida_")
    ]
    return bases[0] if len(bases) == 1 else None


def _human_members(members: Iterable[str]) -> tuple[dict[str, str], str | None]:
    selected: dict[str, str] = {}
    for member in members:
        human_name = human_name_from_filename(member)
        if human_name is None:
            continue
        code = HUMAN_NAME_TO_CODE[human_name]
        if code in selected:
            return {}, f"arquivo duplicado para {code}"
        selected[code] = member
    missing = [code for code in HUMAN_CODES if code not in selected]
    if missing:
        return {}, f"anotadores ausentes: {', '.join(missing)}"
    return selected, None


def _question_records(
    zip_path: Path,
    folder: str,
    members: list[str],
) -> tuple[pd.DataFrame | None, dict[str, str], str | None]:
    """Retorna as entidades consolidadas de uma questão ou seu motivo de exclusão."""

    base_member = _base_member(members)
    if base_member is None:
        return None, {}, "planilha-base ausente ou ambígua"
    human_members, reason = _human_members(members)
    if reason:
        return None, {}, reason

    try:
        with zipfile.ZipFile(zip_path) as archive:
            base = _read_workbook(
                archive.read(base_member), source=f"{zip_path.name}:{base_member}"
            )
            human_frames = {
                code: _validate_priority_column(
                    _read_workbook(
                        archive.read(member), source=f"{zip_path.name}:{member}"
                    ),
                    source=f"{zip_path.name}:{member}",
                )
                for code, member in human_members.items()
            }
    except (KeyError, ValueError, zipfile.BadZipFile) as error:
        return None, {}, str(error)

    expected_question_id = _question_id_from_folder(folder)
    if base["Question_ID"].iat[0] != expected_question_id:
        return None, {}, "Question_ID da planilha-base não corresponde à pasta"
    base_ids = tuple(base["Mention_ID"])
    for code, frame in human_frames.items():
        if frame["Question_ID"].iat[0] != expected_question_id:
            return None, {}, f"{code}: Question_ID não corresponde à pasta"
        if tuple(frame["Mention_ID"]) != base_ids:
            return None, {}, f"{code}: Mention_IDs não correspondem à planilha-base"
        if frame["Priority"].notna().sum() == 0:
            return None, {}, f"{code}: nenhuma prioridade válida"

    records = base.loc[:, ["Question_ID", "Mention_ID", "Preannotated_mention"]].copy()
    records = records.rename(columns={"Question_ID": "question_id"})
    records["entity_order"] = np.arange(1, len(records) + 1)
    for code in HUMAN_CODES:
        records[code] = human_frames[code]["Priority"].to_numpy()
    records["human_n"] = records.loc[:, HUMAN_CODES].notna().sum(axis=1)
    records["human_mean"] = records.loc[:, HUMAN_CODES].mean(axis=1, skipna=True)
    return records, human_members, None


def _eligible_models(
    records: pd.DataFrame,
    results_root: Path,
) -> tuple[pd.DataFrame, tuple[str, ...], pd.DataFrame]:
    """Inclui apenas modelos completos para todas as questões elegíveis."""

    expected_ids = {
        question_id: tuple(group["Mention_ID"])
        for question_id, group in records.groupby("question_id", sort=False)
    }
    output = records.copy()
    audits: list[dict[str, Any]] = []
    model_ids: list[str] = []
    if not results_root.exists():
        return output, (), pd.DataFrame(
            [{"model_id": "<results_root>", "status": "ignored", "reason": "diretório ausente"}]
        )

    for model_directory in sorted(path for path in results_root.iterdir() if path.is_dir()):
        model_id = model_directory.name
        workbooks_by_question: dict[str, list[Path]] = defaultdict(list)
        read_error: str | None = None
        frames: dict[str, pd.DataFrame] = {}
        for path in sorted(model_directory.glob("*.xlsx")):
            try:
                frame = _validate_priority_column(
                    _read_workbook(path.read_bytes(), source=str(path)), source=str(path)
                )
            except (OSError, ValueError) as error:
                read_error = str(error)
                break
            question_id = str(frame["Question_ID"].iat[0])
            if question_id in expected_ids:
                workbooks_by_question[question_id].append(path)
                frames[question_id] = frame
        if read_error:
            audits.append({"model_id": model_id, "status": "ignored", "reason": read_error})
            continue
        missing = [question_id for question_id in expected_ids if question_id not in workbooks_by_question]
        duplicates = [
            question_id
            for question_id, paths in workbooks_by_question.items()
            if len(paths) != 1
        ]
        if missing or duplicates:
            reasons = []
            if missing:
                reasons.append(f"questões ausentes: {', '.join(missing)}")
            if duplicates:
                reasons.append(f"questões duplicadas: {', '.join(duplicates)}")
            audits.append({"model_id": model_id, "status": "ignored", "reason": "; ".join(reasons)})
            continue
        mismatch = next(
            (
                question_id
                for question_id, expected in expected_ids.items()
                if tuple(frames[question_id]["Mention_ID"]) != expected
            ),
            None,
        )
        if mismatch:
            audits.append(
                {
                    "model_id": model_id,
                    "status": "ignored",
                    "reason": f"{mismatch}: Mention_IDs não correspondem às entidades humanas",
                }
            )
            continue
        priorities = pd.concat(
            [
                frames[question_id][["Mention_ID", "Priority"]].assign(question_id=question_id)
                for question_id in expected_ids
            ],
            ignore_index=True,
        )
        lookup = priorities.set_index(["question_id", "Mention_ID"])["Priority"]
        output[model_id] = [
            lookup[(row.question_id, row.Mention_ID)]
            for row in output.itertuples(index=False)
        ]
        model_ids.append(model_id)
        audits.append({"model_id": model_id, "status": "eligible", "reason": ""})

    if model_ids:
        output["llm_consensus"] = output.loc[:, model_ids].mean(axis=1)
    else:
        output["llm_consensus"] = np.nan
    return output, tuple(model_ids), pd.DataFrame(audits, columns=["model_id", "status", "reason"])


def _library_versions() -> dict[str, str]:
    packages = ("pandas", "numpy", "openpyxl", "scipy", "matplotlib", "krippendorff")
    versions: dict[str, str] = {}
    for package in packages:
        try:
            versions[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            versions[package] = "unavailable"
    return versions


def prepare_analysis_data(zip_path: Path, results_root: Path) -> AnalysisDataset:
    """Prepara o corpus analítico e todos os metadados de auditoria em memória."""

    grouped = _archive_members_by_question(zip_path)
    question_audit: list[dict[str, str]] = []
    human_file_audit: list[dict[str, str]] = []
    question_frames: list[pd.DataFrame] = []
    for folder in sorted(grouped, key=lambda value: tuple(map(int, value.split("_")))):
        question_id = _question_id_from_folder(folder)
        records, selected_humans, reason = _question_records(
            zip_path, folder, grouped[folder]
        )
        if reason:
            question_audit.append(
                {"question_id": question_id, "folder": folder, "status": "ignored", "reason": reason}
            )
            continue
        question_audit.append(
            {"question_id": question_id, "folder": folder, "status": "eligible", "reason": ""}
        )
        for code, member in selected_humans.items():
            human_file_audit.append(
                {"question_id": question_id, "human_code": code, "member_name": member}
            )
        question_frames.append(records)
    if not question_frames:
        raise ValueError("Nenhuma questão humana elegível foi encontrada.")

    data = pd.concat(question_frames, ignore_index=True)
    data, model_ids, model_audit = _eligible_models(data, results_root)
    missing = data.loc[:, HUMAN_CODES].isna().sum().rename_axis("rater").reset_index(name="missing_values")
    return AnalysisDataset(
        data=data,
        model_ids=model_ids,
        question_audit=pd.DataFrame(question_audit),
        model_audit=model_audit,
        human_file_audit=pd.DataFrame(human_file_audit),
        missing_by_rater=missing,
        library_versions=_library_versions(),
    )


def descriptive_entity_table(dataset: AnalysisDataset) -> pd.DataFrame:
    """Retorna a tabela comparativa permitida para o notebook de heatmaps."""

    columns = (
        "question_id",
        "Mention_ID",
        "Preannotated_mention",
        "human_mean",
        "human_n",
        "llm_consensus",
    )
    return dataset.data.loc[:, columns].copy()


def heatmap_frame(dataset: AnalysisDataset, question_id: str) -> pd.DataFrame:
    """Prepara as colunas e a ordenação de um heatmap por questão."""

    if question_id not in dataset.eligible_questions:
        raise KeyError(f"Questão não elegível: {question_id}")
    columns = list(HUMAN_CODES) + list(dataset.model_ids) + ["llm_consensus"]
    frame = dataset.data.loc[dataset.data["question_id"].eq(question_id)].copy()
    frame = frame.sort_values(
        ["human_mean", "entity_order"], ascending=[False, True], na_position="last"
    )
    frame["entity_label"] = frame.apply(
        lambda row: f"{row['Preannotated_mention']} [{row['Mention_ID']}]", axis=1
    )
    return frame.set_index("entity_label").loc[:, columns]


def plot_heatmap(dataset: AnalysisDataset, question_id: str) -> plt.Figure:
    """Cria, sem salvar, o heatmap de uma questão elegível."""

    frame = heatmap_frame(dataset, question_id)
    values = frame.to_numpy(dtype=float)
    masked = np.ma.masked_invalid(values)
    cmap: Colormap = plt.colormaps["YlOrRd"].copy()
    cmap.set_bad("#d9d9d9")
    figure, axis = plt.subplots(
        figsize=(max(8, len(frame.columns) * 1.45), max(4, len(frame) * 0.42))
    )
    image = axis.imshow(masked, aspect="auto", vmin=1, vmax=5, cmap=cmap)
    axis.set_xticks(range(len(frame.columns)), labels=[
        "LLM_CONSENSUS" if column == "llm_consensus" else column
        for column in frame.columns
    ], rotation=35, ha="right")
    axis.set_yticks(range(len(frame.index)), labels=frame.index)
    for row_index, row in enumerate(values):
        for column_index, value in enumerate(row):
            label = "NA" if np.isnan(value) else f"{value:.2f}".rstrip("0").rstrip(".")
            axis.text(column_index, row_index, label, ha="center", va="center", fontsize=8)
    if len(HUMAN_CODES) < len(frame.columns):
        axis.axvline(len(HUMAN_CODES) - 0.5, color="black", linewidth=1.2)
    if dataset.model_ids:
        axis.axvline(len(HUMAN_CODES) + len(dataset.model_ids) - 0.5, color="black", linewidth=1.2)
    axis.set_title(f"Prioridades por entidade — {question_id}")
    colorbar = figure.colorbar(image, ax=axis, ticks=[1, 2, 3, 4, 5])
    colorbar.set_label("Prioridade")
    figure.tight_layout()
    return figure


def calculate_mae(dataset: AnalysisDataset) -> MetricTables:
    """Calcula MAE por entidade, questão, resumo macro e resumo agrupado."""

    entity_tables: list[pd.DataFrame] = []
    question_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    for model_id in dataset.model_ids:
        entity = dataset.data.loc[:, ["question_id", "Mention_ID", "human_mean", model_id]].copy()
        entity = entity.rename(columns={model_id: "model_score"})
        entity["model_id"] = model_id
        entity["abs_error"] = (entity["model_score"] - entity["human_mean"]).abs()
        entity_tables.append(entity)
        for question_id, group in entity.groupby("question_id", sort=False):
            valid = group["abs_error"].dropna()
            question_rows.append(
                {
                    "question_id": question_id,
                    "model_id": model_id,
                    "n_entities": len(valid),
                    "mae": valid.mean() if len(valid) else np.nan,
                    "status": "ok" if len(valid) else "insufficient_pairs",
                }
            )
        by_question_for_model = [
            row for row in question_rows if row["model_id"] == model_id and row["status"] == "ok"
        ]
        all_valid = entity["abs_error"].dropna()
        summary_rows.append(
            {
                "model_id": model_id,
                "macro_mae": np.mean([row["mae"] for row in by_question_for_model]) if by_question_for_model else np.nan,
                "pooled_mae": all_valid.mean() if len(all_valid) else np.nan,
                "valid_questions": len(by_question_for_model),
                "n_pairs": len(all_valid),
                "status": "ok" if by_question_for_model else "insufficient_pairs",
            }
        )
    return MetricTables(
        by_entity=pd.concat(entity_tables, ignore_index=True) if entity_tables else pd.DataFrame(),
        by_question=pd.DataFrame(question_rows),
        summary=pd.DataFrame(summary_rows),
    )


def _spearman_result(frame: pd.DataFrame) -> tuple[float, int, str]:
    valid = frame.dropna(subset=["human_mean", "model_score"])
    n_pairs = len(valid)
    if n_pairs < 2:
        return np.nan, n_pairs, "insufficient_pairs"
    if valid["human_mean"].nunique() <= 1 or valid["model_score"].nunique() <= 1:
        return np.nan, n_pairs, "constant_input"
    coefficient = spearmanr(valid["human_mean"], valid["model_score"]).statistic
    return float(coefficient), n_pairs, "ok"


def calculate_spearman(dataset: AnalysisDataset) -> MetricTables:
    """Calcula Spearman por questão, resumo macro e resultado agrupado."""

    question_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    entity_tables: list[pd.DataFrame] = []
    for model_id in dataset.model_ids:
        entity = dataset.data.loc[:, ["question_id", "Mention_ID", "human_mean", model_id]].copy()
        entity = entity.rename(columns={model_id: "model_score"})
        entity["model_id"] = model_id
        entity_tables.append(entity)
        for question_id, group in entity.groupby("question_id", sort=False):
            coefficient, n_pairs, status = _spearman_result(group)
            question_rows.append(
                {
                    "question_id": question_id,
                    "model_id": model_id,
                    "n_entities": n_pairs,
                    "spearman": coefficient,
                    "status": status,
                }
            )
        by_question_for_model = [
            row for row in question_rows if row["model_id"] == model_id and row["status"] == "ok"
        ]
        pooled, pooled_pairs, pooled_status = _spearman_result(entity)
        values = np.array([row["spearman"] for row in by_question_for_model], dtype=float)
        summary_rows.append(
            {
                "model_id": model_id,
                "macro_spearman": values.mean() if len(values) else np.nan,
                "pooled_spearman": pooled,
                "pooled_status": pooled_status,
                "median_spearman": np.median(values) if len(values) else np.nan,
                "min_spearman": values.min() if len(values) else np.nan,
                "max_spearman": values.max() if len(values) else np.nan,
                "valid_questions": len(values),
                "n_pairs": pooled_pairs,
                "status": "ok" if len(values) else "insufficient_pairs",
            }
        )
    return MetricTables(
        by_entity=pd.concat(entity_tables, ignore_index=True) if entity_tables else pd.DataFrame(),
        by_question=pd.DataFrame(question_rows),
        summary=pd.DataFrame(summary_rows),
    )


def _krippendorff_alpha(matrix: np.ndarray) -> tuple[float, str]:
    """Executa a biblioteca aprovada, preservando ausências como ``np.nan``."""

    if matrix.shape[0] < 2:
        return np.nan, "insufficient_raters"
    observed = matrix[~np.isnan(matrix)]
    if len(observed) < 2 or len(np.unique(observed)) < 2:
        return np.nan, "insufficient_variability"
    try:
        import krippendorff
    except ImportError as error:
        raise ImportError(
            "A biblioteca 'krippendorff' é necessária para o Alpha ordinal. "
            "Instale-a somente após autorização para adicionar dependências."
        ) from error
    try:
        return float(
            krippendorff.alpha(reliability_data=matrix, level_of_measurement="ordinal")
        ), "ok"
    except (ValueError, ZeroDivisionError) as error:
        return np.nan, f"not_calculable: {error}"


def calculate_krippendorff_alpha(dataset: AnalysisDataset) -> MetricTables:
    """Calcula Alpha ordinal global e exploratório por questão nos três grupos."""

    groups = {
        "Humans": list(HUMAN_CODES),
        "LLMs": list(dataset.model_ids),
        "Humans + LLMs": list(HUMAN_CODES) + list(dataset.model_ids),
    }
    global_rows: list[dict[str, Any]] = []
    question_rows: list[dict[str, Any]] = []
    for group_name, columns in groups.items():
        matrix = dataset.data.loc[:, columns].to_numpy(dtype=float).T if columns else np.empty((0, len(dataset.data)))
        alpha, status = _krippendorff_alpha(matrix)
        global_rows.append(
            {
                "group": group_name,
                "n_raters": len(columns),
                "n_units": len(dataset.data),
                "missing_values": int(np.isnan(matrix).sum()),
                "alpha_ordinal": alpha,
                "status": status,
            }
        )
        for question_id, frame in dataset.data.groupby("question_id", sort=False):
            question_matrix = frame.loc[:, columns].to_numpy(dtype=float).T if columns else np.empty((0, len(frame)))
            question_alpha, question_status = _krippendorff_alpha(question_matrix)
            question_rows.append(
                {
                    "question_id": question_id,
                    "group": group_name,
                    "n_raters": len(columns),
                    "n_units": len(frame),
                    "missing_values": int(np.isnan(question_matrix).sum()),
                    "alpha_ordinal": question_alpha,
                    "status": question_status,
                }
            )
    return MetricTables(
        by_entity=pd.DataFrame(),
        by_question=pd.DataFrame(question_rows),
        summary=pd.DataFrame(global_rows),
    )


def plot_mae_summary(metrics: MetricTables) -> plt.Figure:
    """Cria o gráfico de barras do MAE macro, sem salvar a figura."""

    frame = metrics.summary.loc[metrics.summary["status"].eq("ok")]
    figure, axis = plt.subplots(figsize=(max(6, len(frame) * 1.3), 4.5))
    axis.bar(frame["model_id"], frame["macro_mae"], color="#4c78a8")
    axis.set_title("MAE macro por questão em relação à média humana")
    axis.set_xlabel("Modelo")
    axis.set_ylabel("MAE")
    axis.set_ylim(bottom=0)
    figure.tight_layout()
    return figure


def plot_mae_by_question(metrics: MetricTables) -> plt.Figure:
    """Cria o dot plot de MAE por questão."""

    frame = metrics.by_question.loc[metrics.by_question["status"].eq("ok")]
    figure, axis = plt.subplots(figsize=(max(8, frame["question_id"].nunique() * 0.8), 4.5))
    for model_id, group in frame.groupby("model_id", sort=False):
        axis.scatter(group["question_id"], group["mae"], label=model_id)
    axis.set_title("MAE por questão")
    axis.set_xlabel("Questão")
    axis.set_ylabel("MAE")
    axis.set_ylim(bottom=0)
    axis.tick_params(axis="x", rotation=45)
    axis.legend(title="Modelo")
    figure.tight_layout()
    return figure


def plot_spearman_by_question(metrics: MetricTables) -> plt.Figure:
    """Cria o dot plot de Spearman por questão."""

    frame = metrics.by_question.loc[metrics.by_question["status"].eq("ok")]
    figure, axis = plt.subplots(figsize=(max(8, frame["question_id"].nunique() * 0.8), 4.5))
    for model_id, group in frame.groupby("model_id", sort=False):
        axis.scatter(group["question_id"], group["spearman"], label=model_id)
    axis.axhline(0, color="black", linewidth=0.8)
    axis.set_title("Correlação de Spearman por questão")
    axis.set_xlabel("Questão")
    axis.set_ylabel("Spearman rho")
    axis.set_ylim(-1, 1)
    axis.tick_params(axis="x", rotation=45)
    axis.legend(title="Modelo")
    figure.tight_layout()
    return figure


def plot_spearman_distribution(metrics: MetricTables) -> plt.Figure:
    """Cria um gráfico de distribuição sem aleatoriedade para Spearman."""

    frame = metrics.by_question.loc[metrics.by_question["status"].eq("ok")]
    models = list(frame["model_id"].drop_duplicates())
    figure, axis = plt.subplots(figsize=(max(6, len(models) * 1.5), 4.5))
    values = [frame.loc[frame["model_id"].eq(model), "spearman"].to_numpy() for model in models]
    if values:
        axis.boxplot(values, labels=models, showfliers=False)
        for index, model_values in enumerate(values, start=1):
            offsets = np.linspace(-0.08, 0.08, len(model_values)) if len(model_values) > 1 else np.array([0.0])
            axis.scatter(np.full(len(model_values), index) + offsets, model_values, alpha=0.8)
    axis.axhline(0, color="black", linewidth=0.8)
    axis.set_title("Distribuição de Spearman entre questões")
    axis.set_ylabel("Spearman rho")
    axis.set_ylim(-1, 1)
    figure.tight_layout()
    return figure


def plot_alpha_global(metrics: MetricTables) -> plt.Figure:
    """Cria o gráfico de barras do Alpha global."""

    frame = metrics.summary.copy()
    figure, axis = plt.subplots(figsize=(7, 4.5))
    axis.bar(frame["group"], frame["alpha_ordinal"], color="#59a14f")
    axis.axhline(0, color="black", linewidth=0.8)
    axis.set_title("Krippendorff's Alpha ordinal por grupo")
    axis.set_ylabel("Krippendorff's Alpha")
    axis.tick_params(axis="x", rotation=20)
    figure.tight_layout()
    return figure


def plot_alpha_by_question(metrics: MetricTables) -> plt.Figure:
    """Cria o dot plot exploratório de Alpha por questão."""

    frame = metrics.by_question.loc[metrics.by_question["status"].eq("ok")]
    figure, axis = plt.subplots(figsize=(max(8, frame["question_id"].nunique() * 0.8), 4.5))
    for group, values in frame.groupby("group", sort=False):
        axis.scatter(values["question_id"], values["alpha_ordinal"], label=group)
    axis.axhline(0, color="black", linewidth=0.8)
    axis.set_title("Krippendorff's Alpha ordinal por questão")
    axis.set_xlabel("Questão")
    axis.set_ylabel("Krippendorff's Alpha")
    axis.tick_params(axis="x", rotation=45)
    axis.legend(title="Grupo")
    figure.tight_layout()
    return figure
