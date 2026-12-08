
import re
from pathlib import Path

import pandas as pd
import pytest

import UD_pipeline as ud
from conllu_eval import canonical_question_id, read_conllu

GOLD_PATH = Path(__file__).resolve().parents[1] / "data" / "gold" / "arborator_validated_v6.conllu"

# Sentencas do padrao ouro cujo texto o pipeline (de proposito ou nao) nao reproduz.
# Cada grupo depende de decisao metodologica ou e edicao manual no Arborator.
# Se o pipeline mudar e uma delas passar a casar, ou uma nova divergencia surgir,
# o teste falha e a lista deve ser revista.
KNOWN_GOLD_DIVERGENCES = {
    # Ouro repete o "com" do fim do enunciado no inicio das alternativas B-E.
    "revalida_2012_q038-s02": "com repetido nas alternativas",
    "revalida_2012_q038-s03": "com repetido nas alternativas (e 'comhipertensão' no ouro)",
    "revalida_2012_q038-s04": "com repetido nas alternativas",
    "revalida_2012_q038-s05": "com repetido nas alternativas",
    # Ouro mantem o ':' ao concatenar enunciado + A; o pipeline remove.
    "revalida_2013_q010-s07": "':' mantido na concatenacao",
    "revalida_2013_q023-s05": "':' mantido na concatenacao",
    "revalida_2013_q028-s08": "':' mantido na concatenacao",
    "revalida_2013_q033-s03": "':' mantido na concatenacao",
    "revalida_2013_q038-s07": "':' mantido na concatenacao",
    "revalida_2013_q080-s06": "':' mantido na concatenacao",
    "revalida_2013_q086-s05": "':' mantido na concatenacao",
    # Texto editado no Arborator.
    "revalida_2012_q081-s09": "'solucioná-lo' virou 'solucionar lo' no ouro",
    "revalida_2014_q034-s09_split2": "'à' virou 'a a' no ouro",
    "revalida_2025_q065-s04": "'Ginecologia' virou 'ginecologia' no ouro",
}



CASOS_NORMALIZACAO = [
    pytest.param("**AMOSTRA 1**", "AMOSTRA 1", id="negrito"),
    pytest.param(
        "**_ANTICORPOS ANTI HIV1/HIV2 (2 DOSAGENS)_**",
        "ANTICORPOS ANTI HIV1/HIV2 (2 DOSAGENS)",
        id="negrito+italico aninhado",
    ),
    pytest.param(
        "*Icterícia Fisiológica do Recém-Nascido*",
        "Icterícia Fisiológica do Recém-Nascido",
        id="italico com asterisco",
    ),
    pytest.param("_H. Pylori_", "H. Pylori", id="italico com underscore"),
    pytest.param(
        "Presença de *Ascaris lumbricoides*, *Trichuris trichiura* e *Entamoeba coli*.",
        "Presença de Ascaris lumbricoides, Trichuris trichiura e Entamoeba coli.",
        id="varios italicos na mesma frase",
    ),
    pytest.param(
        "TESTE 1..........................\n.................................\nTESTE 2..........................",
        "TESTE 1 TESTE 2",
        id="linhas de preenchimento com pontos",
    ),
    pytest.param(
        "o paciente relatou... e depois evoluiu",
        "o paciente relatou... e depois evoluiu",
        id="reticencias de 3 pontos preservadas",
    ),
    pytest.param("VR = 80 – 100 fL", "VR = 80 – 100 fL", id="meia-risca preservada"),
    pytest.param("A — B", "A — B", id="travessao preservado"),
    pytest.param(
        "evidenciou “colecistopatia crônica”",
        'evidenciou "colecistopatia crônica"',
        id="aspas duplas curvas viram retas",
    ),
    pytest.param(
        "cor de ‘coca-cola’",
        "cor de 'coca-cola'",
        id="aspas simples curvas viram retas",
    ),
    pytest.param('disse "oi"', 'disse "oi"', id="aspas retas intactas"),
    pytest.param(
        "- Leucócitos = 16.500/mm³ (VR: 5.500 - 6.500/mm³);\n- Neutrófilos = 11.000/mm³;\n- Bastões = 1.700/mm³.",
        "Leucócitos = 16.500/mm³ (VR: 5.500 - 6.500/mm³); Neutrófilos = 11.000/mm³; Bastões = 1.700/mm³.",
        id="hifen de lista removido, hifen de intervalo preservado",
    ),
    pytest.param("  - Bastões = 1.700/mm³", "Bastões = 1.700/mm³", id="hifen de lista com indentacao"),
    pytest.param("PA variou\n-5 mmHg", "PA variou -5 mmHg", id="hifen colado a numero nao e lista"),
    pytest.param("Recém-Nascido com pré-eclâmpsia", "Recém-Nascido com pré-eclâmpsia", id="hifen em palavra composta"),
    pytest.param("[image_box] Diante disso", "Diante disso", id="image_box no inicio"),
    pytest.param("Veja a figura [image_box]", "Veja a figura", id="image_box no fim"),
    pytest.param("[IMAGE_BOX] texto", "texto", id="image_box em maiusculas"),
    pytest.param("a  b\n\n c\t d", "a b c d", id="espacos e quebras colapsados"),
    pytest.param("", "", id="vazio"),
    pytest.param("[image_box]", "", id="so image_box"),
]


