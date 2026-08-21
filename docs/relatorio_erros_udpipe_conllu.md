# Relatório de auditoria do fluxo UDPipe e dos arquivos CoNLL-U

## Identificação da auditoria

- Data: 16 de agosto de 2026.
- Estado do repositório: commit `48f1d06`, após o merge do fluxo com a
  alternativa `E`.
- Escopo: `src/UD_pipeline.py`, `src/adicionar_letra_E.py`, PDFs originais,
  CSVs/JSONs de questões, `data/conllu/` e
  `data/conllu-letra-E-adicionada/`.
- Conteúdo CIIA: excluído da auditoria.
- Serviços externos: nenhum serviço UDPipe foi chamado durante a auditoria.

Os PDFs em `data/pdfs-revalida/` foram tratados como fonte primária. Os CSVs e
JSONs foram tratados como representações estruturadas intermediárias, e os
arquivos CoNLL-U como representações derivadas.

> Atualização de estado — após a auditoria, o usuário aprovou as versões com
> alternativa `E` e determinou sua promoção. Os CSVs e CoNLL-U de 2011–2013
> foram movidos para as pastas canônicas `data/csv-questions/` e
> `data/conllu/`; as pastas `*-letra-E-adicionada/` ficaram sem arquivos. Os
> XLSX correspondentes foram regenerados a partir dos CSVs. No XLSX de 2012,
> três valores da coluna `images` foram truncados para 32.767 caracteres, o
> limite do formato Excel; os CSVs preservam os valores integrais. As seções
> seguintes registram os achados da auditoria anterior à promoção e devem ser
> interpretadas como histórico técnico.

## Conclusão executiva

Os arquivos auditados são estruturalmente legíveis como CoNLL-U, mas não podem
ser considerados linguisticamente ou textualmente corretos. As validações
formais passam porque verificam apenas uma parte da especificação e não testam a
fidelidade do corpus em relação às questões de origem.

Os problemas de maior impacto são:

1. os CoNLL-U canônicos ainda não contêm a alternativa `E` de 2011–2013;
2. a versão separada com `E` contém transcrições incorretas e fusões de
   alternativas;
3. questões 101–110 de provas com 110 questões não estão representadas;
4. o filtro de tamanho remove conteúdo legítimo;
5. alternativas diferentes são frequentemente analisadas como uma única
   sentença e uma única árvore sintática;
6. pontuação e marcação Markdown contaminam tokens, lemas e relações
   sintáticas;
7. o validador interno não detecta essas perdas e corrupções.

## Resumo dos achados

| ID | Severidade | Achado | Situação |
|---|---|---|---|
| UDP-01 | Crítica | Possível exclusão não documentada das questões 101–110 de 2011–2015 | Requer decisão metodológica |
| UDP-02 | Alta | CoNLL-U canônico sem a alternativa `E` de 2011–2013 | Confirmado |
| UDP-03 | Alta | Duas transcrições substantivamente erradas na fonte da alternativa `E` | Confirmado nos PDFs |
| UDP-04 | Alta | Filtro de frases curtas remove texto legítimo | Confirmado |
| UDP-05 | Alta | 112 fronteiras entre alternativas `A`–`D` foram fundidas | Confirmado |
| UDP-06 | Alta | Seis fronteiras `D`–`E` foram fundidas na versão com `E` | Confirmado |
| UDP-07 | Alta | Tokenização contém grande volume de pontuação presa a palavras | Confirmado |
| UDP-08 | Alta | Validação interna não verifica fidelidade textual nem a árvore UD completa | Confirmado no código |
| UDP-09 | Alta | Verificação TLS do serviço UDPipe está desabilitada | Confirmado no código |
| UDP-10 | Média | Markdown de tabelas e ênfase é processado como texto linguístico | Confirmado |
| UDP-11 | Média | `--skip-udpipe` continua chamando o UDPipe remoto | Confirmado no código |
| UDP-12 | Média | `--years` aparenta aceitar subconjuntos, mas o fluxo os rejeita | Confirmado no código |
| UDP-13 | Média | Há dois corpora concorrentes, sem promoção/versionamento explícito | Confirmado |
| UDP-14 | Média | O script da letra `E` usa `zip()` e trunca entradas silenciosamente | Confirmado no código |
| UDP-15 | Média | Imagens são removidas sem metadado equivalente no CoNLL-U | Confirmado no código |
| UDP-16 | Média | Execuções remotas não têm cache, hash de entrada ou manifesto completo | Confirmado no fluxo |

