"""
Detecta marcadores lexicais em questões do Revalida usando regex (módulo `re`).

- RANQUEADORES: buscados apenas no COMANDO (última frase do enunciado).
- EXTREMOS: buscados nas alternativas A–E, em dois grupos:
    * absoluto  (sempre, nunca, apenas, todos, qualquer...)
    * negacao   (não há, não deve, sem necessidade de, dispensa...)

Uso:
    python detectar_marcadores.py all_questions.csv ocorrencias.csv
"""
import re
import sys
import pandas as pd


RANQUEADORES = {
    # superlativos com "mais"
    "mais provável":     r"mais\s+prováve(?:l|is)",
    "mais adequado":     r"mais\s+adequad[oa]s?",
    "mais apropriado":   r"mais\s+apropriad[oa]s?",
    "mais indicado":     r"mais\s+indicad[oa]s?",
    "mais frequente":    r"mais\s+frequentes?",
    "mais importante":   r"mais\s+importantes?",
    "mais efetivo":      r"mais\s+efetiv[oa]s?",
    "mais eficaz":       r"mais\s+eficaz(?:es)?",
    "mais comum":        r"mais\s+comu(?:m|ns)",
    "mais seguro":       r"mais\s+segur[oa]s?",
    "mais correto":      r"mais\s+corret[oa]s?",
    "mais grave":        r"mais\s+graves?",
    "mais urgente":      r"mais\s+urgentes?",
    # "melhor X"
    "melhor":            r"melhor(?:es)?\s+(?:conduta|abordagem|explicação|hipótese|orientação|"
                         r"esquema|opção|alternativa|exame|tratamento|estratégia|método|forma)",
    # "principal X"
    "principal":         r"principa(?:l|is)\s+(?:hipótese|diagnóstico|causa|etiologia|agente|suspeita|"
                         r"fator|medida|conduta|objetivo|risco|complicação|mecanismo)",
    # "primeira X" no sentido de prioridade (exclui "primeira consulta", "primeira vez" etc.)
    "primeira escolha":  r"primeira\s+(?:escolha|linha|medida|conduta|opção)",
    "prioritário":       r"prioritári[oa]s?|prioridade",
    "maior impacto":     r"maior(?:es)?\s+(?:impacto|benefício|risco|chance|probabilidade|eficácia)",
}

EXTREMOS_ABSOLUTOS = {
    "sempre":            r"(?<!nem\s)sempre",        # exclui "nem sempre"
    "nunca":             r"nunca",
    "jamais":            r"jamais",
    "apenas":            r"apenas",
    "somente":           r"somente",
    "só":                r"só(?=\s)",
    "exclusivamente":    r"exclusivamente",
    "unicamente":        r"unicamente",
    "todo(s)/toda(s)":   r"tod[oa]s?",
    "qualquer":          r"quaisquer|qualquer",
    "nenhum(a)":         r"nenhum[a]?",
    "independentemente": r"independente(?:mente)?\s+d[eoa]s?",
    "necessariamente":   r"necessariamente",
    "obrigatoriamente":  r"obrigatori(?:amente|[oa]s?)",
    "absolutamente":     r"absolutamente",
    "completamente":     r"completamente|totalmente",
    "definitivamente":   r"definitivamente",
    "invariavelmente":   r"invariavelmente",
    "certamente":        r"certamente",
    "impossível":        r"impossíve(?:l|is)",
    "indispensável":     r"indispensáve(?:l|is)",
    "em nenhum/todos os casos": r"em\s+(?:nenhum|todos\s+os)\s+casos?",
}

EXTREMOS_NEGACAO = {
    "não há":            r"não\s+há",
    "não deve":          r"não\s+deve(?:m|rá|rão)?",
    "não necessita":     r"não\s+(?:necessita|requer|precisa)(?:m)?",
    "sem necessidade":   r"sem\s+necessidade",
    "dispensa":          r"dispens(?:a|am|ar|ando|ado|ada|ável)",
    "contraindicado":    r"contra-?indicad[oa]s?",
    "não está indicado": r"não\s+(?:está|estão|é|são)\s+indicad[oa]s?",
    "proscrito":         r"proscrit[oa]s?",
}


