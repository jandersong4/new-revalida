# Descrição geral

A partir de agora você vai me ajudar a desenvolver meus experimentos de pesquisa. O objetivo é rodar alguns prompts em llms para que esses llms respondam questões do revalida. Após isso irei avaliar o desempenho. Vou fazer alguns testes mais complexos como omitir ou não algumas entidades da questão e realizar uma análise fatorial.

Sua tarefa nesse momento é me ajudar a extrair as entidades das questões. Para isso vamos usar o gpt 4.1 para extrair as entidades de uma questão.

Essa seria uma questão original:

Uma gestante de 28 anos de idade, primigesta, comparece à Unidade Básica de Saúde no dia 25 de junho de 2015, relatando que “seu bebê passou da data de nascer”. Ao verificar o cartão da gestante, o médico encontrou anotação de data da última menstruação de 06/09/2014 e realização de ultrassonografia em 01/11/2014, mostrando idade gestacional de 08 semanas pela biometria fetal. Ao exame obstétrico: altura uterina = 34 cm, feto único, cefálico, insinuado, frequência cardíaca fetal = 140 bpm sem desacelerações, colo apagado 50%, fechado e pressão arterial = 100 x 60 mmHg. Após essa avaliação, qual seria a conduta apropriada?

E essa seria uma questão com as entidades extraídas:

