"""Testes unitarios do avaliador CoNLL-U (src/conllu_eval.py)."""

from __future__ import annotations

from pathlib import Path

import pytest

import conllu_eval as E


def token(i, form, head, deprel, upos="NOUN", lemma=None, feats="_", misc="_"):
    return "\t".join([str(i), form, lemma or form.lower(), upos, "_", feats, str(head), deprel, "_", misc])


def sentence_block(sent_id: str, text: str, *tokens: str) -> str:
    return "\n".join([f"# sent_id = {sent_id}", f"# text = {text}", *tokens]) + "\n"


def write(tmp_path: Path, name: str, *blocks: str) -> Path:
    path = tmp_path / name
    path.write_text("\n".join(blocks) + "\n", encoding="utf-8")
    return path


GOOD = sentence_block(
    "revalida_2012_q001-s01", "Dor no peito.",
    token(1, "Dor", 0, "root"),
    "2-3\tno\t_\t_\t_\t_\t_\t_\t_\t_",
    token(2, "em", 4, "case", upos="ADP"),
    token(3, "o", 4, "det", upos="DET"),
    token(4, "peito", 1, "nmod", misc="SpaceAfter=No"),
    token(5, ".", 1, "punct", upos="PUNCT"),
)


def errors_for(tmp_path: Path, block: str) -> list[str]:
    return E.file_structural_errors(E.read_conllu(write(tmp_path, "a.conllu", block)))


def test_valid_sentence_with_contraction_has_no_errors(tmp_path: Path) -> None:
    assert errors_for(tmp_path, GOOD) == []


def test_surface_text_uses_multiword_form_and_space_after(tmp_path: Path) -> None:
    (sentence,) = E.read_conllu(write(tmp_path, "a.conllu", GOOD))
    assert E.surface_text(sentence) == "Dor no peito."


@pytest.mark.parametrize(
    ("block", "message"),
    [
        (sentence_block("s1", "a b", token(1, "a", 0, "root"), token(2, "b", 0, "root")), "2 raizes"),
        (sentence_block("s1", "a b", token(1, "a", 2, "dep"), token(2, "b", 1, "dep")), "0 raizes"),
        (sentence_block("s1", "a b c", token(1, "a", 0, "root"), token(2, "b", 3, "dep"), token(3, "c", 2, "dep")), "ciclo"),
        (sentence_block("s1", "a b", token(1, "a", 0, "root"), token(3, "b", 1, "dep")), "IDs nao sequenciais"),
        (sentence_block("s1", "a b", token(1, "a", 0, "root"), token(2, "b", 9, "dep")), "HEAD invalido"),
        (sentence_block("s1", "a", token(1, "a", 0, "root", upos="NOME")), "UPOS invalida"),
        (sentence_block("s1", "a b", token(1, "a", 0, "root"), token(2, "b", 1, "sujeito")), "DEPREL invalida"),
        (sentence_block("s1", "a b", token(1, "a", 0, "root"), token(2, "b", 1, "root")), "HEAD=1 e DEPREL=root"),
        (sentence_block("s1", "texto outro", token(1, "a", 0, "root")), "nao bate com as FORMs"),
        (sentence_block("s1", "a", "1\ta\ta\tNOUN\t_\t_\t0\troot\t_"), "colunas"),
        ("# text = a\n" + token(1, "a", 0, "root") + "\n", "sem '# sent_id'"),
    ],
)
def test_structural_errors_are_reported(tmp_path: Path, block: str, message: str) -> None:
    errors = errors_for(tmp_path, block)
    assert any(message in error for error in errors), errors


def test_subtyped_deprel_is_valid(tmp_path: Path) -> None:
    block = sentence_block("s1", "a b", token(1, "a", 0, "root"), token(2, "b", 1, "nsubj:pass"))
    assert errors_for(tmp_path, block) == []


def test_duplicated_sent_id_is_reported(tmp_path: Path) -> None:
    path = write(tmp_path, "a.conllu", GOOD, GOOD)
    assert any("duplicado" in error for error in E.file_structural_errors(E.read_conllu(path)))


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("revalida_2012_1", "revalida_2012_q001"),
        ("revalida_2012_q001", "revalida_2012_q001"),
        ("revalida_2025_100", "revalida_2025_q100"),
        ("outro_formato", "outro_formato"),
    ],
)
def test_canonical_question_id(raw: str, expected: str) -> None:
    assert E.canonical_question_id(raw) == expected