## 1. Estado atual dos corpora

### 1.1 CoNLL-U canônico

`data/conllu/` contém 13 arquivos e 11.596 blocos de sentença:

| Ano | Questões | Sentenças |
|---:|---:|---:|
| 2011 | 100 | 980 |
| 2012 | 100 | 925 |
| 2013 | 100 | 887 |
| 2014 | 100 | 911 |
| 2015 | 100 | 956 |
| 2016 | 100 | 872 |
| 2017 | 100 | 854 |
| 2020 | 100 | 901 |
| 2021 | 100 | 966 |
| 2022 | 100 | 844 |
| 2023 | 100 | 817 |
| 2024 | 100 | 874 |
| 2025 | 100 | 809 |

Esses arquivos contêm o enunciado e as alternativas `A`–`D`. As alternativas
`E` legítimas de 2011–2013 não estão presentes.

### 1.2 CoNLL-U com alternativa E

O merge adicionou um corpus separado em
`data/conllu-letra-E-adicionada/`:

| Ano | Questões | Sentenças | Alternativas E no JSON |
|---:|---:|---:|---:|
| 2011 | 100 | 1.091 | 100 |
| 2012 | 100 | 1.027 | 100 |
| 2013 | 100 | 991 | 100 |

Os três arquivos têm dez colunas nas linhas de tokens, `sent_id` únicos e uma
raiz por bloco. Isso comprova validade estrutural básica, não fidelidade
textual ou qualidade linguística.

Não existe manifesto declarando qual das duas pastas é a versão oficial. A
versão com `E` não deve substituir automaticamente a versão canônica enquanto
os erros abaixo não forem corrigidos e o corpus não for regenerado.

## 2. Alternativa E

### 2.1 Anos em que E é legítima

Os PDFs originais confirmam cinco alternativas (`A`–`E`) nas provas de 2011,
2012 e 2013. A partir de 2014, as questões estruturadas usam `A`–`D`.

