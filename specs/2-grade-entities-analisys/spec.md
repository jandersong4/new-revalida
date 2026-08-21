# Especificação — Análise das Prioridades de Entidades por Humanos e LLMs

## 1. Objetivo

Esta especificação define a preparação dos dados e quatro análises descritivas
das prioridades atribuídas a entidades médicas de questões do Revalida:

1. heatmaps das avaliações;
2. Mean Absolute Error (MAE);
3. correlação de Spearman;
4. Krippendorff's Alpha ordinal.

As análises compararão cinco anotadores humanos com todos os modelos de
linguagem que possuírem resultados completos para o corpus elegível. Cada
prioridade pertence à escala ordinal de 1 a 5, na qual valores maiores indicam
maior importância da entidade para responder à questão.

Esta etapa é exclusivamente descritiva. Não serão calculados intervalos de
confiança, bootstrap, testes de hipótese ou significância estatística.

## 2. Escopo

### 2.1. Incluído

- descoberta dinâmica de questões com cinco anotadores humanos elegíveis;
- anonimização dos nomes humanos nos dados analíticos e nas apresentações;
- descoberta dinâmica de modelos com resultados completos;
- consolidação das prioridades por `Mention_ID`;
- cálculo da média humana por entidade;
- cálculo do consenso médio dos LLMs para comparação descritiva;
- quatro notebooks, um por análise;
- tabelas e gráficos exibidos nos próprios notebooks;
- uma rotina reutilizável em `scripts/` para preparar os dados comuns.

### 2.2. Fora do escopo

- implementação dos notebooks, scripts ou cálculos durante a elaboração desta
  especificação;
- concordância exata e concordância com tolerância de ±1;
- bias médio, taxas de superestimação ou taxas de subestimação;
- baseline humano leave-one-out;
- comparação de Krippendorff's Alpha de um LLM individual com os humanos;
- uso do consenso dos LLMs como entrada das métricas;
- inferência estatística;
- salvamento de gráficos, tabelas ou datasets analíticos derivados;
- alteração das planilhas humanas, das planilhas dos modelos ou dos dados
  originais.

## 3. Fontes de dados

### 3.1. Anotações humanas

As planilhas humanas estão no arquivo ZIP localizado em
`data/entities_by_question/`. Elas devem ser lidas sem alterar o arquivo
compactado ou os documentos nele contidos.

A aba analítica é `Validate_Entities`. Os campos mínimos são:

- `Mention_ID`;
- `Question_ID`;
- `Preannotated_mention`;
- `Priority`.

`Mention_ID` é a chave estável da entidade. `Preannotated_mention` é o texto
canônico usado nos rótulos e nas tabelas. Os campos `Validate_entity`,
`Corrected_entity_type`, `Corrected_mention` e `Notes` não alteram a inclusão da
entidade nem o cálculo das métricas.

### 3.2. Resultados dos LLMs

As planilhas dos modelos estão em:

```text
data/entities_by_question/llm_results/<model_id>/
```

Cada planilha deve usar a aba `Validate_Entities` e conter, no mínimo:

- `Mention_ID`;
- `Question_ID`;
- `Preannotated_mention`;
- `Priority`.

O nome do diretório será o identificador real exibido para o modelo. Não serão
usados rótulos artificiais como `LLM1`, `LLM2` ou `LLM3`.

### 3.3. Planilha-base

Uma planilha cujo nome começa com `revalida_` pode ser utilizada somente para
recuperar e validar a estrutura canônica das entidades. Ela nunca conta como
arquivo de anotador humano.

## 4. Identificação e anonimização dos humanos

### 4.1. Extração do nome

Para cada arquivo `.xlsx` candidato:

1. considerar apenas o nome do arquivo, sem o caminho;
2. remover a extensão;
3. remover espaços nas extremidades;
4. extrair o texto após o último `_`;
5. remover novamente espaços nas extremidades;
6. comparar o resultado de forma exata com a lista de nomes reconhecidos.

Devem ser ignorados como arquivos humanos:

- arquivos cujo nome começa com `revalida_`, sem distinção entre maiúsculas e
  minúsculas;
- arquivos cujo último componente nominal seja `revalida`;
- arquivos sem um nome reconhecido após o último `_`;
- templates como `InsiraNome` ou `seunome`;
- variações não reconhecidas, como `Martina3`;
- qualquer arquivo que não corresponda exatamente a um dos cinco humanos após
  a remoção de espaços.

Por essa regra, `2025_84_Martina .xlsx` corresponde a Martina.

### 4.2. Mapeamento interno da anonimização

