import glob
import json
import os
import re


pasta_entrada = "../data/json-questions/"
pasta_saida = "../data/txt-questions/"
nome_arquivo_unificado = "all_questions.txt"

# Garante que a pasta de saída exista
os.makedirs(pasta_saida, exist_ok=True)

# Busca e ordena todos os arquivos .json na pasta de entrada
arquivos_json = sorted(glob.glob(os.path.join(pasta_entrada, "*.json")))
caminho_unificado = os.path.join(pasta_saida, nome_arquivo_unificado)

with open(caminho_unificado, "w", encoding="utf-8") as out_unificado:
    for caminho_json in arquivos_json:
        with open(caminho_json, "r", encoding="utf-8") as f:
            dados = json.load(f)

        # Define nomes e caminhos de saída
        nome_base = os.path.splitext(os.path.basename(caminho_json))[0]
        caminho_txt = os.path.join(pasta_saida, f"{nome_base}.txt")

        linhas_arquivo = []
        for q in dados.get("questions", []):
            enunciado = q["enunciado"]
            bloco = [f"QUESTÃO {q['question_number']}\n{enunciado}"]

            for letra in ["A", "B", "C", "D", "E"]:
                if letra in q:
                    bloco.append(f"{letra}) {q[letra]}")

            linhas_arquivo.append("\n".join(bloco))

        conteudo_txt = "\n\n".join(linhas_arquivo) + "\n"

        # 1. Salva o arquivo .txt individual
        with open(caminho_txt, "w", encoding="utf-8") as out_txt:
            out_txt.write(conteudo_txt)

        # 2. Formata o cabeçalho e adiciona ao arquivo unificado
        conteudo_identificado = re.sub(
            r"(QUESTÃO\s+\d+)",
            rf"PROVA {nome_base} - \1",
            conteudo_txt,
        )
        out_unificado.write(conteudo_identificado.strip() + "\n\n")

        print(f"{caminho_json} -> {caminho_txt}")
