# Descrição geral

A partir de agora você vai me ajudar a desenvolver meus experimentos de pesquisa. O objetivo é rodar alguns prompts em llms para que esses llms respondam questões do revalida. Após isso irei avaliar o desempenho. Vou fazer alguns testes mais complexos como omitir ou não algumas entidades da questão e realizar uma análise fatorial.

Sua tarefa nesse momento é me ajudar a construir todos os prompts necessários para rodar essa análise fatorial.

Essa seria uma questão original:

Uma gestante de 28 anos de idade, primigesta, comparece à Unidade Básica de Saúde no dia 25 de junho de 2015, relatando que “seu bebê passou da data de nascer”. Ao verificar o cartão da gestante, o médico encontrou anotação de data da última menstruação de 06/09/2014 e realização de ultrassonografia em 01/11/2014, mostrando idade gestacional de 08 semanas pela biometria fetal. Ao exame obstétrico: altura uterina = 34 cm, feto único, cefálico, insinuado, frequência cardíaca fetal = 140 bpm sem desacelerações, colo apagado 50%, fechado e pressão arterial = 100 x 60 mmHg. Após essa avaliação, qual seria a conduta apropriada?

E essa seria uma questão com as entidades extraídas:

Uma [Concepts/Ideas#1], [Concepts/Ideas#2], comparece à Unidade Básica de Saúde no [Concepts/Ideas#3], relatando que “[Concepts/Ideas#4]”. Ao verificar o cartão da [Concepts/Ideas#5], o médico encontrou anotação de [Concepts/Ideas#6] e realização de [Procedures#1], mostrando [Concepts/Ideas#7] pela [Procedures#2]. Ao [Procedures#3]: [Anatomy#1] = [Concepts/Ideas#8], [Concepts/Ideas#9], [Concepts/Ideas#10], [Concepts/Ideas#11], [Concepts/Ideas#12] = [Concepts/Ideas#13] sem [Disorders#1], [Anatomy#2] [Disorders#2], [Disorders#3] e [Concepts/Ideas#14]. Após essa avaliação, qual seria a conduta apropriada?

# Passo a passo da tarefa:

1 - Entendendo o problema.
Cada questão pode ter 5 tipos de entidades diferentes 1.[Anatomy] 2.[Chemicals/Drugs] 3.[Concepts/Ideas] 4.[Disorders] 5.[Procedures]
Para a análise fatorial precisamos gerar todas as combinações possíveis para cada questão de forma que cada uma dessas entidades podem estar presentes ou não. Por exemplo, no caso que [Anatomy] esta presente, e as demais não, teremos todas [Anatomy#1], [Anatomy#2], [Anatomy#3], ... ,[Anatomy#N] preenchidas. Dessa forma teremos 2⁵ = 32 combinações por questão. Cada combinação pode ser representada por um vetor como
00000
10000
11111
Sendo que quando a categoria estiver presente marcamos 1 e quanto estiver ausente marcamos 0. A posição do vetor representa a lista informada acima. 1 = Anatomy, 2=Chemical/Drugs, 3=Concepts/Ideas, etc

2 - Obtendo questões
Você deve acessar o arquivo `categorized_questions` presente na pasta `data/ciia`. Leia esse arquivo, ele contém cada uma das questões.

3 - Gerando uma questão com uma combinação específica
Nesse csv temos a coluna `categorized_questions`. Nessa coluna temos um json com a seguinte estrutura:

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

Se você analisar bem vai entender que é possível reconstruir a questão analisando as entidades. Por exemplo para o placeholder [Concepts/Ideas#1] existe uma entidade na qual o valor placeholder é igual [Concepts/Ideas#1]. Dessa forma para construir os prompts para a analise fatorial quando a combinação for [Concepts/Ideas] e [Anatomy] todas as entidades dessas categorias devem ser reconstruidas, ou seja os N [Concepts/Ideas] e [Concepts/Ideas] serão adicionados. Dessa forma teremos um prompt com essas entidades reconstruídas e as demais ainda ocultas. Veja bem, A análise fatorial é feita a nível de categoria, quando uma categoria esta presente todas suas N categorias semelhantes devem estar presentes. Logo, cada questão possuirá 32 prompts diferentes (2⁵).

Para construir o prompt você deve acessar o csv citado anteriormente, para cada linha acessar a coluna categorized_questions e por meio disso estruturar uma lógica para gerar a questão com uma das 32 combinações e acessar o arquivo "fatorial_prompt.md" a questão gerada deve ser substituida em [QUESTION].

4 - Gerando csv final com todos os prompts.
Ao final de tudo deve ser gerado um csv com uma coluna `question_id`, uma coluna `fatorial_id`, `original question` e `prompt`.

question_id deve ser o mesmo id do csv base usado aqui, o fatorial_id deve ser o vetor explicando qual combinação é aquela, lembrando que cada posição do vetor corresponde a essa ordem:

1. [Anatomy]
2. [Chemicals/Drugs]
3. [Concepts/Ideas]
4. [Disorders]
5. [Procedures]

Logo, uma combinação de Anatomy e Disorders seria "10010". Na coluna fatorial_id o vetor deve ser representado como uma string do tipo "00000", "10101", "11111".
Para cada questão vamos ter 32 linhas, uma para cada combinação. As 32 linhas para uma questão deve estar em sequencia. No final quero um csv com as 32 \* N questões existentes no csv anterior.

O csv deve ser salvo na pasta data >> ciia >> factorial_prompts_csv