Após o merge, o carregador passou a procurar `A`–`E` em
[`src/UD_pipeline.py`](../src/UD_pipeline.py#L129). Como os JSONs posteriores a
2013 não possuem `E`, a quinta alternativa fica vazia nesses anos.

### 2.2 Transcrições erradas confirmadas nos PDFs

Foram encontrados dois erros substantivos nos dados usados para gerar o corpus
com `E`:

| Prova/questão | Texto registrado | Texto do PDF |
|---|---|---|
| 2011/1 | `requer antibioticoterapia antiespasmódicos.` | `requer antibioticoterapia imediata e uso de antiespasmódicos.` |
| 2012/17 | `... prednisolona oral e manutenção oxigênio.` | `... prednisolona oral e manutenção do oxigênio.` |

Há ainda normalizações tipográficas, como `PaCO2` em lugar de `PaCO₂` e `5.°`
em lugar de `5.º`. Elas não alteram o conteúdo clínico, mas alteram a forma e
podem afetar análises de tokens e caracteres.

Os dois erros substantivos aparecem em `data/letras-E.csv`, nos CSVs com `E`,
nos JSONs e, consequentemente, nos CoNLL-U derivados. Corrigir apenas o CoNLL-U
manualmente não é adequado: as fontes estruturadas devem ser corrigidas e as
questões devem ser novamente processadas pelo mesmo modelo UDPipe.

### 2.3 Fusão das alternativas D e E

Na versão com `E`, seis fronteiras `D`–`E` não correspondem a uma fronteira de
sentença:

- 2011: questões 2, 57 e 90;
- 2012: questões 66 e 95;
- 2013: questão 62.

Na questão 2/2011, por exemplo, o bloco contém simultaneamente o fim de `D` e
toda a alternativa `E`:

```text
administrar a vacina contra varicela e o aciclovir por 10 dias.
administrar a vacina contra varicela e imunoglobulina específica.
```

No mesmo bloco, o token `dias.` recebe o lema incorreto `dias.e`. Após a
promoção, a evidência está em
[`Frases_prova_2011.conllu`](../data/conllu/Frases_prova_2011.conllu#L345).

## 3. Quantidade de questões

[`EXPECTED_QUESTIONS_PER_YEAR`](../src/UD_pipeline.py#L25) impõe exatamente 100
questões para todos os anos, e `load_questions()` rejeita qualquer quantidade
diferente em [`src/UD_pipeline.py`](../src/UD_pipeline.py#L104).

Entretanto, os PDFs de 2011, 2012, 2013, 2014 e 2015 apresentam questões até a
110. Todos os CSVs, JSONs e CoNLL-U desses anos terminam na questão 100. Isso
representa uma possível exclusão de 50 questões no total.

Não foi encontrada documentação que defina o uso intencional somente das 100
primeiras questões. Por alterar a população do estudo, a decisão de incluir ou
excluir 101–110 deve ser definida metodologicamente antes de modificar o
pipeline.

### 3.1 Truncamento silencioso no script da letra E

`data/letras-E.csv` contém 110 linhas de dados por ano, mas os CSVs de entrada
têm apenas 100 questões. O script combina as coleções com `zip()` em
[`src/adicionar_letra_E.py`](../src/adicionar_letra_E.py#L47). Como `zip()`
termina na coleção menor, as alternativas `E` de 101–110 são descartadas sem
erro ou aviso.

O script também lê `question_number` na variável `num`, mas não o usa para
validar o alinhamento. Assim, uma linha ausente ou fora de ordem pode associar
uma alternativa `E` à questão errada.

## 4. Perda de conteúdo por tamanho mínimo

O pipeline descarta qualquer bloco com até três caracteres em
[`src/UD_pipeline.py`](../src/UD_pipeline.py#L279):

```python
if not text or len(text) <= MIN_SENTENCE_LENGTH:
    continue
```

Esse filtro remove sentenças curtas legítimas. Foram confirmadas as seguintes
perdas:

| Prova/questão | Conteúdo perdido |
|---|---|
| 2011/57 | marcador `II.` |
| 2011/90 | marcador `II.` |
| 2022/99 | partes curtas que formam `12. ed.` em uma referência |

O `sent_id` é calculado a partir da quantidade de registros já aceitos. Depois
de um descarte, o próximo bloco reutiliza o número, ocultando a lacuna na
sequência. Portanto, a continuidade dos `sent_id` não prova que nenhum texto foi
removido.

## 5. Perda de fronteiras e fusão de alternativas

O pipeline inicialmente separa enunciado e alternativas por quebras de linha,
mas `normalize_statement()` converte todas as quebras em espaços em
[`src/UD_pipeline.py`](../src/UD_pipeline.py#L87). Os rótulos `A:`, `B:`, `C:`,
`D:` e `E:` são montados em uma variável comentada/não utilizada. O UDPipe
recebe, portanto, um único texto sem indicação confiável de fronteiras entre
campos.

### 5.1 Fusões confirmadas entre alternativas A–D

No corpus canônico foram encontradas 112 fronteiras de alternativas dentro do
mesmo bloco sintático:

| Fronteira | Ocorrências |
|---|---:|
| `A`–`B` | 36 |
| `B`–`C` | 37 |
| `C`–`D` | 39 |
| **Total** | **112** |

Questões afetadas:

| Ano | Fronteiras fundidas |
|---:|---|
| 2011 | `A-B`: 39, 55, 57, 90; `B-C`: 45, 57, 76, 90; `C-D`: 57, 90 |
| 2012 | `A-B`: 66, 72, 84, 98; `B-C`: 14, 54, 66; `C-D`: 66 |
| 2013 | `A-B`: 25, 28, 40, 62, 65; `B-C`: 3, 48, 62, 71; `C-D`: 62 |
| 2014 | `A-B`: 6, 58, 67, 71, 100; `B-C`: 78; `C-D`: 34, 43, 62, 66, 83 |
| 2015 | `B-C`: 82; `C-D`: 32 |
| 2016 | `B-C`: 6, 10, 38, 49 |
| 2017 | `A-B`: 2, 34, 39, 90; `B-C`: 34, 56, 60, 90; `C-D`: 8, 34, 41, 81, 90 |
| 2020 | `A-B`: 71; `B-C`: 4, 23, 46, 93; `C-D`: 11, 17, 76 |
| 2021 | `A-B`: 31, 81; `B-C`: 1, 32, 75; `C-D`: 61, 79, 85 |
| 2022 | `A-B`: 1, 5, 80, 99; `B-C`: 85, 99; `C-D`: 23, 31, 41, 63, 66, 78, 82, 95, 99 |
| 2023 | `A-B`: 2, 36, 60; `B-C`: 26, 50, 71; `C-D`: 32 |
| 2024 | `A-B`: 35, 69; `B-C`: 13, 19, 40; `C-D`: 8, 46, 58, 94 |
| 2025 | `A-B`: 53, 89; `B-C`: 49; `C-D`: 41, 49, 56, 83 |

### 5.2 Assimetria entre o enunciado e a alternativa A

Em 783 questões, a fronteira entre o enunciado e `A` não coincide com uma
fronteira de sentença. Parte desses casos é gramaticalmente esperada, pois o
enunciado termina com uma construção completada pela alternativa. Entretanto,
apenas `A` é concatenada como continuação do enunciado; `B`–`E` aparecem depois.
Isso cria uma assimetria sistemática: a análise sintática de `A` recebe o
contexto do enunciado, enquanto as demais alternativas tendem a ser analisadas
isoladamente.

Exemplo em
[`Frases_prova_2025.conllu`](../data/conllu/Frases_prova_2025.conllu#L126): o
enunciado e a alternativa `A` formam uma única árvore, enquanto `B`, `C` e `D`
começam em blocos posteriores.

Qualquer correção exige uma decisão metodológica entre, pelo menos:

1. analisar somente os enunciados;
2. analisar cada alternativa isoladamente;
3. analisar cada combinação `enunciado + alternativa`;
4. manter todos os campos em um documento, mas preservar fronteiras e rótulos.

## 6. Tokenização e anotação linguística

### 6.1 Pontuação anexada a tokens lexicais

Uma triagem ampla encontrou 1.255 tokens lexicais terminados em ponto, além de
três tokens com `?`, `!`, `;` ou `:` anexados. A contagem ampla pode incluir
abreviações legítimas, mas há muitos erros inequívocos, por exemplo:

- `varicela.` como `NOUN`, lema `varicela.`;
- `antivaricela.` como `NOUN`, lema `antivaricela.`;
- `dias.` como `NOUN`, lema `dias.e`;
- `Médica?` como `PROPN` dentro de uma árvore;
- `abaixo.` como `ADV`, sem token de pontuação separado.

Distribuição da triagem por ano no corpus canônico:

| Ano | Tokens lexicais terminados em ponto |
|---:|---:|
| 2011 | 92 |
| 2012 | 72 |
| 2013 | 120 |
| 2014 | 111 |
| 2015 | 55 |
| 2016 | 109 |
| 2017 | 120 |
| 2020 | 82 |
| 2021 | 95 |
| 2022 | 97 |
| 2023 | 114 |
| 2024 | 109 |
| 2025 | 79 |

Esse problema altera forma, lema, classe gramatical e potencialmente toda a
árvore de dependências. Ele não é detectado pelo validador atual porque dez
colunas e uma raiz continuam presentes.

### 6.2 Alteração de espaçamento pelo tokenizador

Na questão 66/2012, a fonte contém `2 400 leuc./mL`, mas o texto do CoNLL-U
registra `2 400 leuc. /mL`. Essa alteração não elimina conteúdo, porém rompe a
fidelidade literal e pode alterar contagens e buscas baseadas em forma.

### 6.3 Qualidade das análises sintáticas

Foram observadas análises evidentemente degradadas quando dois campos são
fundidos. Na questão 2/2011 com `E`, duas alternativas diferentes ficam sob uma
única raiz, `aciclovir` recebe análise verbal e `dias.` recebe o lema `dias.e`.

Não foi realizada uma avaliação linguística manual de todas as 11.596 árvores.
Assim, o número total de erros de POS, lema e dependência provavelmente é maior
do que os casos contabilizados automaticamente.

## 7. Contaminação por marcação não linguística

### 7.1 Markdown

No corpus canônico foram encontrados:

- 30 blocos com sintaxe de tabela, como `|---|`;
- 215 blocos com asteriscos usados como ênfase ou itálico.

Esses caracteres são enviados ao UDPipe e podem virar tokens e relações
sintáticas. Por exemplo, `*Obstetrícia*` é tokenizado com os asteriscos em
[`Frases_prova_2022.conllu`](../data/conllu/Frases_prova_2022.conllu#L22540).

Tabelas serializadas em uma única linha são particularmente problemáticas:
cabeçalhos, separadores e células diferentes podem ser analisados como uma
sentença comum.

### 7.2 Imagens

`normalize_statement()` remove `[image_box]` e `image_box` completamente em
[`src/UD_pipeline.py`](../src/UD_pipeline.py#L88). Com isso, o CoNLL-U preserva
frases como “conforme figura a seguir”, mas não preserva no próprio documento a
informação de que havia uma imagem naquele ponto.

Mesmo que a imagem não seja analisada linguisticamente, sua existência deve ser
preservada em metadado se for relevante para rastreabilidade ou interpretação
das questões.

## 8. Problemas no script de adição da letra E

Além do truncamento por `zip()`, `src/adicionar_letra_E.py` apresenta os
seguintes problemas:

- executa todo o processamento na importação, sem função `main()`;
- não valida se `question_number` coincide entre as duas fontes;
- não valida se há duplicatas ou lacunas;
- não compara a quantidade final com a quantidade esperada;
- não cria explicitamente o diretório de saída;
- abre arquivos sem declarar `encoding` e `newline`;
- sobrescreve os CSVs derivados ao ser executado;
- usa `assert` para validação de dados, que pode ser removido com Python
  otimizado (`python -O`).

Para dados científicos, o alinhamento deve ser feito pela chave
`(ano, question_number)`, com falha explícita para ausências, duplicatas ou
quantidades diferentes.

## 9. Problemas operacionais e de segurança do pipeline

### 9.1 Verificação TLS desabilitada

O cliente HTTP configura `check_hostname = False` e `CERT_NONE` em
[`src/UD_pipeline.py`](../src/UD_pipeline.py#L180). Isso impede a autenticação
do servidor TLS e permite que respostas sejam interceptadas ou substituídas.
Como o resultado remoto se torna dado científico derivado, essa configuração
também afeta a confiança na proveniência.

### 9.2 `--skip-udpipe` não evita o serviço UDPipe

O nome da opção sugere execução local sem UDPipe, mas o fluxo sempre chama
`call_udpipe_online()` em [`src/UD_pipeline.py`](../src/UD_pipeline.py#L266).
Com `--skip-udpipe`, apenas `tagger` e `parser` são omitidos; a tokenização
continua remota. Isso pode causar chamadas externas inesperadas.

### 9.3 `--years` não permite subconjuntos

A interface aceita uma lista arbitrária em `--years`, mas `main()` rejeita
qualquer lista que omita um ano de `EXPECTED_YEARS` em
[`src/UD_pipeline.py`](../src/UD_pipeline.py#L508). Assim, comandos como
`--years 2011` falham, apesar de serem compatíveis com a interface apresentada.

### 9.4 Diretório padrão diferente do corpus canônico

O diretório de saída padrão é `src/outputs/`, enquanto os artefatos usados no
repositório ficam em `data/conllu/`. Sem uma etapa explícita de promoção, uma
execução bem-sucedida não atualiza o corpus canônico e pode deixar versões
concorrentes.

### 9.5 Reprodutibilidade incompleta

O cabeçalho registra o modelo UDPipe, mas faltam elementos para reproduzir e
auditar integralmente uma execução:

- hashes dos JSONs de entrada;
- hash ou identificador imutável do conjunto completo de dados;
- versão do código/commit que gerou o arquivo;
- data e identificador da execução;
- parâmetros em formato legível por máquina;
- cache ou cópia da resposta bruta do serviço;
- manifesto relacionando entrada, saída e contagens;
- política documentada de novas tentativas e tratamento de respostas
  diferentes entre tentativas.

## 10. Limitações do validador atual

`validate_conllu_file()` verifica número de blocos, dez colunas, presença de
`sent_id`/`text`, duplicatas e uma raiz em
[`src/UD_pipeline.py`](../src/UD_pipeline.py#L375). Ele não verifica:

- igualdade entre o texto de entrada e a concatenação dos blocos produzidos;
- reconstrução de `# text` a partir de `FORM` e `SpaceAfter=No`;
- sequência e validade completa dos IDs de tokens;
- validade e alcance de todos os `HEAD`;
- ciclos na árvore de dependências;
- consistência entre `HEAD=0` e `DEPREL=root` em todos os tokens;
- validade de intervalos multiword token;
- conformidade de `UPOS`, `FEATS`, `DEPREL`, `DEPS` e `MISC` com UD;
- preservação das fronteiras de enunciado e alternativas;
- presença de todas as questões e campos da fonte;
- tokens suspeitos com pontuação ou Markdown;
- perda causada pelo filtro de tamanho mínimo.

Por isso, todos os arquivos passaram na validação interna mesmo contendo as
perdas e fusões descritas neste relatório.

## 11. Verificações que passaram

Na auditoria local, os 13 arquivos canônicos e os três arquivos com `E`
apresentaram:

- dez colunas em todas as linhas de tokens;
- `sent_id` presentes e sem duplicatas;
- exatamente uma raiz por bloco;
- cobertura das questões 1–100 de cada ano;
- 100 marcadores `# newdoc` por arquivo;
- cabeçalho com o modelo `portuguese-porttinari-ud-2.17-251125`;
- código de `src/UD_pipeline.py` e `src/adicionar_letra_E.py` sintaticamente
  válido;
- execução bem-sucedida de `python3 src/UD_pipeline.py --help`.

Essas verificações não anulam os erros textuais e metodológicos encontrados.

## 12. Plano recomendado de correção

### Prioridade 0 — decisões metodológicas

Antes de regenerar os dados, registrar decisões explícitas sobre:

1. inclusão ou exclusão das questões 101–110 de 2011–2015;
2. unidade de análise: enunciado, alternativa, combinação
   `enunciado + alternativa` ou documento completo;
3. representação de listas, tabelas, referências, imagens e marcação tipográfica;
4. preservação ou normalização de símbolos, subscritos e ordinal;
5. inclusão de marcadores curtos como `I.`, `II.` e `12. ed.`.

### Prioridade 1 — corrigir fontes e pipeline

1. Corrigir as duas alternativas `E` divergentes dos PDFs.
2. Substituir o alinhamento por `zip()` por junção explícita por ano e número.
3. Preservar fronteiras estruturais antes de enviar texto ao UDPipe.
4. Remover o filtro por comprimento ou substituí-lo por regra documentada que
   não descarte conteúdo válido.
5. Separar limpeza de Markdown de preservação de metadados.
6. Reativar validação TLS.
7. Fazer `--skip-udpipe` realmente evitar qualquer chamada remota.
8. Permitir subconjuntos em `--years` ou remover a opção enganosa.
9. Definir um diretório de staging e uma etapa explícita de promoção ao corpus
   canônico.

### Prioridade 2 — validação e regeneração

1. Adicionar testes unitários com questões que contenham `E`, tabelas, imagens,
   listas romanas e referências curtas.
2. Comparar automaticamente texto de entrada e texto reconstruído do CoNLL-U.
3. Usar o validador oficial de Universal Dependencies, além das regras locais.
4. Regenerar todos os anos com o mesmo modelo e parâmetros.
5. Não sobrescrever `data/conllu/` durante a geração; produzir uma versão
   candidata.
6. Auditar a versão candidata e somente então promovê-la ao corpus canônico.

Uma nova execução do UDPipe é uma chamada externa e deve ser autorizada
explicitamente. Os arquivos atuais não devem ser corrigidos manualmente, pois
isso quebraria a rastreabilidade entre texto, tokens, lemas e dependências.

## 13. Critérios de aceite para um corpus corrigido

Um novo corpus deve ser considerado aceitável somente quando:

- a quantidade de questões por ano corresponder à decisão metodológica
  documentada;
- 2011–2013 tiverem `A`–`E` e os demais anos tiverem o esquema confirmado nos
  PDFs;
- nenhuma alternativa for perdida ou associada à questão errada;
- o texto reconstruído dos blocos for equivalente à entrada documentada;
- nenhum marcador legítimo for descartado por tamanho;
- fronteiras de campos forem preservadas de acordo com a unidade de análise;
- não houver Markdown residual, salvo quando sua preservação for intencional e
  documentada;
- imagens e tabelas tiverem metadados rastreáveis;
- os arquivos passarem no validador oficial UD e nas validações locais
  ampliadas;
- uma amostra estratificada for revisada manualmente quanto a tokenização,
  lema, POS e dependências;
- entradas, parâmetros, modelo, commit e hashes forem registrados em um
  manifesto de geração.