# ---------------------------------------------------------------------------
# BINÁRIOS: pedem um julgamento de certo/errado, sem ranquear opções.
# Buscados no comando E nas alternativas (coluna "campo" diz onde caiu).
# "(?<!mais\s)" impede contar de novo o que já é ranqueador ("mais adequada").
# ---------------------------------------------------------------------------

# Explícitos: falam diretamente em correto/incorreto, verdadeiro/falso
BINARIOS_EXPLICITOS = {
    "o correto seria":   r"(?:o\s+)?corret[oa]\s+seria|seria\s+(?:o\s+)?corret[oa]",
    "é correto afirmar": r"(?:é|está)\s+corret[oa]\s+afirmar",
    "alternativa/opção correta": r"(?:alternativa|opção|resposta|afirmativa)s?\s+corret[oa]s?",
    "correto":           r"(?<!mais\s)(?<!in)corret(?:[oa]s?|amente)",
    "incorreto":         r"incorret(?:[oa]s?|amente)",
    "verdadeiro":        r"verdadeir[oa]s?(?!\s+(?:positiv|negativ))",  # exclui "verdadeiro positivo"
    "falso":             r"fals[oa]s?(?!\s+(?:positiv|negativ))",       # exclui "falso positivo"
    "errado":            r"errad[oa]s?|equivocad[oa]s?",
    "exceto":            r"exceto",
    "acertado":          r"acertad[oa]s?",
}

# De adequação: "conduta adequada/apropriada/indicada" sem "mais".
# Separados porque são bem mais frequentes e podem não entrar na definição.
BINARIOS_ADEQUACAO = {
    "adequado":          r"(?<!mais\s)(?<!in)adequad[oa]s?",
    "inadequado":        r"inadequad[oa]s?",
    "apropriado":        r"(?<!mais\s)(?<!in)apropriad[oa]s?",
    "inapropriado":      r"inapropriad[oa]s?",
    "indicado":          r"(?<!mais\s)(?<!contra)(?<!contra-)indicad[oa]s?",
    "justificado":       r"(?<!in)justificad[oa]s?",
    "injustificado":     r"injustificad[oa]s?",
}


def compilar(dic):
    """Compila cada padrão com fronteira de palavra e sem distinguir maiúsculas."""
    return {
        rotulo: re.compile(r"(?<!\w)(?:" + padrao + r")(?!\w)", re.IGNORECASE)
        for rotulo, padrao in dic.items()
    }


RE_RANQ = compilar(RANQUEADORES)
RE_EXTREMOS = {"absoluto": compilar(EXTREMOS_ABSOLUTOS), "negacao": compilar(EXTREMOS_NEGACAO)}
RE_BINARIOS = compilar({**BINARIOS_EXPLICITOS, **BINARIOS_ADEQUACAO}) #junta os grupos binários
RE_FIM_FRASE = re.compile(r"(?<=[.?!:])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ])")


def extrair_comando(enunciado: str) -> str:
    """Retorna a última frase do enunciado (o comando da questão)."""
    if not isinstance(enunciado, str):
        return ""
    frases = [f for f in RE_FIM_FRASE.split(enunciado.strip()) if f.strip()]
    return frases[-1].strip() if frases else ""


def trecho(texto, ini, fim, janela=40):
    """Contexto em volta da ocorrência (KWIC)."""
    a, b = max(0, ini - janela), min(len(texto), fim + janela)
    return ("…" if a else "") + texto[a:b].replace("\n", " ") + ("…" if b < len(texto) else "")


def buscar(texto, padroes):
    """Todas as ocorrências. Quando dois padrões casam no mesmo trecho
    (ex.: "é correto afirmar" e "correto"), fica só o achado mais longo."""
    achados = [(rotulo, m.group(0), m.start(), m.end())
               for rotulo, rx in padroes.items() for m in rx.finditer(texto)]
    achados.sort(key=lambda a: a[3] - a[2], reverse=True)
    ocupado, saida = [], []
    for a in achados:
        if all(a[3] <= i or a[2] >= f for i, f in ocupado):
            ocupado.append((a[2], a[3]))
            saida.append(a)
    return sorted(saida, key=lambda a: a[2])


