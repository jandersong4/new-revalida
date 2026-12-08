
import csv

import pytest

import UD_pipeline as ud

def conllu_falso(texto):
    """Gera um bloco CoNLL-U mínimo e válido (1 raiz) para o texto dado."""
    tokens = texto.split()
    linhas = ["# sent_id = 1", f"# text = {texto}"]
    for i, token in enumerate(tokens, 1):
        head, rel = (0, "root") if i == 1 else (1, "dep")
        linhas.append("\t".join([str(i), token, token.lower(), "X", "_", "_", str(head), rel, "_", "_"]))
    return "\n".join(linhas) + "\n"


def bloco(sent_id, texto="uma frase", raizes=1, colunas=10):
    linhas = [f"# sent_id = {sent_id}", f"# text = {texto}"]
    tokens = texto.split()
    for i, token in enumerate(tokens, 1):
        eh_raiz = i <= raizes
        cols = [str(i), token, token, "X", "_", "_", "0" if eh_raiz else "1", "root" if eh_raiz else "dep", "_", "_"]
        linhas.append("\t".join(cols[:colunas]))
    return "\n".join(linhas) + "\n"


def escrever_conllu(caminho, *blocos):
    caminho.write_text("\n".join(blocos) + "\n", encoding="utf-8")
    return caminho


def questao(segmentos, question_id="q1"):
    """segmentos: (rotulo, texto). O pipeline guarda (rotulo, bruto, limpo); aqui bruto == limpo."""
    return ud.QuestionRecord(
        year=2099, question_number=1, question_id=question_id, statement_raw="",
        segments=[(rotulo, texto, texto) for rotulo, texto in segmentos],
    )


@pytest.fixture
def espia(monkeypatch):
    registro = {"textos": [], "pausas": []}

    def chamada_falsa(text, model, server, parse, retries):
        registro["textos"].append(text)
        return conllu_falso(text)

    monkeypatch.setattr(ud, "call_udpipe_online", chamada_falsa)
    monkeypatch.setattr(ud.time, "sleep", lambda s: registro["pausas"].append(s))
    return registro


def processar(q, atraso=0.5):
    return ud.process_question_with_udpipe(q, "modelo", "servidor", 1, True, atraso)



def test_uma_chamada_por_segmento_na_ordem(espia):
    q = questao([("enunciado+A", "um dois"), ("B", "tres"), ("C", "quatro cinco")])
    processar(q)
    assert espia["textos"] == ["um dois", "tres", "quatro cinco"]


def test_sent_id_global_e_sequencial(espia):
    q = questao([("enunciado+A", "um dois"), ("B", "tres"), ("C", "quatro")], question_id="revalida_2012_38")
    registros = processar(q)
    ids = [registro.sent_id for _, registro in registros]
    assert ids == ["revalida_2012_38-s01", "revalida_2012_38-s02", "revalida_2012_38-s03"]
    assert [registro.sentence_index for _, registro in registros] == [1, 2, 3]


def test_sent_id_continua_quando_um_segmento_gera_varias_sentencas(monkeypatch):
    respostas = {
        "seg1": conllu_falso("primeira") + "\n" + conllu_falso("segunda"),
        "seg2": conllu_falso("terceira"),
    }
    monkeypatch.setattr(ud, "call_udpipe_online", lambda text, **kw: respostas[text])
    monkeypatch.setattr(ud.time, "sleep", lambda s: None)
    registros = processar(questao([("enunciado", "seg1"), ("A", "seg2")], question_id="q9"))
    assert [r.sent_id for _, r in registros] == ["q9-s01", "q9-s02", "q9-s03"]
    # text_clean = texto da sentenca devolvido pelo UDPipe; text_raw = segmento bruto de origem
    assert [r.text_clean for _, r in registros] == ["primeira", "segunda", "terceira"]
    assert [r.text_raw for _, r in registros] == ["seg1", "seg1", "seg2"]
    assert [r.segment for _, r in registros] == ["enunciado", "enunciado", "A"]


def test_pausa_so_entre_segmentos(espia):
    processar(questao([("enunciado", "a"), ("A", "b"), ("B", "c")]), atraso=0.5)
    assert espia["pausas"] == [0.5, 0.5]


def test_sem_pausa_com_um_unico_segmento(espia):
    processar(questao([("enunciado", "a")]))
    assert espia["pausas"] == []


def test_falha_em_um_segmento_aborta_a_questao(monkeypatch):
    def chamada(text, **kw):
        if text == "ruim":
            raise ud.PipelineError("falhou")
        return conllu_falso(text)

    monkeypatch.setattr(ud, "call_udpipe_online", chamada)
    monkeypatch.setattr(ud.time, "sleep", lambda s: None)
    with pytest.raises(ud.PipelineError, match="falhou"):
        processar(questao([("enunciado", "bom"), ("A", "ruim"), ("B", "bom")]))


def test_resposta_sem_sentencas_levanta_erro(monkeypatch):
    monkeypatch.setattr(ud, "call_udpipe_online", lambda text, **kw: "")
    with pytest.raises(ud.PipelineError, match="no sentences"):
        processar(questao([("enunciado", "a")]))