O mapeamento aprovado é:

| Código | Nome real |
| ------ | --------- |
| H1     | Alexandre |
| H2     | Arthur    |
| H3     | Helena    |
| H4     | Laura     |
| H5     | Martina   |

Os notebooks, tabelas analíticas e gráficos devem usar apenas `H1` a `H5`.
Este arquivo preserva o mapeamento para garantir rastreabilidade interna.

## 5. Delimitação dinâmica do corpus

### 5.1. Questão elegível

Uma questão é elegível quando satisfaz cumulativamente:

1. possui exatamente um arquivo reconhecido para cada um de H1, H2, H3, H4 e
   H5;
2. os cinco arquivos possuem a aba `Validate_Entities` e os campos obrigatórios;
3. os cinco arquivos representam o mesmo conjunto de `Mention_ID` da questão;
4. cada um dos cinco humanos possui pelo menos uma prioridade válida na questão.

Um arquivo humano totalmente sem prioridades válidas não conta como anotação
concluída. A questão deve ser ignorada integralmente nesse caso, mesmo que o
arquivo esteja presente. Duplicidade ou ambiguidade de arquivo para um humano
também torna a questão inelegível; o sistema futuro não poderá escolher um
arquivo silenciosamente.

A seleção não deve ser limitada a uma lista fixa de questões. Questões futuras
que cumprirem os mesmos critérios devem ser incluídas automaticamente.

### 5.2. Entidades incluídas

Todas as entidades da questão elegível são mantidas, inclusive quando algum
humano registrou `Validate_entity` como `No`, `Edit` ou não preencheu esse campo.

O texto usado é sempre `Preannotated_mention`. Correções propostas pelos
anotadores não modificam a chave, o rótulo ou a prioridade analisada.

Superfícies textuais repetidas permanecem como unidades independentes. A chave
analítica é:

```text
(question_id, Mention_ID)
```

Para evitar rótulos visuais ambíguos, o heatmap deve mostrar a menção juntamente
com um identificador derivado de `Mention_ID`, sem modificar o texto original de
`Preannotated_mention`.

### 5.3. Modelo elegível

Um modelo é elegível somente quando:

1. possui uma planilha de resultado para todas as questões humanas elegíveis;
2. cada planilha contém exatamente os `Mention_ID` esperados para a questão;
3. cada entidade possui uma única prioridade válida do modelo;
4. não existem questões esperadas ausentes, duplicadas ou adicionais de forma
   ambígua.

Um modelo incompleto é ignorado integralmente. Não serão calculados resultados
parciais para apenas algumas questões. A regra vale para qualquer modelo futuro,
sem lista fixa de identificadores.

Na versão atualmente inspecionada, `gpt-4.1` e `gpt-4.1-mini` possuem planilhas
para as questões do experimento. `gpt-5.6-sol` só poderá participar quando
possuir todas as planilhas exigidas pelo corpus elegível no momento da análise.

## 6. Validação e valores ausentes

### 6.1. Escala

Uma prioridade não ausente deve ser um inteiro entre 1 e 5. Valores booleanos,
textuais, fracionários ou fora do intervalo são erros de entrada, tanto para
humanos quanto para modelos.

Valores humanos ausentes permanecem como `NaN`/`null`. Não haverá imputação por
zero, média, mediana ou qualquer outro valor.

### 6.2. Média humana

Para cada entidade $i$, a referência principal é a média das prioridades
humanas disponíveis:

\[
H_i = \frac{1}{n_i}\sum_{h \in A_i} H_{h,i}
\]

onde $A_i$ é o conjunto de humanos com prioridade válida para a entidade e
$n_i = |A_i|$.

Não existe quantidade mínima de humanos por entidade. A média é calculada com
todos os valores disponíveis e preserva valores fracionários. Se os cinco
valores estiverem ausentes, `human_mean` será `NaN`.

Não se calcula mediana humana, não se arredonda a média e não se aplica regra de
desempate.

### 6.3. Consenso dos LLMs

Para cada entidade, `llm_consensus` é a média das prioridades de todos os
modelos elegíveis:

\[
L_i = \frac{1}{K}\sum_{k=1}^{K} L_{k,i}
\]

Valores fracionários são preservados. O consenso aparece no heatmap e em tabela
descritiva ao lado de `human_mean`, mas não participa do MAE, de Spearman ou de
Krippendorff's Alpha como avaliador adicional.

### 6.4. Exclusão específica por comparação

Para MAE e Spearman, uma entidade sem `human_mean` ou sem a prioridade do modelo
é removida somente da comparação afetada. Cada resultado deve informar o número
efetivo de entidades utilizadas.