def processar(df: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for _, q in df.iterrows():
        base = {"question_id": q["question_id"], "ano": q["revalida_id"],
                "question_number": q["question_number"]}

        comando = extrair_comando(q["enunciado"])
        for rotulo, achado, i, f in buscar(comando, RE_RANQ):
            linhas.append({**base, "campo": "comando", "alternativa": "",
                           "alternativa_correta": "", "tipo": "ranqueador",
                           "termo": rotulo, "achado": achado,
                           "contexto": trecho(comando, i, f)})

        for rotulo, achado, i, f in buscar(comando, RE_BINARIOS):
            linhas.append({**base, "campo": "comando", "alternativa": "",
                           "alternativa_correta": "", "tipo": "binario",
                           "termo": rotulo, "achado": achado,
                           "contexto": trecho(comando, i, f)})

        for letra in "ABCDE":
            texto = q[letra]
            if not isinstance(texto, str):
                continue
            for tipo, padroes in RE_EXTREMOS.items():
                for rotulo, achado, i, f in buscar(texto, padroes):
                    linhas.append({**base, "campo": "alternativa", "alternativa": letra,
                                   "alternativa_correta": letra == q["correct_option"],
                                   "tipo": f"extremo_{tipo}", "termo": rotulo,
                                   "achado": achado, "contexto": trecho(texto, i, f)})
    return pd.DataFrame(linhas)


def main():
    entrada = sys.argv[1] if len(sys.argv) > 1 else "all_questions.csv"
    saida = sys.argv[2] if len(sys.argv) > 2 else "ocorrencias_marcadores.csv"

    df = pd.read_csv(entrada)
    oc = processar(df)
    oc.to_csv(saida, index=False, encoding="utf-8-sig")

    # Resumo no terminal
    n_q = df["question_id"].nunique()
    ranq = oc[oc.tipo == "ranqueador"]
    ext = oc[oc.tipo.str.startswith("extremo")]
    print(f"Questões: {n_q}")
    print(f"Comandos com ranqueador: {ranq.question_id.nunique()} "
          f"({ranq.question_id.nunique() / n_q:.1%})")
    print(f"Questões com extremo em alguma alternativa: {ext.question_id.nunique()}")
    print("\nRanqueadores mais frequentes:\n", ranq.termo.value_counts().head(10).to_string())
    print("\nExtremos mais frequentes:\n", ext.termo.value_counts().head(15).to_string())

    binc = oc[oc.tipo == "binario"]
    q_r, q_b = set(ranq.question_id), set(binc.question_id)
    print(f"\nComandos com binário: {len(q_b)} ({len(q_b) / n_q:.1%})")
    print(f"Só ranqueador: {len(q_r - q_b)} | só binário: {len(q_b - q_r)} | "
          f"ambos: {len(q_r & q_b)} | nenhum: {n_q - len(q_r | q_b)}")
    print("\nBinários no comando:\n", binc.termo.value_counts().to_string())

    # Extremo aparece mais em alternativa correta ou incorreta?
    if not ext.empty:
        alt_total = df[list("ABCDE")].notna().sum().sum()
        alt_com_ext = ext.drop_duplicates(["question_id", "alternativa"])
        corretas = alt_com_ext.alternativa_correta.sum()
        # acaso = 1 / nº de alternativas da questão (5 até 2013, 4 a partir de 2014)
        n_alt = df.set_index("question_id")[list("ABCDE")].notna().sum(axis=1)
        acaso = (1 / alt_com_ext.question_id.map(n_alt)).mean()
        print(f"\nAlternativas com extremo: {len(alt_com_ext)} de {alt_total}; "
              f"{corretas} são a correta ({corretas / len(alt_com_ext):.1%}; "
              f"esperado ao acaso ≈ {acaso:.1%})")
    print(f"\nArquivo salvo: {saida}")


if __name__ == "__main__":
    main()