def test_conllu_blocks_separa_por_linha_em_branco():
    texto = conllu_falso("um") + "\n" + conllu_falso("dois") + "\n"
    assert len(ud.conllu_blocks(texto)) == 2


def test_conllu_blocks_ignora_texto_vazio():
    assert ud.conllu_blocks("") == []
    assert ud.conllu_blocks("\n\n  \n\n") == []


def test_rewrite_troca_sent_id_remove_metadados_e_extrai_texto():
    original = (
        "# generator = UDPipe 2\n"
        "# udpipe_model = x\n"
        "# udpipe_model_licence = y\n"
        "# sent_id = 1\n"
        "# text = Olá mundo\n"
        "1\tOlá\tolá\tINTJ\t_\t_\t0\troot\t_\t_"
    )
    reescrito, texto = ud.rewrite_conllu_block(original, "q7-s03", "enunciado+A")
    assert texto == "Olá mundo"
    assert "# sent_id = q7-s03" in reescrito
    assert "# segment = enunciado+A" in reescrito
    assert "# sent_id = 1" not in reescrito
    assert "generator" not in reescrito and "udpipe_model" not in reescrito


def test_rewrite_insere_sent_id_quando_ausente():
    reescrito, _ = ud.rewrite_conllu_block("# text = Olá\n1\tOlá\tolá\tINTJ\t_\t_\t0\troot\t_\t_", "q1-s01", "B")
    assert reescrito.splitlines()[:2] == ["# sent_id = q1-s01", "# segment = B"]


def test_rewrite_sem_texto_levanta_erro():
    with pytest.raises(ud.PipelineError, match="without '# text'"):
        ud.rewrite_conllu_block("# sent_id = 1\n1\tOlá\tolá\tINTJ\t_\t_\t0\troot\t_\t_", "q1-s01", "A")


def test_conllu_valido_retorna_os_sent_ids(tmp_path):
    caminho = escrever_conllu(tmp_path / "a.conllu", bloco("a-s01"), bloco("a-s02"))
    assert ud.validate_conllu_file(caminho, 2) == {"a-s01", "a-s02"}


def test_conllu_com_numero_de_blocos_errado(tmp_path):
    caminho = escrever_conllu(tmp_path / "a.conllu", bloco("a-s01"))
    with pytest.raises(ud.PipelineError, match="expected 2"):
        ud.validate_conllu_file(caminho, 2)


def test_conllu_sem_raiz(tmp_path):
    caminho = escrever_conllu(tmp_path / "a.conllu", bloco("a-s01", raizes=0))
    with pytest.raises(ud.PipelineError, match="0 root"):
        ud.validate_conllu_file(caminho, 1)


def test_conllu_com_duas_raizes(tmp_path):
    caminho = escrever_conllu(tmp_path / "a.conllu", bloco("a-s01", texto="uma frase longa", raizes=2))
    with pytest.raises(ud.PipelineError, match="2 root"):
        ud.validate_conllu_file(caminho, 1)


def test_conllu_com_linha_de_token_incompleta(tmp_path):
    caminho = escrever_conllu(tmp_path / "a.conllu", bloco("a-s01", colunas=9))
    with pytest.raises(ud.PipelineError, match="non-10-column"):
        ud.validate_conllu_file(caminho, 1)


def test_conllu_sem_sent_id(tmp_path):
    sem_id = "# text = uma frase\n1\tuma\tuma\tX\t_\t_\t0\troot\t_\t_\n"
    caminho = escrever_conllu(tmp_path / "a.conllu", sem_id)
    with pytest.raises(ud.PipelineError, match="sent_id"):
        ud.validate_conllu_file(caminho, 1)


def test_conllu_com_sent_id_duplicado(tmp_path):
    caminho = escrever_conllu(tmp_path / "a.conllu", bloco("a-s01"), bloco("a-s01"))
    with pytest.raises(ud.PipelineError, match="duplicated sent_id"):
        ud.validate_conllu_file(caminho, 2)



def registro_frase(sent_id, texto="uma frase", indice=1, ano=2099):
    return ud.SentenceRecord(
        year=ano, question_number=1, question_id="q1", sentence_index=indice,
        sent_id=sent_id, segment="enunciado", text_raw=texto, text_clean=texto,
    )


def test_write_metadata_grava_cabecalho_e_linhas(tmp_path):
    dados = {2099: [registro_frase("q1-s01", "primeira", 1), registro_frase("q1-s02", "segunda, com vírgula", 2)]}
    ud.write_metadata(dados, tmp_path / "metadata")
    with (tmp_path / "metadata" / "sentence_index.csv").open(encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))
    assert [l["sent_id"] for l in linhas] == ["q1-s01", "q1-s02"]
    assert linhas[1]["text_clean"] == "segunda, com vírgula"
    assert set(linhas[0]) == {
        "year", "question_number", "question_id", "sentence_index", "sent_id", "segment", "text_raw", "text_clean"
    }



