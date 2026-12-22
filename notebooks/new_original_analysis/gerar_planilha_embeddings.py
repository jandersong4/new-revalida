"""
Geracao de planilhas das questoes de new_original, guardando chaves e trechos de cada questao, gabarito "NA", similaridade dos embeddings por meio de cossenos, convergências no caso de erro com empates.
Ha uma segunda aba embeddings com o vetor de cada alternativa.

python gerar_planilha_embeddings.py
"""
import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

#config
CAMINHO_QUESTOES = r"C:\Users\isabe\OneDrive\Documents\Revalida-Novo\new-revalida\data\csv-questions\all_questions.csv"
CAMINHO_RESPOSTAS = r"C:\Users\isabe\OneDrive\Documents\Revalida-Novo\new-revalida\data\new_original_dataset\questoes-Isabela_sem_gerador.zip"
SAIDA = Path(__file__).resolve().parent / "new_original_embeddings.xlsx"
MODELO_EMBEDDING = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
# guardando questões originais e as respostas ao new_original
questoes = pd.read_csv(CAMINHO_QUESTOES).set_index("question_id")

padrao = re.compile(r"([^/]+)/sem_gerador/\1_new_original\.xlsx$")
tabelas = []
if str(CAMINHO_RESPOSTAS).endswith(".zip"):
    with zipfile.ZipFile(CAMINHO_RESPOSTAS) as z:
        for nome in z.namelist():
            m = padrao.search(nome)
            if m:
                tabelas.append(pd.read_excel(io.BytesIO(z.read(nome))).assign(modelo=m.group(1)))
else:
    for arq in Path(CAMINHO_RESPOSTAS).rglob("*.xlsx"):
        m = padrao.search(arq.as_posix())
        if m:
            tabelas.append(pd.read_excel(arq).assign(modelo=m.group(1)))
resp = pd.concat(tabelas, ignore_index=True).rename(columns={"question ID": "qid"})
resp["resposta"] = resp["answer"].astype(str).str.strip().str.upper()
resp["gabarito"] = resp["correct_answer"].astype(str).str.strip().str.upper()
print(f"Respostas: {resp.modelo.nunique()} modelos × {resp.qid.nunique()} questões")

# guardando comando e alternativas
RE_FIM_FRASE = re.compile(r"(?<=[.?!:])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ])")

def extrair_comando(enunciado):
    if not isinstance(enunciado, str):
        return ""
    frases = [f for f in RE_FIM_FRASE.split(enunciado.strip()) if f.strip()]
    return frases[-1].strip() if frases else ""

def alternativas_do_prompt(prompt):
    return dict(re.findall(r"\n([A-E])\) (.*)", prompt))

LETRAS = list("ABCD")

# uma questao = uma linha(texto, gabarito, convergência)
linhas, textos_alt = [], []   # textos_alt: (qid, letra, texto) para os embeddings
for qid, g in resp.groupby("qid"):
    q = questoes.loc[qid]
    alts = alternativas_do_prompt(g.prompt.iloc[0])
    gab = g.gabarito.iloc[0]
    certa = str(q[q.correct_option]).strip()

    escolhas = g.resposta.value_counts()
    erros = g[g.resposta != gab]
    erros_validos = erros[erros.resposta.isin(LETRAS)]
    vc = erros_validos.resposta.value_counts()

    if vc.empty:
        convergencia, tipo, frac = "", "sem erro", np.nan
        modelos_conv = ""
    else:
        topo = sorted(vc[vc == vc.max()].index)
        convergencia = ", ".join(topo)
        tipo = "única" if len(topo) == 1 else f"empate ({len(topo)} alternativas)"
        frac = vc.max() / len(erros_validos)
        modelos_conv = "; ".join(
            f"{l}: " + ", ".join(sorted(erros_validos[erros_validos.resposta == l].modelo)) for l in topo)

    linha = {
        "question_id": qid,
        "ano": q.revalida_id,
        "enunciado": q.enunciado,
        "comando": extrair_comando(q.enunciado),
        **{f"alt_{l}": alts.get(l, "") for l in LETRAS},
        "gabarito_new_original": gab,
        "certa_removida": certa,
        "n_modelos": len(g),
        "n_modelos_erraram": len(erros),
        "n_respostas_invalidas": int((~g.resposta.isin(LETRAS)).sum()),
        **{f"escolhas_{l}": int(escolhas.get(l, 0)) for l in LETRAS},
        "convergencia": convergencia,
        "tipo_convergencia": tipo,
        "fracao_erros_na_convergencia": frac,
        "modelos_na_convergencia": modelos_conv,
    }
    linhas.append(linha)
    textos_alt += [(qid, l, alts[l]) for l in LETRAS if l in alts]
    textos_alt.append((qid, "certa_removida", certa))

plan = pd.DataFrame(linhas)

# ao remover a resposta certa, fazemos o embedding e similaridade do cosseno
from sentence_transformers import SentenceTransformer

