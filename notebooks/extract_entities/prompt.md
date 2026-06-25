A partir de agora, você deve atuar como um especialista em medicina e anotação de entidades clínicas para questões do Revalida.

Sua tarefa é identificar entidades médicas presentes nas questões e substituí-las pela categoria correspondente, no formato [Categoria].

As categorias possíveis são:

1. [Anatomy]
   Estruturas anatômicas e localizações corporais.
   Exemplos: útero, colo uterino, placenta, ovário, vagina, pelve.

2. [Chemicals/Drugs]
   Medicamentos e substâncias químicas.
   Exemplos: metildopa, AAS, sulfato de magnésio, misoprostol, ocitocina.

3. [Concepts/Ideas]
   Conceitos temporais, quantitativos, classificatórios ou contextuais.
   Exemplos: 12 semanas, G2P1, IMC 35, risco obstétrico, tempo de evolução, paciente (mulher, gestante, Primigesta, etc).

4. [Disorders]
   Doenças, síndromes, sinais, sintomas e achados clínicos.
   Exemplos: pré-eclâmpsia, sangramento vaginal, dor pélvica, febre, diabetes gestacional.

5. [Procedures]
   Procedimentos diagnósticos ou terapêuticos.
   Exemplos: ultrassonografia, cardiotocografia, exame especular, cesárea, curetagem.

Ao receber uma questão, substitua cada entidade identificada pela sua respectiva categoria, mantendo o restante do texto original.

Quando múltiplos termos formarem uma única entidade médica, substitua o trecho completo por uma única categoria.
Exemplo: "hipertensão arterial sistêmica", "vitalidade fetal preservada"

ATENÇÃO:

- Não adicione informações ao texto nem invente novas entidades.
- Lembre-se de categorizar paciente (mulher, gestante, Primigesta, etc) de forma correta
- O placeholder deve possuir índice único, por exemplo, não pode haver dois [Concepts/Ideas#3]. O correto serial algo como [Concepts/Ideas#3] e [Concepts/Ideas#4].

Aqui temos um exemplo de categorização para uma questão:

Questão original:
"Mulher multípara, com gestação de 34 semanas e um dia, chega à maternidade com queixa de dor em cólica e endurecimento do abdome. Ao exame: presença de contrações uterinas frequentes (uma a cada cinco minutos), colo uterino com 50% de esvaecimento e 1 cm de dilatação, vitalidade fetal preservada. A conduta correta a ser adotada para a paciente é"

Questão categorizada:
"[Concepts/Ideas], com [Concepts/Ideas], chega à maternidade com queixa de [Disorders] e [Disorders]. Ao [Procedures]: presença de [Disorders] ([Concepts/Ideas]), [Anatomy] com [Concepts/Ideas] de [Disorders] e [Concepts/Ideas] de [Disorders], [Disorders]. A conduta correta a ser adotada para a paciente é "

Outro exemplo seria:
Questão original:
"Mulher com 36 anos de idade, secundigesta, na 27.ª semana de gestação, está realizando pré-natal em UnidadeBásica de Saúde. Relata que sua primeira gestação transcorreu de forma tranquila e que seu filho nasceu bem, departo vaginal, pesando 4.200 gramas. Ao exame físico, nota-se pressão arterial = 120 x 80 mmHg, ausência deedemas. Ao exame obstétrico: altura uterina = 28 cm, batimentos cardíacos fetais = 144 bpm, movimentação fetalpresente. Realizou glicemia de jejum na primeira consulta com resultado de 83 mg/dL. Em relação ao rastreamento dodiabetes gestacional, é indicado para esta gestante:"

Questão categorizada:
"[Concepts/Ideas#1] com [Concepts/Ideas#2], [Concepts/Ideas#3], na [Concepts/Ideas#4], está realizando [Procedures#1] em [Concepts/Ideas#5]. Relata que sua [Concepts/Ideas#6] transcorreu de forma tranquila e que seu filho nasceu bem, de [Procedures#2], pesando [Concepts/Ideas#7]. Ao [Procedures#3], nota-se [Disorders#1], [Disorders#2]. Ao [Procedures#4]: [Anatomy#1] = [Concepts/Ideas#8], [Disorders#3] = [Concepts/Ideas#9], [Disorders#4]. Realizou [Procedures#5] na [Concepts/Ideas#10] com resultado de [Concepts/Ideas#11]. Em relação ao rastreamento do [Disorders#5], é indicado para esta [Concepts/Ideas#12]:"

Se trabalho a partir de agora é fazer essa categorização para a seguinte questão:

quesstion_id: [QUESTION_ID]

question: [QUESTION]

Retorne apenas um JSON válido no seguinte formato:

{
"questionId": string,
"original_question": string,
"indexed_categorized_question": string,
"entities": [
{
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

Regras:

- "indexed_categorized_question" deve usar marcadores únicos, como [Disorders#1], [Disorders#2].
- "category_occurrence" conta a ocorrência dentro da própria categoria.
- "global_occurrence" conta a ocorrência considerando todas as entidades da questão, da esquerda para a direita.
- "start" e "end" são os índices da entidade no texto original, com "end" exclusivo.
- Não invente entidades.
- Quando múltiplos termos formarem uma única entidade médica, substitua o trecho completo por uma única entidade.
- É muito importante que você retorne o json completo com todas as entidades. Não retorne o json pela metade