Uma [Concepts/Ideas#1], [Concepts/Ideas#2], comparece à Unidade Básica de Saúde no [Concepts/Ideas#3], relatando que “[Concepts/Ideas#4]”. Ao verificar o cartão da [Concepts/Ideas#5], o médico encontrou anotação de [Concepts/Ideas#6] e realização de [Procedures#1], mostrando [Concepts/Ideas#7] pela [Procedures#2]. Ao [Procedures#3]: [Anatomy#1] = [Concepts/Ideas#8], [Concepts/Ideas#9], [Concepts/Ideas#10], [Concepts/Ideas#11], [Concepts/Ideas#12] = [Concepts/Ideas#13] sem [Disorders#1], [Anatomy#2] [Disorders#2], [Disorders#3] e [Concepts/Ideas#14]. Após essa avaliação, qual seria a conduta apropriada?

# Passo a passo da tarefa

1 - Obtendo csv total
Vamos construir esse código passo a passo. Primeiro você deve construir uma célula obtendo todas as questões disponíveis para o trabalho. Para isso acesse a pasta data>>csv-questions e concatene todos os csvs presentes ali. Atenção, existem arquivos xlsx que devem ser ignorados. Ao final print a quantidade de linhas do csv.

2-obtendo as questões por ids:
Gere um pandas df chamado filtered_questions apenas com as linhas que possuam question_id igual a algum id presente no array de target_question_ids:
target_question_ids = ["revalida_2011_10", "revalida_2015_17","revalida_2013_80", "revalida_2024_39"]

3-Batch calls
A ideia é passar cada um dos enunciados das questões em um LLM (Usaremos o GPT-4.1) para obter a questão categorizada. Para isso você usará as funções presentes no llm_calls.py para criar uma chamada em batch em que passarei todas as questões juntas e após isso. guardarei o resultado da resposta em um dataset.
3.1 - Obtendo prompts:
Você deve criar uma função chamada build_prompt(question_text) que receberá o ununciado da questão e a partir disso essa função deve acessar o arquivo "prompt.md", obter o template do prompt salvo e substituir a tag [QUESTION] pelo conteúdo do question_text. O conteúdo do question texto a tag [QUESTION_ID] deve ser substituída pelo question_id da questão. Para obter o enunciado basta obter o valor da coluna "enunciado" e para o question_id o valor da coluna question_id. Você pode decidir em guardar esses prompts em um array o gera-lo dinamicamente ao construir o jsonl para enviar para o batch.

3.2 - construindo o jsonl
Você deve usar as funções do darquivo llm_calls.py, as funções focadas nos modelos da open ai com o objetivo de usar o gpt-4.1 para essa tarefa.
Crie uma celula onde você criará o arquivo jsonl. Esse arquivo criado deve ser salvo na pasta data>>jsonl o nome do arquivo deve ser "entity_extractor.jsonl". O modelo a ser usado é o gpt-4.1 com temperatura 0 e usando o structured output com o seguinte json:

{
"questionId": string,
"original_question": string,
"categorized_question": string,
"indexed_categorized_question": string,
"entities": [
{
"entity_id": string,
"category": "Anatomy" | "Chemicals/Drugs" | "Concepts/Ideas" | "Disorders" | "Procedures",
"category_occurrence": number,
"global_occurrence": number,
"text": string,
"start": number,
"end": number,
"placeholder": string
}
],
"entity_counts": {
"total": number,
"by_category": {
"Anatomy": number,
"Chemicals/Drugs": number,
"Concepts/Ideas": number,
"Disorders": number,
"Procedures": number
}
}
}

3.3 - Enviando jsonl e fazendo requisição em batch.
Implemente o envio do jsonl para que as questões sejam processadas

3.4 obtendo as respostas.
Crie uma celula na qual o codigo ficará consultando a requisição em batch até que ela esteja concluída. Quando concluída deve obter os resultados

4 - criando csv com a resposta final
crie um csv com a coluna question_id e outra chamada categorized_question. Nesse csv vc armazenará o id da questão e fornecido anteriormente e o json final retornado pelo gpt. Futuramente vou fazer um parsing desse json e usa-lo para minhas tarefas futuras.
Salve esse csv na pasta `data/ciia` com o nome "categorized_questions.csv". Salve também uma versão em xlsx na mesma pasta.

# Resultado final esperado:

Ao final espero obter um csv com cada uma das questões fornecidas e com uma saída como essa para a coluna categorized_question:

{
"questionId": "1",
"original_question": "Uma paciente de 39 anos, G2 PV1, com idade gestacional de 40 semanas (calculada por ecografia obstétrica de 10 semanas de idade gestacional), procura sua maternidade de referência. Ela refere movimentação fetal e nega perdas de líquido ou sangramento vaginal. Está em uso de metildopa 750 mg/dia, por hipertensão gestacional, com bom controle pressórico. A paciente tem fator ABO Rh: A+ e realizou todas as rotinas laboratoriais do pré-natal, as quais estavam normais. Sua última ecografia obstétrica com Doppler foi realizada há 4 semanas e evidenciou feto único, cefálico, com índice de líquido amniótico normal, peso fetal no percentil 20 e circunferência abdominal fetal no percentil 30. O Doppler obstétrico apresentou-se normal. Ao exame físico, apresenta-se afebril, eupneica com frequência cardíaca de 88 batimentos por minuto, pressão arterial de 127 × 66 mmHg. Ao exame físico obstétrico, identifica-se altura uterina de 34 cm, movimentação fetal presente, dinâmica uterina ausente e índice de Bishop de 8. À cardiotocografia, identificou-se aumento abrupto da frequência cardíaca fetal, com ápice maior ou igual a 15 batimentos por minuto e duração maior ou igual a 15 segundos; batimento cardíaco fetal basal de 130 batimentos por minuto e variabilidade da frequência cardíaca fetal de 20 batimentos por minuto. Nesse caso, conforme o Manual de Gestação de Alto Risco do Ministério da Saúde (2022), qual é a conduta médica adequada?",
"categorized_question": "Uma paciente de [Concepts/Ideas], [Concepts/Ideas], com [Concepts/Ideas] (calculada por [Procedures] de [Concepts/Ideas]), procura sua maternidade de referência. Ela refere [Disorders] e nega [Disorders] ou [Disorders]. Está em uso de [Chemicals/Drugs] [Concepts/Ideas], por [Disorders], com [Disorders]. A paciente tem [Concepts/Ideas] e realizou todas as [Procedures], as quais estavam normais. Sua última [Procedures] foi realizada há [Concepts/Ideas] e evidenciou [Concepts/Ideas], [Concepts/Ideas], com [Disorders], [Concepts/Ideas] e [Concepts/Ideas]. O [Procedures] apresentou-se normal. Ao [Procedures], apresenta-se [Disorders], [Disorders] com [Concepts/Ideas], [Concepts/Ideas]. Ao [Procedures], identifica-se [Concepts/Ideas], [Disorders], [Disorders] e [Concepts/Ideas]. À [Procedures], identificou-se [Disorders], com [Concepts/Ideas] e [Concepts/Ideas]; [Concepts/Ideas] e [Concepts/Ideas]. Nesse caso, conforme o Manual de [Concepts/Ideas] do Ministério da Saúde (2022), qual é a conduta médica adequada?",
"indexed_categorized_question": "Uma paciente de [Concepts/Ideas#1], [Concepts/Ideas#2], com [Concepts/Ideas#3] (calculada por [Procedures#1] de [Concepts/Ideas#4]), procura sua maternidade de referência. Ela refere [Disorders#1] e nega [Disorders#2] ou [Disorders#3]. Está em uso de [Chemicals/Drugs#1] [Concepts/Ideas#5], por [Disorders#4], com [Disorders#5]. A paciente tem [Concepts/Ideas#6] e realizou todas as [Procedures#2], as quais estavam normais. Sua última [Procedures#3] foi realizada há [Concepts/Ideas#7] e evidenciou [Concepts/Ideas#8], [Concepts/Ideas#9], com [Disorders#6], [Concepts/Ideas#10] e [Concepts/Ideas#11]. O [Procedures#4] apresentou-se normal. Ao [Procedures#5], apresenta-se [Disorders#7], [Disorders#8] com [Concepts/Ideas#12], [Concepts/Ideas#13]. Ao [Procedures#6], identifica-se [Concepts/Ideas#14], [Disorders#9], [Disorders#10] e [Concepts/Ideas#15]. À [Procedures#7], identificou-se [Disorders#11], com [Concepts/Ideas#16] e [Concepts/Ideas#17]; [Concepts/Ideas#18] e [Concepts/Ideas#19]. Nesse caso, conforme o Manual de [Concepts/Ideas#20] do Ministério da Saúde (2022), qual é a conduta médica adequada?",
"entities": [
{
"entity_id": "T1",
"category": "Concepts/Ideas",
"category_occurrence": 1,
"global_occurrence": 1,
"text": "39 anos",
"start": 16,
"end": 23,
"placeholder": "[Concepts/Ideas#1]"
},
{
"entity_id": "T2",
"category": "Concepts/Ideas",
"category_occurrence": 2,
"global_occurrence": 2,
"text": "G2 PV1",
"start": 25,
"end": 31,
"placeholder": "[Concepts/Ideas#2]"
},
{
"entity_id": "T3",
"category": "Concepts/Ideas",
"category_occurrence": 3,
"global_occurrence": 3,
"text": "idade gestacional de 40 semanas",
"start": 37,
"end": 68,
"placeholder": "[Concepts/Ideas#3]"
},
{
"entity_id": "T4",
"category": "Procedures",
"category_occurrence": 1,
"global_occurrence": 4,
"text": "ecografia obstétrica",
"start": 84,
"end": 104,
"placeholder": "[Procedures#1]"
},
{
"entity_id": "T5",
"category": "Concepts/Ideas",
"category_occurrence": 4,
"global_occurrence": 5,
"text": "10 semanas de idade gestacional",
"start": 108,
"end": 139,
"placeholder": "[Concepts/Ideas#4]"
},
{
"entity_id": "T6",
"category": "Disorders",
"category_occurrence": 1,
"global_occurrence": 6,
"text": "movimentação fetal",
"start": 192,
"end": 210,
"placeholder": "[Disorders#1]"
},
{
"entity_id": "T7",
"category": "Disorders",
"category_occurrence": 2,
"global_occurrence": 7,
"text": "perdas de líquido",
"start": 218,
"end": 235,
"placeholder": "[Disorders#2]"
},
{
"entity_id": "T8",
"category": "Disorders",
"category_occurrence": 3,
"global_occurrence": 8,
"text": "sangramento vaginal",
"start": 239,
"end": 257,
"placeholder": "[Disorders#3]"
},
{
"entity_id": "T9",
"category": "Chemicals/Drugs",
"category_occurrence": 1,
"global_occurrence": 9,
"text": "metildopa",
"start": 274,
"end": 283,
"placeholder": "[Chemicals/Drugs#1]"
},
{
"entity_id": "T10",
"category": "Concepts/Ideas",
"category_occurrence": 5,
"global_occurrence": 10,
"text": "750 mg/dia",
"start": 284,
"end": 294,
"placeholder": "[Concepts/Ideas#5]"
},
{
"entity_id": "T11",
"category": "Disorders",
"category_occurrence": 4,
"global_occurrence": 11,
"text": "hipertensão gestacional",
"start": 300,
"end": 323,
"placeholder": "[Disorders#4]"
},
{
"entity_id": "T12",
"category": "Disorders",
"category_occurrence": 5,
"global_occurrence": 12,
"text": "bom controle pressórico",
"start": 329,
"end": 352,
"placeholder": "[Disorders#5]"
},
{
"entity_id": "T13",
"category": "Concepts/Ideas",
"category_occurrence": 6,
"global_occurrence": 13,
"text": "fator ABO Rh: A+",
"start": 369,
"end": 385,
"placeholder": "[Concepts/Ideas#6]"
},
{
"entity_id": "T14",
"category": "Procedures",
"category_occurrence": 2,
"global_occurrence": 14,
"text": "rotinas laboratoriais do pré-natal",
"start": 406,
"end": 440,
"placeholder": "[Procedures#2]"
},
{
"entity_id": "T15",
"category": "Procedures",
"category_occurrence": 3,
"global_occurrence": 15,
"text": "ecografia obstétrica com Doppler",
"start": 479,
"end": 511,
"placeholder": "[Procedures#3]"
},
{
"entity_id": "T16",
"category": "Concepts/Ideas",
"category_occurrence": 7,
"global_occurrence": 16,
"text": "4 semanas",
"start": 529,
"end": 538,
"placeholder": "[Concepts/Ideas#7]"
},
{
"entity_id": "T17",
"category": "Concepts/Ideas",
"category_occurrence": 8,
"global_occurrence": 17,
"text": "feto único",
"start": 551,
"end": 561,
"placeholder": "[Concepts/Ideas#8]"
},
{
"entity_id": "T18",
"category": "Concepts/Ideas",
"category_occurrence": 9,
"global_occurrence": 18,
"text": "cefálico",
"start": 563,
"end": 571,
"placeholder": "[Concepts/Ideas#9]"
},
{
"entity_id": "T19",
"category": "Disorders",
"category_occurrence": 6,
"global_occurrence": 19,
"text": "índice de líquido amniótico normal",
"start": 577,
"end": 611,
"placeholder": "[Disorders#6]"
},
{
"entity_id": "T20",
"category": "Concepts/Ideas",
"category_occurrence": 10,
"global_occurrence": 20,
"text": "peso fetal no percentil 20",
"start": 613,
"end": 639,
"placeholder": "[Concepts/Ideas#10]"
},
{
"entity_id": "T21",
"category": "Concepts/Ideas",
"category_occurrence": 11,
"global_occurrence": 21,
"text": "circunferência abdominal fetal no percentil 30",
"start": 642,
"end": 688,
"placeholder": "[Concepts/Ideas#11]"
},
{
"entity_id": "T22",
"category": "Procedures",
"category_occurrence": 4,
"global_occurrence": 22,
"text": "Doppler obstétrico",
"start": 692,
"end": 710,
"placeholder": "[Procedures#4]"
},
{
"entity_id": "T23",
"category": "Procedures",
"category_occurrence": 5,
"global_occurrence": 23,
"text": "exame físico",
"start": 736,
"end": 748,
"placeholder": "[Procedures#5]"
},
{
"entity_id": "T24",
"category": "Disorders",
"category_occurrence": 7,
"global_occurrence": 24,
"text": "afebril",
"start": 763,
"end": 770,
"placeholder": "[Disorders#7]"
},
{
"entity_id": "T25",
"category": "Disorders",
"category_occurrence": 8,
"global_occurrence": 25,
"text": "eupneica",
"start": 772,
"end": 780,
"placeholder": "[Disorders#8]"
},
{
"entity_id": "T26",
"category": "Concepts/Ideas",
"category_occurrence": 12,
"global_occurrence": 26,
"text": "frequência cardíaca de 88 batimentos por minuto",
"start": 785,
"end": 832,
"placeholder": "[Concepts/Ideas#12]"
},
{
"entity_id": "T27",
"category": "Concepts/Ideas",
"category_occurrence": 13,
"global_occurrence": 27,
"text": "pressão arterial de 127 × 66 mmHg",
"start": 834,
"end": 867,
"placeholder": "[Concepts/Ideas#13]"
},
{
"entity_id": "T28",
"category": "Procedures",
"category_occurrence": 6,
"global_occurrence": 28,
"text": "exame físico obstétrico",
"start": 872,
"end": 895,
"placeholder": "[Procedures#6]"
},
{
"entity_id": "T29",
"category": "Concepts/Ideas",
"category_occurrence": 14,
"global_occurrence": 29,
"text": "altura uterina de 34 cm",
"start": 910,
"end": 933,
"placeholder": "[Concepts/Ideas#14]"
},
{
"entity_id": "T30",
"category": "Disorders",
"category_occurrence": 9,
"global_occurrence": 30,
"text": "movimentação fetal presente",
"start": 935,
"end": 962,
"placeholder": "[Disorders#9]"
},
{
"entity_id": "T31",
"category": "Disorders",
"category_occurrence": 10,
"global_occurrence": 31,
"text": "dinâmica uterina ausente",
"start": 964,
"end": 988,
"placeholder": "[Disorders#10]"
},
{
"entity_id": "T32",
"category": "Concepts/Ideas",
"category_occurrence": 15,
"global_occurrence": 32,
"text": "índice de Bishop de 8",
"start": 991,
"end": 1012,
"placeholder": "[Concepts/Ideas#15]"
},
{
"entity_id": "T33",
"category": "Procedures",
"category_occurrence": 7,
"global_occurrence": 33,
"text": "cardiotocografia",
"start": 1016,
"end": 1032,
"placeholder": "[Procedures#7]"
},
{
"entity_id": "T34",
"category": "Disorders",
"category_occurrence": 11,
"global_occurrence": 34,
"text": "aumento abrupto da frequência cardíaca fetal",
"start": 1049,
"end": 1093,
"placeholder": "[Disorders#11]"
},
{
"entity_id": "T35",
"category": "Concepts/Ideas",
"category_occurrence": 16,
"global_occurrence": 35,
"text": "ápice maior ou igual a 15 batimentos por minuto",
"start": 1099,
"end": 1146,
"placeholder": "[Concepts/Ideas#16]"
},
{
"entity_id": "T36",
"category": "Concepts/Ideas",
"category_occurrence": 17,
"global_occurrence": 36,
"text": "duração maior ou igual a 15 segundos",
"start": 1149,
"end": 1185,
"placeholder": "[Concepts/Ideas#17]"
},
{
"entity_id": "T37",
"category": "Concepts/Ideas",
"category_occurrence": 18,
"global_occurrence": 37,
"text": "batimento cardíaco fetal basal de 130 batimentos por minuto",
"start": 1187,
"end": 1246,
"placeholder": "[Concepts/Ideas#18]"
},
{
"entity_id": "T38",
"category": "Concepts/Ideas",
"category_occurrence": 19,
"global_occurrence": 38,
"text": "variabilidade da frequência cardíaca fetal de 20 batimentos por minuto",
"start": 1249,
"end": 1319,
"placeholder": "[Concepts/Ideas#19]"
},
{
"entity_id": "T39",
"category": "Concepts/Ideas",
"category_occurrence": 20,
"global_occurrence": 39,
"text": "Gestação de Alto Risco",
"start": 1354,
"end": 1376,
"placeholder": "[Concepts/Ideas#20]"
}
],
"entity_counts": {
"total": 39,
"by_category": {
"Anatomy": 0,
"Chemicals/Drugs": 1,
"Concepts/Ideas": 20,
"Disorders": 11,
"Procedures": 7
}
}
}