Como um modelo elegível deve possuir prioridades válidas para todas as entidades
das questões elegíveis, ausências do lado do modelo devem normalmente impedir a
elegibilidade do modelo, e não reduzir silenciosamente o corpus.

## 7. Estrutura analítica comum

A rotina comum deve produzir em memória uma linha por
`(question_id, Mention_ID)`, preservando a ordem canônica das entidades.

Campos mínimos:

| Campo                  | Descrição                                       |
| ---------------------- | ----------------------------------------------- |
| `question_id`          | Identificador da questão                        |
| `Mention_ID`           | Identificador único da entidade                 |
| `Preannotated_mention` | Texto canônico da menção                        |
| `entity_order`         | Ordem original da entidade na planilha-base     |
| `H1` ... `H5`          | Prioridades humanas anonimizadas                |
| `<model_id>`           | Uma coluna por modelo elegível                  |
| `human_mean`           | Média dos valores humanos disponíveis           |
| `human_n`              | Número de prioridades humanas usadas na média   |
| `llm_consensus`        | Média dos modelos elegíveis                     |

A rotina também deve disponibilizar metadados de auditoria:

- questões elegíveis e ignoradas;
- motivo de cada exclusão;
- arquivos associados a cada humano anonimizado;
- modelos elegíveis e ignorados;
- contagem de entidades por questão;
- contagem de valores ausentes por avaliador;
- contagem de pares usados em cada métrica.

Nenhum dataset consolidado deve ser salvo automaticamente. Os notebooks
consomem a estrutura em memória produzida pela rotina compartilhada.

## 8. Regras de agregação

Para MAE e Spearman devem existir dois níveis de resumo:

1. **por questão**, calculado separadamente dentro de cada questão;
2. **agrupado por entidades**, calculado reunindo os pares válidos de todas as
   questões.

O resultado principal deve dar o mesmo peso a cada questão. Portanto, o resumo
principal de cada modelo é a média aritmética dos resultados válidos obtidos por
questão, denominada resumo macro por questão.

O resultado agrupado por entidades é complementar, pois atribui maior peso a
questões que contêm mais entidades. Os dois resultados devem ser identificados
inequivocamente e nunca apresentados como equivalentes.

Krippendorff's Alpha é uma exceção: seu resultado global, calculado sobre todas
as unidades elegíveis, é o principal; os valores por questão são exploratórios.

## 9. Análise 1 — Heatmaps

### 9.1. Pergunta-alvo

O notebook deve começar com um título Markdown que expresse:

> Como as prioridades atribuídas às entidades variam entre os cinco humanos, os
> modelos e o consenso médio dos LLMs em cada questão?

### 9.2. Unidade e conteúdo

Deve ser exibido um heatmap por questão elegível, com:

- uma linha por `Mention_ID`;
- rótulo da linha formado por `Preannotated_mention` e identificador suficiente
  para distinguir menções repetidas;
- colunas humanas na ordem H1, H2, H3, H4 e H5;
- colunas dos modelos com seus identificadores reais;
- uma coluna final `LLM_CONSENSUS` contendo `llm_consensus`.

Deve existir separação visual entre humanos, modelos individuais e consenso dos
LLMs.

### 9.3. Ordenação

As entidades devem ser ordenadas por:

1. `human_mean` em ordem decrescente;
2. `entity_order` em ordem crescente como desempate determinístico.

Entidades sem `human_mean` aparecem ao final, preservando `entity_order` entre
elas.

### 9.4. Escala visual

- escala de cores sequencial e consistente entre todas as questões;
- limites fixos de 1 a 5;
- valores numéricos dentro das células;
- prioridades brutas mostradas como inteiros;
- `LLM_CONSENSUS` mostrado sem arredondamento que altere o valor analítico;
- valores ausentes identificados visualmente como ausentes, e não como zero.

### 9.5. Tabela descritiva

O notebook deve exibir também uma tabela por entidade contendo ao menos:

- `question_id`;
- `Mention_ID`;
- `Preannotated_mention`;
- `human_mean`;
- `human_n`;
- `llm_consensus`.

Essa tabela é apenas comparativa. Não deve criar uma nova métrica baseada na
diferença entre os dois consensos.

## 10. Análise 2 — Mean Absolute Error

### 10.1. Pergunta-alvo

O notebook deve começar com um título Markdown que expresse:

> Em média, quantos pontos da escala separam a prioridade de cada modelo da
> média humana?

### 10.2. Erro por entidade

