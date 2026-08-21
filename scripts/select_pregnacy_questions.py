import re
import csv
from pathlib import Path


def tokenize(text: str) -> list[str]:
    non_alpha = "[^a-z-áéíóúâêôãõàç]+"  #"\\W+"
    return re.split(non_alpha, text.lower())

def find_matches(csv_reader, keywords: list[str], word_counts: list[int]) -> tuple[list[list[str]], list[int]]:
    rows_matched = []
    match_counts = []
    for row in csv_reader:
        numero, enunciado, a, b, c, d, *_ = row
        questao = " ".join([enunciado, a, b, c, d])
        words = tokenize(questao)

        words_found = set()
        for i, keyword in enumerate(keywords):
            if keyword in words:
                words_found.add(keyword)
                word_counts[i] += 1

        if words_found:
            rows_matched.append(row)
            match_counts.append(len(words_found))

            print(f"\tQuestão {numero:>2} => Palavra(s): {", ".join(words_found)}.")

    return rows_matched, match_counts


header = ["question_number", "enunciado", "A", "B", "C", "D", "image_count", "table", "images", "correct_option", "question_id", "revalida_id"]
keywords = [
    "grávida", "gravidez",
    "gesta", "gestação", "gestações", "gestante", "gestantes", "gestacional", "gestacionais",
    "primigesta", "secundigesta",
    "puérpera", "puérperas", "puerpério",
    "cesárea", "cesáreas", "cesariana",
    "obstetra", "obstétrico", "obstétrica",
    "pré-natal", "pré-natais", "perinatal", "perinatais",
    "feto", "fetal", "fetais",
    "parto", "partos", "pós-parto",
]

data_path = Path(__file__).parent.parent / "data"
input_path = data_path / "csv-questions"
output_path = data_path / "questoes-selecionadas" / "output.csv"

csv_paths = filter(lambda path: path.suffix == ".csv", input_path.iterdir())


csv.field_size_limit(10_000_000)  # codificação das imagens pode ser gigantesca

all_rows_matched = []
all_match_counts = []
word_counts = [0] * len(keywords)
for path in csv_paths:
    print(f"Processando {path}:")
    with path.open() as file:
        csv_reader = csv.reader(file)
        assert next(csv_reader) == header, "Colunas do arquivo são diferentes das esperadas"

        rows_matched, match_counts = find_matches(csv_reader, keywords, word_counts)
        all_rows_matched += rows_matched
        all_match_counts += match_counts

        print(f"Questões selecionadas: {len(rows_matched)}\n")

for keyword, count in zip(keywords, word_counts):
    print(f"Questões com a palavra '{keyword}': {count}")
print(f"Total de questões com alguma palavra chave: {len(all_rows_matched)}\n")


print("Escrevendo arquivo de saída...")
all_rows_matched = [row for row, _ in sorted(zip(all_rows_matched, all_match_counts), key=lambda p: p[1], reverse=True)]  # sort rows by descending match count
with open(output_path, mode='w') as output_file:
    csv_writer = csv.writer(output_file)
    csv_writer.writerow(header)
    for row in all_rows_matched:
        csv_writer.writerow(row)
print("Pronto.")