@pytest.mark.parametrize("entrada, esperado", CASOS_NORMALIZACAO)
def test_normalize_statement(entrada, esperado):
    assert ud.normalize_statement(entrada) == esperado


@pytest.mark.parametrize("entrada, _", CASOS_NORMALIZACAO)
def test_normalize_statement_e_idempotente(entrada, _):
    uma_vez = ud.normalize_statement(entrada)
    assert ud.normalize_statement(uma_vez) == uma_vez


# Regressao: com 2 ou mais [image_box] na mesma celula, a regra do italico (_texto_)
# pareava os underscores e deixava '[imagebox]' no texto (ex.: 2013 q30). Corrigido.
def test_dois_image_box_na_mesma_celula():
    assert ud.normalize_statement("[image_box] foo [image_box]") == "foo"


def test_quatro_image_box_seguidos():
    texto = "[image_box] [image_box] [image_box] [image_box] Menina com 7 anos"
    assert ud.normalize_statement(texto) == "Menina com 7 anos"


@pytest.mark.parametrize(
    "enunciado, esperado",
    [
        ("Qual a conduta mais adequada?", False),
        ("Assinale a alternativa correta.", False),
        ("Indique a conduta!", False),
        ("A conduta mais adequada para esse paciente é:", True),
        ("Os exames indicam, respectivamente,", True),
        ("o paciente com", True),
        ("Considera-se a conduta mais apropriada o(a)", True),
        ("está(ão)", True),
        ("A conduta correta é...", True),
        ("A conduta correta é\u2026", True),
        ("Assinale a alternativa que indica a conduta:", False),
        ("Qual das opções abaixo:", False),
        ("Qual a conduta? (adaptado)", False),
        ('Qual a conduta?"', False),
    ],
)
def test_enunciado_pede_completar(enunciado, esperado):
    assert ud.enunciado_pede_completar(enunciado) is esperado

COLUNAS = ["revalida_id", "question_number", "question_id", "enunciado", "A", "B", "C", "D", "E"]


def linha(numero, enunciado, A="", B="", C="", D="", E="", ano=2099):
    return [ano, numero, f"revalida_{ano}_{numero}", enunciado, A, B, C, D, E]


def escrever_csv(tmp_path, linhas, colunas=COLUNAS):
    caminho = tmp_path / "all_questions.csv"
    pd.DataFrame(linhas, columns=colunas).to_csv(caminho, index=False)
    return caminho


def rotulos(questao):
    return [rotulo for rotulo, _bruto, _limpo in questao.segments]


def limpo(questao, indice):
    """Texto normalizado do segmento (o pipeline guarda (rotulo, bruto, limpo))."""
    return questao.segments[indice][2]


def carregar(tmp_path, linhas, anos=(2099,)):
    caminho = escrever_csv(tmp_path, linhas)
    return ud.load_question_records(caminho, list(anos))


