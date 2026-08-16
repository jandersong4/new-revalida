import csv
from pathlib import Path


in_header = ["question_number", "enunciado", "A", "B", "C", "D", "image_count", "table", "images", "correct_option", "question_id", "revalida_id"]
out_header = in_header.copy()
out_header.insert(6, "E")


data_path = Path(__file__).parent.parent / "data"
in_path = data_path / "csv-questions"
out_path = data_path / "csv-letra-E-adicionada"


letras_E_path = data_path / "letras-E.csv"
letras_E = {"2011": [], "2012": [], "2013": []}
with letras_E_path.open() as file:
    csv_reader = csv.reader(file)
    assert next(csv_reader) == ["question_number", "2011", "2012", "2013"]

    for row in csv_reader:
        num, e2011, e2012, e2013 = row
        letras_E["2011"].append(e2011)
        letras_E["2012"].append(e2012)
        letras_E["2013"].append(e2013)


csv.field_size_limit(10_000_000)  # codificação das imagens pode ser gigantesca

csv_paths = filter(
    lambda path: path.suffix == ".csv" and str(path)[-8:-4] in letras_E.keys(),
    in_path.iterdir()
)

for path in csv_paths:
    print(f"Processando {path}:")
    with path.open() as file:
        csv_reader = csv.reader(file)
        assert next(csv_reader) == in_header, "Colunas do arquivo são diferentes das esperadas"

        year = str(path)[-8:-4]  # 2011, 2012, 2013
        name = year + ".csv"
        with open(out_path / name, mode='w') as output_file:
            csv_writer = csv.writer(output_file)
            csv_writer.writerow(out_header)

            for row, letra_E in zip(csv_reader, letras_E[year]):
                row.insert(6, letra_E)
                csv_writer.writerow(row)
