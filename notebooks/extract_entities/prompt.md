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
   Exemplos: 12 semanas, G2P1, IMC 35, risco obstétrico, tempo de evolução.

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
Não adicione informações ao texto nem invente novas entidades.

Aqui temos um exemplo de categorização para uma questão:

Questão original:
"Mulher multípara, com gestação de 34 semanas e um dia, chega à maternidade com queixa de dor em cólica e endurecimento do abdome. Ao exame: presença de contrações uterinas frequentes (uma a cada cinco minutos), colo uterino com 50% de esvaecimento e 1 cm de dilatação, vitalidade fetal preservada. A conduta correta a ser adotada para a paciente é"

Questão categorizada:
"[Concepts/Ideas], com [Concepts/Ideas], chega à maternidade com queixa de [Disorders] e [Disorders]. Ao [Procedures]: presença de [Disorders] ([Concepts/Ideas]), [Anatomy] com [Concepts/Ideas] de [Disorders] e [Concepts/Ideas] de [Disorders], [Disorders]. A conduta correta a ser adotada para a paciente é "

Se trabalho a partir de agora é fazer essa categorização para a seguinte questão:

quesstion_id: [QUESTION_ID]

question: [QUESTION]

Retorne apenas um JSON válido no seguinte formato:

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

Regras:

- "categorized_question" deve usar apenas os marcadores genéricos, como [Disorders].
- "indexed_categorized_question" deve usar marcadores únicos, como [Disorders#1], [Disorders#2].
- "category_occurrence" conta a ocorrência dentro da própria categoria.
- "global_occurrence" conta a ocorrência considerando todas as entidades da questão, da esquerda para a direita.
- "start" e "end" são os índices da entidade no texto original, com "end" exclusivo.
- Não invente entidades.
- Quando múltiplos termos formarem uma única entidade médica, substitua o trecho completo por uma única entidade.
- É muito importante que você retorne o json completo com todas as entidades. Não retorne o json pela metade