def test_get_test_years_ordenado_e_sem_repeticao(tmp_path):
    caminho = escrever_csv(
        tmp_path,
        [linha(1, "a?", ano=2012), linha(2, "b?", ano=2011), linha(3, "c?", ano=2012)],
    )
    assert ud.get_test_years(caminho) == [2011, 2012]


def test_pergunta_completa_deixa_tudo_independente(tmp_path):
    q = carregar(tmp_path, [linha(1, "Qual a conduta?", "Alfa.", "Beta.", "Gama.", "Delta.", "Epsilon.")])[2099][0]
    assert rotulos(q) == ["enunciado", "A", "B", "C", "D", "E"]


def test_ordem_completa_com_ponto_deixa_tudo_independente(tmp_path):
    q = carregar(tmp_path, [linha(1, "Assinale a alternativa correta.", "Alfa.", "Beta.", "Gama.", "Delta.", "Epsilon.")])[2099][0]
    assert rotulos(q) == ["enunciado", "A", "B", "C", "D", "E"]


@pytest.mark.xfail(
    strict=True,
    reason=(
        "PENDENTE DE DECISAO: concatenar_enunciado_com_a() remove o ':' final do enunciado, "
        "mas o padrao ouro (2013, 7 sentencas) e a versao anterior do pipeline mantem "
        "('O diagnostico correto e: pre-eclampsia leve.'). Nao afeta 2012 nem 2025."
    ),
)
def test_completar_com_dois_pontos_junta_enunciado_e_A(tmp_path):
    q = carregar(
        tmp_path,
        [linha(1, "A conduta mais adequada é:", "solicitar urinocultura.", "internar.", "observar.", "operar.", "alta.")],
    )[2099][0]
    assert rotulos(q) == ["enunciado+A", "B", "C", "D", "E"]
    assert limpo(q, 0) == "A conduta mais adequada é: solicitar urinocultura."
    assert limpo(q, 1) == "internar."


def test_completar_sem_pontuacao_final_junta(tmp_path):
    q = carregar(
        tmp_path,
        [linha(1, "uma paciente gestante com", "hipertensão acima de 140 x 90 mmHg.", "outra coisa.")],
    )[2099][0]
    assert rotulos(q) == ["enunciado+A", "B"]
    assert limpo(q, 0) == "uma paciente gestante com hipertensão acima de 140 x 90 mmHg."


def test_completar_com_virgula_junta(tmp_path):
    q = carregar(tmp_path, [linha(1, "são, respectivamente,", "alfa e beta.", "gama.")])[2099][0]
    assert rotulos(q) == ["enunciado+A", "B"]


def test_image_box_apos_interrogacao_nao_conta_como_pontuacao(tmp_path):
    # caso real: 2014 q96, enunciado termina em "?\n\n[image_box]"
    q = carregar(tmp_path, [linha(1, "Qual o diagnóstico?\n\n[image_box]", "Alfa.", "Beta.")])[2099][0]
    assert rotulos(q) == ["enunciado", "A", "B"]


def test_image_box_apos_virgula_continua_pedindo_completar(tmp_path):
    # caso real: 2016 q29, enunciado termina em "respectivamente, [image_box]"
    q = carregar(tmp_path, [linha(1, "manobras para identificar, respectivamente, [image_box]", "posição fetal.", "outra.")])[2099][0]
    assert rotulos(q) == ["enunciado+A", "B"]
    assert limpo(q, 0) == "manobras para identificar, respectivamente, posição fetal."


def test_A_vazia_nao_junta_enunciado_com_B(tmp_path):
    q = carregar(tmp_path, [linha(1, "A conduta é:", "", "beta.", "gama.")])[2099][0]
    assert rotulos(q) == ["enunciado", "B", "C"]
    assert limpo(q, 0) == "A conduta é:"


def test_enunciado_vazio_apos_normalizacao_nao_gera_segmento(tmp_path):
    q = carregar(tmp_path, [linha(1, "[image_box]", "alfa.", "beta.")])[2099][0]
    assert rotulos(q) == ["A", "B"]