Para cada modelo elegível $M$ e entidade válida $i$:

\[
AE_{M,i} = |M_i - H_i|
\]

onde $H_i$ é `human_mean`. O valor pode ser fracionário porque a referência
humana pode ser fracionária.

### 10.3. MAE por questão

Para cada questão $q$:

\[
MAE_{M,q} = \frac{1}{N_{M,q}}\sum_{i \in q}|M_i-H_i|
\]

Cada linha do resultado deve conter:

| Campo         | Descrição                                  |
| ------------- | ------------------------------------------ |
| `question_id` | Questão analisada                          |
| `model_id`    | Identificador real do modelo               |
| `n_entities`  | Quantidade de pares válidos                |
| `mae`         | Erro absoluto médio                        |
| `status`      | `ok` ou motivo de resultado não calculável |

### 10.4. Resumos

Para cada modelo:

- **principal:** média aritmética dos MAEs válidos das questões;
- **complementar:** MAE agrupado sobre todas as entidades válidas;
- informar número de questões válidas e número de pares usados;
- não calcular MAE para `LLM_CONSENSUS`.

### 10.5. Apresentação

O notebook deve exibir:

- tabela de MAE por questão;
- tabela com o resumo macro principal e o resultado agrupado complementar;
- gráfico comparando o resumo macro dos modelos;
- dot plot do MAE por questão e por modelo.

Os eixos de MAE devem começar em zero.

## 11. Análise 3 — Correlação de Spearman

### 11.1. Pergunta-alvo

O notebook deve começar com um título Markdown que expresse:

> Os modelos preservam, dentro de cada questão, a ordenação relativa de
> importância indicada pela média dos cinco humanos?

### 11.2. Referência humana

Neste cálculo, `HUMAN_CONSENSUS` significa exclusivamente `human_mean`, isto é,
a média das prioridades humanas disponíveis para cada entidade. Não representa
leave-one-out, mediana ou um sexto avaliador.

### 11.3. Spearman por questão

Para cada modelo $M$ e questão $q$:

\[
\rho_{M,q} = Spearman(H_q, M_q)
\]

onde os vetores contêm apenas entidades com os dois valores disponíveis.

O cálculo deve usar uma implementação estatística consolidada que trate empates
com ranks médios. Não deve haver implementação manual do ranqueamento.

### 11.4. Casos não calculáveis

Se houver pares insuficientes ou se um dos vetores for constante:

- `spearman` deve ser `NaN`;
- `status` deve registrar `insufficient_pairs` ou `constant_input`;
- o valor não pode ser substituído por zero;
- a questão não participa do resumo macro daquele modelo.

### 11.5. Resumos

Para cada modelo:

- **principal:** média aritmética dos valores válidos de Spearman obtidos por
  questão;
- **complementar:** Spearman agrupado sobre todas as entidades válidas;
- apresentar também mediana, mínimo, máximo, quantidade de questões válidas e
  quantidade de pares como estatísticas descritivas;
- não calcular Spearman para `LLM_CONSENSUS`.

### 11.6. Apresentação

O notebook deve exibir:

- tabela por questão e modelo;
- tabela dos resumos;
- dot plot por questão, com eixo Y fixo de -1 a 1 e linha em zero;
- gráfico da distribuição dos valores por questão, mantendo o resumo principal
  claramente identificado.

## 12. Análise 4 — Krippendorff's Alpha ordinal

### 12.1. Pergunta-alvo

O notebook deve começar com um título Markdown que expresse:

> Qual é a concordância ordinal interna dos humanos, dos LLMs e do conjunto de
> todos os avaliadores?

### 12.2. Nível de mensuração

Deve ser calculado Krippendorff's Alpha com nível de mensuração ordinal,
respeitando a ordem:

\[
1 < 2 < 3 < 4 < 5
\]

Alpha nominal não pode substituir o resultado principal. A implementação futura
deve registrar a biblioteca e a versão utilizadas.

### 12.3. Matrizes de avaliadores

Devem ser calculados somente estes três grupos:

1. **Humans:** H1, H2, H3, H4 e H5;
2. **LLMs:** todos os modelos elegíveis, sem `LLM_CONSENSUS`;
3. **Humans + LLMs:** H1 a H5 e todos os modelos elegíveis.

Não serão calculados alphas de um modelo individual com os humanos nem alphas
entre um modelo e cada humano.

Cada coluna de item corresponde a uma unidade
`(question_id, Mention_ID)`. As prioridades brutas inteiras são usadas; médias
humanas e `llm_consensus` não entram nas matrizes.

### 12.4. Valores ausentes