def test_matching_ignores_sent_id_format_numbering_and_spaces(tmp_path: Path) -> None:
    gold = E.read_conllu(write(tmp_path, "g.conllu", sentence_block(
        "revalida_2012_q007-s03_split1", "Fim .", token(1, "Fim", 0, "root"), token(2, ".", 1, "punct", upos="PUNCT"),
    )))
    pred = E.read_conllu(write(tmp_path, "p.conllu", sentence_block(
        "revalida_2012_7-s05", "Fim.", token(1, "Fim", 0, "root", misc="SpaceAfter=No"), token(2, ".", 1, "punct", upos="PUNCT"),
    )))
    (result,) = E.compare_to_gold(gold, pred)
    assert (result.status, result.pred_sent_id, result.words) == ("comparada", "revalida_2012_7-s05", 2)


def test_same_text_in_another_question_does_not_match(tmp_path: Path) -> None:
    gold = E.read_conllu(write(tmp_path, "g.conllu", sentence_block("revalida_2012_q001-s01", "Colposcopia.", token(1, "Colposcopia.", 0, "root"))))
    pred = E.read_conllu(write(tmp_path, "p.conllu",
        sentence_block("revalida_2012_1-s01", "Outra.", token(1, "Outra.", 0, "root")),
        sentence_block("revalida_2012_2-s01", "Colposcopia.", token(1, "Colposcopia.", 0, "root")),
    ))
    (result,) = E.compare_to_gold(gold, pred)
    assert result.status == "sem_par"


def test_gold_questions_outside_prediction_are_ignored(tmp_path: Path) -> None:
    gold = E.read_conllu(write(tmp_path, "g.conllu", sentence_block("revalida_2013_q001-s01", "a", token(1, "a", 0, "root"))))
    pred = E.read_conllu(write(tmp_path, "p.conllu", GOOD))
    assert E.compare_to_gold(gold, pred) == []


def test_different_tokenization_is_not_scored(tmp_path: Path) -> None:
    gold = E.read_conllu(write(tmp_path, "g.conllu", sentence_block("q_1-s01", "9500", token(1, "9500", 0, "root", upos="NUM"))))
    pred = E.read_conllu(write(tmp_path, "p.conllu", sentence_block(
        "q_1-s01", "9 500", token(1, "9", 0, "root", upos="NUM"), token(2, "500", 1, "flat", upos="NUM"),
    )))
    (result,) = E.compare_to_gold(gold, pred, question_ids={"q_1"})
    assert result.status == "tokenizacao_diferente"
    assert E.summarize([result])["palavras"] == 0


def test_scores_use_universal_deprel_for_las(tmp_path: Path) -> None:
    gold = E.read_conllu(write(tmp_path, "g.conllu", sentence_block(
        "q_1-s01", "a b c d",
        token(1, "a", 2, "nsubj:pass"), token(2, "b", 0, "root", upos="VERB"),
        token(3, "c", 2, "obj"), token(4, "d", 3, "amod", upos="ADJ"),
    )))
    pred = E.read_conllu(write(tmp_path, "p.conllu", sentence_block(
        "q_1-s01", "a b c d",
        token(1, "a", 2, "nsubj"),               # so o subtipo difere: conta no LAS
        token(2, "b", 0, "root", upos="AUX"),    # UPOS errada
        token(3, "c", 2, "obl"),                 # HEAD certo, rotulo errado
        token(4, "d", 2, "amod", upos="ADJ"),    # HEAD errado
    )))
    summary = E.summarize(E.compare_to_gold(gold, pred, question_ids={"q_1"}))
    assert summary["UPOS"] == pytest.approx(75.0)
    assert summary["UAS"] == pytest.approx(75.0)
    assert summary["LAS"] == pytest.approx(50.0)


def test_report_has_one_row_per_gold_sentence(tmp_path: Path) -> None:
    gold = E.read_conllu(write(tmp_path, "g.conllu", GOOD))
    results = E.compare_to_gold(gold, gold)
    report = tmp_path / "r.csv"
    E.write_report(results, report)
    lines = report.read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("gold_sent_id,pred_sent_id,status")
    assert lines[1].endswith("100.0,100.0,100.0,100.0,100.0")