modelo = SentenceTransformer(MODELO_EMBEDDING)
textos = [t for _, _, t in textos_alt]
# normalize_embeddings=True: vetores de norma 1, então cosseno = produto escalar
vetores = modelo.encode(textos, batch_size=32, show_progress_bar=True, normalize_embeddings=True)
emb = {(qid, letra): v for (qid, letra, _), v in zip(textos_alt, vetores)}
print(f"Embeddings: {len(vetores)} textos × {vetores.shape[1]} dimensões")

for l in LETRAS:
    plan[f"sim_{l}"] = [
        float(emb[(qid, l)] @ emb[(qid, "certa_removida")])
        if (qid, l) in emb and l != gab else np.nan          # a alternativa "Nenhuma" fica vazia
        for qid, gab in zip(plan.question_id, plan.gabarito_new_original)
    ]

def sim_convergencia(r):
    """Similaridade da(s) alternativa(s) de convergência; em empate, uma por alternativa."""
    if not r.convergencia:
        return ""
    return "; ".join(f"{l}: {r[f'sim_{l}']:.3f}" for l in r.convergencia.split(", "))

plan["sim_convergencia"] = plan.apply(sim_convergencia, axis=1)
plan["distrator_mais_similar"] = plan[[f"sim_{l}" for l in LETRAS]].idxmax(axis=1).str[-1]
plan["convergencia_e_mais_similar"] = [
    (m in c.split(", ")) if c else np.nan for m, c in zip(plan.distrator_mais_similar, plan.convergencia)]

#ordem das colunas
ordem = (["question_id", "ano", "enunciado", "comando"] + [f"alt_{l}" for l in LETRAS]
         + ["gabarito_new_original", "certa_removida"] + [f"sim_{l}" for l in LETRAS]
         + ["n_modelos", "n_modelos_erraram", "n_respostas_invalidas"] + [f"escolhas_{l}" for l in LETRAS]
         + ["convergencia", "tipo_convergencia", "fracao_erros_na_convergencia", "modelos_na_convergencia",
            "sim_convergencia", "distrator_mais_similar", "convergencia_e_mais_similar"])
plan = plan[ordem]

#aba com os vetores completos: uma linha por alternativa (e pela certa removida)
vet = pd.DataFrame(vetores, columns=[f"d{i}" for i in range(vetores.shape[1])])
vet.insert(0, "texto", textos)
vet.insert(0, "alternativa", [l for _, l, _ in textos_alt])
vet.insert(0, "question_id", [q for q, _, _ in textos_alt])

#aba dicionario
dicionario = pd.DataFrame([
    ("question_id", "Identificador da questão (revalida_ano_número)"),
    ("ano", "Ano da prova"),
    ("enunciado", "Enunciado original"),
    ("comando", "Última frase do enunciado"),
    ("alt_A … alt_D", "Alternativas como apresentadas aos modelos no new_original"),
    ("gabarito_new_original", "Letra de 'Nenhuma das demais alternativas está correta'"),
    ("certa_removida", "Texto da alternativa certa da prova original, que foi removida"),
    ("sim_A … sim_D", f"Similaridade do cosseno entre o embedding da alternativa e o da certa removida "
                      f"(modelo {MODELO_EMBEDDING}); vazio na alternativa 'Nenhuma'"),
    ("n_modelos_erraram", "Quantos modelos não escolheram 'Nenhuma' (inclui respostas inválidas)"),
    ("n_respostas_invalidas", "Respostas fora de A–D (ex.: NONE)"),
    ("escolhas_A … escolhas_D", "Quantos modelos escolheram cada letra"),
    ("convergencia", "Alternativa(s) errada(s) mais escolhida(s); várias letras = empate"),
    ("tipo_convergencia", "'sem erro', 'única' ou 'empate (n alternativas)'"),
    ("fracao_erros_na_convergencia", "Fração dos erros válidos que caiu na alternativa de convergência"),
    ("modelos_na_convergencia", "Modelos que escolheram cada alternativa de convergência"),
    ("sim_convergencia", "Similaridade da(s) alternativa(s) de convergência com a certa removida"),
    ("distrator_mais_similar", "Distrator com maior similaridade com a certa removida"),
    ("convergencia_e_mais_similar", "Se o distrator mais similar está entre as alternativas de convergência"),
    ("aba embeddings", "Vetor completo (d0, d1, …) de cada alternativa e da certa removida; norma 1"),
], columns=["coluna", "descrição"])

with pd.ExcelWriter(SAIDA, engine="openpyxl") as w:
    plan.to_excel(w, sheet_name="questoes", index=False)
    vet.to_excel(w, sheet_name="embeddings", index=False)
    dicionario.to_excel(w, sheet_name="dicionario", index=False)

print(f"\nSalvo: {SAIDA}")
print(plan.tipo_convergencia.value_counts().to_string())
com_conv = plan[plan.tipo_convergencia == "única"]
print(f"\nNas convergências únicas, a alternativa escolhida é o distrator mais similar em "
      f"{com_conv.convergencia_e_mais_similar.mean():.0%} das questões (acaso ≈ 33%)")