Os valores humanos ausentes devem ser passados como ausentes para o tratamento
nativo da implementação de Krippendorff's Alpha. Não haverá imputação nem
exclusão completa de uma unidade apenas porque um humano não a avaliou.

Se um grupo não possuir avaliadores ou variabilidade suficiente para o cálculo,
o resultado será `NaN` e o motivo será registrado em `status`.

### 12.5. Resultado global principal

O alpha global deve ser calculado sobre todas as entidades das questões
elegíveis e é o resultado principal.

Tabela mínima:

| group         | n_raters | n_units | missing_values | alpha_ordinal | status |
| ------------- | --------: | ------: | -------------: | ------------: | ------ |
| Humans        |         5 |     ... |            ... |           ... | ...    |
| LLMs          |       ... |     ... |            ... |           ... | ...    |
| Humans + LLMs |       ... |     ... |            ... |           ... | ...    |

### 12.6. Resultado exploratório por questão

Os mesmos três grupos devem ser calculados separadamente para cada questão. Os
resultados são exploratórios, pois questões com poucas entidades ou baixa
variabilidade podem produzir valores instáveis ou não calculáveis.

### 12.7. Apresentação

O notebook deve exibir:

- tabela global dos três grupos;
- gráfico de barras dos alphas globais, com linha em zero e sem truncar valores
  negativos;
- tabela exploratória por questão;
- dot plot exploratório por questão e grupo.

## 13. Notebooks futuros

Os notebooks serão criados futuramente em `notebooks/grade_entities/`:

```text
01_heatmaps.ipynb
02_mae.ipynb
04_spearman.ipynb
06_krippendorff_alpha.ipynb
```

A numeração preserva os identificadores do rascunho após a remoção das análises
de concordância exata e bias.

Cada notebook deve:

- começar com uma célula Markdown contendo a pergunta-alvo como título;
- explicar brevemente o significado e os limites da análise;
- usar a mesma rotina de preparação dos dados;
- exibir os dados de auditoria relevantes;
- exibir todas as tabelas e gráficos requeridos;
- não salvar tabelas, imagens ou datasets;
- não modificar nenhuma entrada.

## 14. Rotina compartilhada futura

A implementação futura poderá criar um único arquivo reutilizável em `scripts/`
para:

- descobrir e validar arquivos humanos;
- aplicar a anonimização;
- selecionar questões elegíveis;
- descobrir e validar modelos completos;
- alinhar entidades por `Mention_ID`;
- calcular `human_mean`, `human_n` e `llm_consensus`;
- fornecer o dataset e os relatórios de auditoria em memória.

Os cálculos específicos de MAE, Spearman e Krippendorff's Alpha devem permanecer
identificáveis nos respectivos notebooks ou em funções claramente associadas a
cada análise. A rotina comum não deve ocultar regras metodológicas nem persistir
resultados automaticamente.

## 15. Reprodutibilidade e rastreabilidade

A implementação futura deve registrar nos notebooks:

- caminho e identificação do ZIP humano utilizado;
- mapeamento anonimizado H1–H5, sem exibir os nomes reais nos resultados;
- lista de questões elegíveis e ignoradas, com motivos;
- lista de modelos elegíveis e ignorados, com motivos;
- regras de tratamento de ausentes;
- número de entidades e pares por análise;
- versões das bibliotecas estatísticas e de visualização;
- data da execução.

Todos os dados-fonte devem ser tratados como somente leitura.

## 16. Critérios de aceitação da especificação futura

A futura implementação estará de acordo com esta especificação quando:

- incluir dinamicamente apenas questões com cinco humanos efetivamente
  participantes;
- ignorar uma questão quando algum humano possuir arquivo, mas nenhuma
  prioridade válida;
- anonimizar os cinco humanos conforme o mapeamento aprovado;
- incluir apenas modelos completos para todas as questões elegíveis;
- manter todas as entidades independentemente de `Validate_entity`;
- usar `Preannotated_mention` e `Mention_ID` sem incorporar correções humanas;
- usar `human_mean` como única referência humana de MAE e Spearman;
- preservar médias fracionárias e valores ausentes;
- usar `llm_consensus` apenas no heatmap e em tabela comparativa;
- dar o mesmo peso a cada questão no resumo principal de MAE e Spearman;
- tratar o alpha global como principal e o alpha por questão como exploratório;
- calcular somente os três grupos aprovados de Krippendorff's Alpha ordinal;
- exibir os resultados nos quatro notebooks sem salvar artefatos derivados;
- não implementar concordância exata, bias ou leave-one-out.
