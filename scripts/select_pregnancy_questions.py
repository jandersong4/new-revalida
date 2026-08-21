import re
import csv
from pathlib import Path


def tokenize(text: str) -> list[str]:
    non_alpha = "[^a-z-áéíóúâêôãõàç]+"  #"\\W+"
    return re.split(non_alpha, text.lower())

def find_matches(csv_reader, has_E: bool, keywords: list[str], word_counts: list[int]) -> tuple[list[list[str]], list[int]]:
    ids_matched = []
    match_counts = []
    for row in csv_reader:
        number, enunciado, a, b, c, d, *tail = row
        if has_E:
            e, *tail = tail
        else:
            e = ""
        _, _, _, correct_option, question_id, _ = tail

        if correct_option not in ["A", "B", "C", "D", "E"]:
            continue  # pula questão anulada

        question = " ".join([enunciado, a, b, c, d, e])
        words = tokenize(question)

        words_found = set()
        for i, keyword in enumerate(keywords):
            if keyword in words:
                words_found.add(keyword)
                word_counts[i] += 1

        if words_found:
            ids_matched.append(question_id)
            match_counts.append(len(words_found))

            print(f"\tQuestão {number:>2} => Palavra(s): {", ".join(words_found)}.")

    return ids_matched, match_counts


expected_header = ["question_number", "enunciado", "A", "B", "C", "D", "image_count", "table", "images", "correct_option", "question_id", "revalida_id"]
expected_header_E = expected_header.copy()
expected_header_E.insert(6, "E")

keywords = [
    "grávida", "gravidez",
    "gesta", "gestação", "gestações", "gestante", "gestantes", "gestacional", "gestacionais",
    "primigesta", "secundigesta", "tercigesta",
    "puérpera", "puérperas", "puerpério",
    "cesárea", "cesáreas", "cesariana",
    "obstetra", "obstétrico", "obstétrica",
    "pré-natal", "pré-natais", "perinatal", "perinatais",
    "feto", "fetal", "fetais",
    "parto", "partos", "pós-parto",
]

data_path = Path(__file__).parent.parent / "data"
input_path = data_path / "csv-questions"
output_path = data_path / "todas_selecionadas.txt"

csv_paths = filter(lambda path: path.suffix == ".csv", input_path.iterdir())


csv.field_size_limit(10_000_000)  # codificação das imagens pode ser gigantesca

all_ids_matched = []
all_match_counts = []
word_counts = [0] * len(keywords)
for path in csv_paths:
    print(f"Processando {path.name}:")
    with path.open() as file:
        csv_reader = csv.reader(file)

        header = next(csv_reader)
        if header == expected_header_E:
            has_E = True
        else:
            assert header == expected_header, "Colunas do arquivo são diferentes das esperadas"
            has_E = False

        ids_matched, match_counts = find_matches(csv_reader, has_E, keywords, word_counts)
        all_ids_matched += ids_matched
        all_match_counts += match_counts

        print(f"Questões selecionadas: {len(ids_matched)}\n")

for keyword, count in zip(keywords, word_counts):
    print(f"Questões com a palavra '{keyword}': {count}")
print(f"Total de questões com alguma palavra chave: {len(all_ids_matched)}\n")

print("Escrevendo arquivo de saída...")
with open(output_path, mode='w') as output_file:
    for question_id in all_ids_matched:
        print(question_id, file=output_file)
print("Pronto.")