def test_alternativas_vazias_sao_puladas(tmp_path):
    q = carregar(tmp_path, [linha(1, "Qual a conduta?", "A.", "B.", "C.", "D.", "")])[2099][0]
    assert rotulos(q) == ["enunciado", "A", "B", "C", "D"]


def test_questao_totalmente_vazia_levanta_erro(tmp_path):
    with pytest.raises(ud.PipelineError, match="vazia"):
        carregar(tmp_path, [linha(1, "", "", "", "", "", "")])


def test_questao_so_com_image_box_levanta_erro(tmp_path):
    with pytest.raises(ud.PipelineError, match="vazia"):
        carregar(tmp_path, [linha(1, "[image_box]", "[image_box]", "", "", "", "")])


def test_markdown_removido_em_cada_segmento(tmp_path):
    q = carregar(tmp_path, [linha(1, "Qual a conduta?", "**negrito** e *italico*.", "_outro_ texto.")])[2099][0]
    assert limpo(q, 1) == "negrito e italico."
    assert limpo(q, 2) == "outro texto."


def test_filtra_anos_e_ordena_por_numero_da_questao(tmp_path):
    linhas = [
        linha(3, "c?", "x.", ano=2099),
        linha(1, "a?", "x.", ano=2099),
        linha(2, "b?", "x.", ano=2098),
        linha(2, "d?", "x.", ano=2099),
    ]
    resultado = carregar(tmp_path, linhas, anos=(2099,))
    assert list(resultado) == [2099]
    assert [q.question_number for q in resultado[2099]] == [1, 2, 3]


def test_ano_sem_questoes_retorna_lista_vazia(tmp_path):
    resultado = carregar(tmp_path, [linha(1, "a?", "x.")], anos=(2050,))
    assert resultado == {2050: []}


def test_csv_sem_coluna_obrigatoria_levanta_erro(tmp_path):
    colunas = [c for c in COLUNAS if c != "E"]
    caminho = escrever_csv(tmp_path, [[2099, 1, "q1", "a?", "x", "y", "z", "w"]], colunas=colunas)
    with pytest.raises(ud.PipelineError, match="colunas"):
        ud.load_question_records(caminho, [2099])


def test_csv_inexistente_levanta_erro(tmp_path):
    with pytest.raises(ud.PipelineError, match="not found"):
        ud.load_question_records(tmp_path / "nao_existe.csv", [2099])


def test_identificador_vazio_levanta_erro(tmp_path):
    caminho = escrever_csv(tmp_path, [[2099, 1, None, "a?", "x", "", "", "", ""]])
    with pytest.raises(ud.PipelineError, match="identificadores"):
        ud.load_question_records(caminho, [2099])


# --- texto do pipeline x padrao ouro -----------------------------------------

def _without_spaces(text: str) -> str:
    return re.sub(r"\s+", "", text)


def test_pipeline_text_contains_gold_sentences() -> None:
    """Toda sentenca do ouro deve aparecer no texto limpo da sua questao.

    A comparacao ignora espacos, porque a segmentacao e a tokenizacao sao do
    parser ("VDRL ." x "VDRL."; "2 050" x "2050" sao tratados no CoNLL-U)."""
    if not GOLD_PATH.exists():
        pytest.skip(f"padrao ouro ausente: {GOLD_PATH}")
    gold = read_conllu(GOLD_PATH)
    years = sorted({int(s.sent_id.split("_")[1]) for s in gold})
    records = ud.load_question_records(ud.ALL_QUESTIONS_CSV_DIR, years)
    clean_by_question = {
        canonical_question_id(record.question_id): _without_spaces(" ".join(s[2] for s in record.segments))
        for year_records in records.values()
        for record in year_records
    }

    not_found = {
        s.sent_id for s in gold
        if _without_spaces(s.text) not in clean_by_question.get(s.question_id, "")
    }

    unexpected = sorted(not_found - KNOWN_GOLD_DIVERGENCES.keys())
    resolved = sorted(KNOWN_GOLD_DIVERGENCES.keys() - not_found)
    assert not unexpected, f"Sentencas do ouro que o pipeline deixou de reproduzir: {unexpected}"
    assert not resolved, f"Divergencias conhecidas que deixaram de existir (atualize a lista): {resolved}"
