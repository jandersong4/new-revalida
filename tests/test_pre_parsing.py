
import pandas as pd
import pytest

import UD_pipeline as ud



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


@pytest.mark.xfail(
    strict=True,
    reason=(
        "BUG conhecido: com 2 ou mais [image_box] na mesma celula, a regra do italico "
        "(_texto_) pareia os underscores e deixa '[imagebox]' no texto. Afeta 6 celulas "
        "(ex.: 2013 q30). Corrigir removendo image_box ANTES das regras de italico/negrito; "
        "depois disso, remova este xfail."
    ),
)
def test_dois_image_box_na_mesma_celula():
    assert ud.normalize_statement("[image_box] foo [image_box]") == "foo"


@pytest.mark.xfail(
    strict=True,
    reason="BUG conhecido (mesma causa): quatro [image_box] seguidos (2013 q30) deixam '[imagebox]' no texto.",
)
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
    return [rotulo for rotulo, _ in questao.segments]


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


def test_completar_com_dois_pontos_junta_enunciado_e_A(tmp_path):
    q = carregar(
        tmp_path,
        [linha(1, "A conduta mais adequada é:", "solicitar urinocultura.", "internar.", "observar.", "operar.", "alta.")],
    )[2099][0]
    assert rotulos(q) == ["enunciado+A", "B", "C", "D", "E"]
    assert q.segments[0][1] == "A conduta mais adequada é: solicitar urinocultura."
    assert q.segments[1][1] == "internar."


def test_completar_sem_pontuacao_final_junta(tmp_path):
    q = carregar(
        tmp_path,
        [linha(1, "uma paciente gestante com", "hipertensão acima de 140 x 90 mmHg.", "outra coisa.")],
    )[2099][0]
    assert rotulos(q) == ["enunciado+A", "B"]
    assert q.segments[0][1] == "uma paciente gestante com hipertensão acima de 140 x 90 mmHg."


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
    assert q.segments[0][1] == "manobras para identificar, respectivamente, posição fetal."


def test_A_vazia_nao_junta_enunciado_com_B(tmp_path):
    q = carregar(tmp_path, [linha(1, "A conduta é:", "", "beta.", "gama.")])[2099][0]
    assert rotulos(q) == ["enunciado", "B", "C"]
    assert q.segments[0][1] == "A conduta é:"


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
    assert q.segments[1][1] == "negrito e italico."
    assert q.segments[2][1] == "outro texto."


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
