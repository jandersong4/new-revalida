"""Testes da saida real do parser contra o padrao ouro (camadas a e c do plano).

Os arquivos sao lidos de REVALIDA_CONLLU_DIR (padrao: src/outputs/conllu). Se
nao existirem, os testes sao pulados. Nada aqui chama o UDPipe.

Limites (regra do plano de acao, semana 2): medir primeiro e fixar o limite do
conjunto alguns pontos abaixo do medido, para o teste funcionar como alarme de
regressao. Medicao de 08/12/2026, saida nova de 2012 + 2025 (UDPipe 2,
portuguese-porttinari-ud-2.17-251125), 133 sentencas do ouro comparadas:
UAS 95,34 e LAS 93,77. Limites fixados 3 pontos abaixo, arredondados para baixo.
Frase a frase, so listamos (python src/conllu_eval.py ... --report)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

import conllu_eval as E

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_PATH = REPO_ROOT / "data" / "gold" / "arborator_validated_v6.conllu"
CONLLU_DIR = Path(os.environ.get("REVALIDA_CONLLU_DIR", REPO_ROOT / "src" / "outputs" / "conllu"))
YEARS = (2012, 2025)

MIN_UAS = 92.0
MIN_LAS = 90.5

# Sentencas do ouro em que a tokenizacao do UDPipe difere da corrigida pela
# professora. Sao os casos de dominio (unidades, numeros com espaco de milhar,
# sigla + ponto). Se o pipeline passar a resolver algum, ou surgir um novo,
# o teste falha e a lista deve ser revista.
KNOWN_TOKENIZATION_DIFFERENCES = {
    "revalida_2012_q004-s05": "'2 050' (CSV) x '2050' (ouro)",
    "revalida_2012_q004-s08": "'mg/' e 'UI/' colados pelo UDPipe",
    "revalida_2012_q019-s03": "'38,1ºC' colado pelo UDPipe",
    "revalida_2012_q033-s02": "'38°C' colado pelo UDPipe",
    "revalida_2012_q071-s11": "'VDRL.' colado pelo UDPipe",
    "revalida_2012_q099-s03": "'9 500', '3 800', '10 600' (CSV) x numeros juntos (ouro)",
    "revalida_2025_q084-s05": "'mUI/' colado pelo UDPipe",
    "revalida_2025_q084-s06": "'mUI/' colado pelo UDPipe",
}

# Sentencas do ouro sem par na saida: texto do ouro diferente do pipeline
# (ver KNOWN_GOLD_DIVERGENCES em test_pre_parsing.py).
KNOWN_UNMATCHED = {
    "revalida_2012_q038-s02", "revalida_2012_q038-s03", "revalida_2012_q038-s04",
    "revalida_2012_q038-s05", "revalida_2012_q081-s09", "revalida_2025_q065-s04",
}


@pytest.fixture(scope="module")
def predicted() -> list[E.Sentence]:
    paths = [CONLLU_DIR / f"Frases_prova_{year}.conllu" for year in YEARS]
    missing = [p for p in paths if not p.exists()]
    if missing:
        pytest.skip(f"saida do parser ausente: {[str(p) for p in missing]}")
    return [sentence for path in paths for sentence in E.read_conllu(path)]


@pytest.fixture(scope="module")
def results(predicted: list[E.Sentence]) -> list[E.SentenceComparison]:
    if not GOLD_PATH.exists():
        pytest.skip(f"padrao ouro ausente: {GOLD_PATH}")
    return E.compare_to_gold(E.read_conllu(GOLD_PATH), predicted)


def test_output_has_no_structural_errors(predicted: list[E.Sentence]) -> None:
    errors = E.file_structural_errors(predicted)
    assert not errors, "\n".join(errors[:30])


def test_every_sentence_has_segment_label() -> None:
    for year in YEARS:
        path = CONLLU_DIR / f"Frases_prova_{year}.conllu"
        if not path.exists():
            pytest.skip(f"saida ausente: {path}")
        text = path.read_text(encoding="utf-8")
        assert text.count("# sent_id =") == text.count("# segment ="), path.name


def test_tokenization_differences_are_the_known_ones(results: list[E.SentenceComparison]) -> None:
    found = {r.gold_sent_id for r in results if r.status == "tokenizacao_diferente"}
    assert found == KNOWN_TOKENIZATION_DIFFERENCES.keys(), (
        f"novas: {sorted(found - KNOWN_TOKENIZATION_DIFFERENCES.keys())}; "
        f"resolvidas: {sorted(KNOWN_TOKENIZATION_DIFFERENCES.keys() - found)}"
    )


def test_unmatched_gold_sentences_are_the_known_ones(results: list[E.SentenceComparison]) -> None:
    found = {r.gold_sent_id for r in results if r.status == "sem_par"}
    assert found == KNOWN_UNMATCHED, (
        f"novas: {sorted(found - KNOWN_UNMATCHED)}; resolvidas: {sorted(KNOWN_UNMATCHED - found)}"
    )


def test_attachment_scores_stay_above_minimum(results: list[E.SentenceComparison]) -> None:
    summary = E.summarize(results)
    report = ", ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in summary.items())
    assert summary["UAS"] >= MIN_UAS, report
    assert summary["LAS"] >= MIN_LAS, report