def preparar_saida(tmp_path, n_frases=2, ano=2099):
    txt_dir = tmp_path / "frases_txt"
    txt_dir.mkdir()
    (txt_dir / f"Frases_prova_{ano}.txt").write_text("\n".join(f"frase {i}" for i in range(n_frases)) + "\n", encoding="utf-8")
    registros = {ano: [registro_frase(f"q1-s{i + 1:02d}", indice=i + 1, ano=ano) for i in range(n_frases)]}
    return registros


def test_validate_outputs_retorna_lista_vazia_quando_tudo_ok(tmp_path):
    """Regressão: a função retornava None e quebrava o main() em 'for warning in warnings'."""
    registros = preparar_saida(tmp_path)
    avisos = ud.validate_outputs(registros, tmp_path, (2099,), validate_conllu=False)
    assert avisos == []


def test_validate_outputs_com_conllu_ok(tmp_path):
    registros = preparar_saida(tmp_path)
    conllu_dir = tmp_path / "conllu"
    conllu_dir.mkdir()
    escrever_conllu(conllu_dir / "Frases_prova_2099.conllu", bloco("q1-s01"), bloco("q1-s02"))
    assert ud.validate_outputs(registros, tmp_path, (2099,), validate_conllu=True) == []


def test_validate_outputs_conllu_com_sent_ids_diferentes(tmp_path):
    registros = preparar_saida(tmp_path)
    conllu_dir = tmp_path / "conllu"
    conllu_dir.mkdir()
    escrever_conllu(conllu_dir / "Frases_prova_2099.conllu", bloco("outro-s01"), bloco("outro-s02"))
    with pytest.raises(ud.PipelineError, match="mismatch"):
        ud.validate_outputs(registros, tmp_path, (2099,), validate_conllu=True)


def test_validate_outputs_txt_com_numero_de_linhas_errado(tmp_path):
    registros = preparar_saida(tmp_path, n_frases=2)
    registros[2099].append(registro_frase("q1-s03", indice=3))
    with pytest.raises(ud.PipelineError, match="expected 3"):
        ud.validate_outputs(registros, tmp_path, (2099,), validate_conllu=False)


def test_validate_outputs_sent_id_duplicado(tmp_path):
    registros = preparar_saida(tmp_path)
    registros[2099][1] = registro_frase("q1-s01", indice=2)
    with pytest.raises(ud.PipelineError, match="Duplicated sent_id"):
        ud.validate_outputs(registros, tmp_path, (2099,), validate_conllu=False)


def test_validate_outputs_ignora_arquivo_antigo_de_outro_ano(tmp_path):
    """Regressao: rodar --years 2012 2025 numa pasta com os 13 anos de uma rodada
    anterior reprovava a validacao, depois de todo o processamento ja feito."""
    registros = preparar_saida(tmp_path)
    (tmp_path / "frases_txt" / "Frases_prova_2011.txt").write_text("velha\n", encoding="utf-8")
    assert ud.validate_outputs(registros, tmp_path, (2099,), validate_conllu=False) == []


def test_validate_outputs_acusa_ano_pedido_sem_arquivo(tmp_path):
    registros = preparar_saida(tmp_path)
    registros[2098] = []
    with pytest.raises(ud.PipelineError, match="Missing txt output"):
        ud.validate_outputs(registros, tmp_path, (2099, 2098), validate_conllu=False)



def test_pipeline_grava_saidas_na_ordem_das_questoes(tmp_path, monkeypatch):
    import time as tempo_real

    def chamada(text, **kw):
        # a primeira questão demora mais, para provar que a ordem de saída não depende de quem termina antes
        tempo_real.sleep(0.15 if text.startswith("primeira") else 0.0)
        return conllu_falso(text)

    monkeypatch.setattr(ud, "call_udpipe_online", chamada)
    questoes = [
        ud.QuestionRecord(2099, n, f"q{n}", "", [
            ("enunciado", f"{nome} questao", f"{nome} questao"),
            ("A", f"{nome} alternativa", f"{nome} alternativa"),
        ])
        for n, nome in [(1, "primeira"), (2, "segunda"), (3, "terceira")]
    ]
    registros = ud.run_udpipe_pipeline(
        questions_by_year={2099: questoes},
        txt_dir=tmp_path / "txt", metadata_dir=tmp_path / "meta", conllu_dir=tmp_path / "conllu",
        udpipe_model="m", udpipe_server="s", request_workers=3, request_retries=1,
        write_conllu=True, segment_delay=0.0,
    )

    linhas = (tmp_path / "txt" / "Frases_prova_2099.txt").read_text(encoding="utf-8").splitlines()
    assert linhas == [
        "primeira questao", "primeira alternativa",
        "segunda questao", "segunda alternativa",
        "terceira questao", "terceira alternativa",
    ]
    assert [r.sent_id for r in registros[2099]] == [
        "q1-s01", "q1-s02", "q2-s01", "q2-s02", "q3-s01", "q3-s02",
    ]
    conllu = (tmp_path / "conllu" / "Frases_prova_2099.conllu").read_text(encoding="utf-8")
    assert conllu.startswith("# generator = UDPipe 2")
    assert "# sent_id = q2-s01" in conllu
    assert (tmp_path / "meta" / "sentence_index.csv").exists()
