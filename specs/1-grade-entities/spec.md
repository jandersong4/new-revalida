# Avaliação de Prioridade de Entidades Médicas com LLMs

## 1. Visão geral

Esta especificação descreve uma etapa experimental do projeto destinada a
avaliar a capacidade de Large Language Models (LLMs) de atribuir níveis de
prioridade a entidades médicas presentes em questões do Revalida.

O experimento reproduzirá, com LLMs, a tarefa anteriormente executada por
avaliadores humanos da área médica. Para cada entidade, o modelo deverá indicar
quão importante ela é para responder à questão. As classificações dos modelos
serão registradas de forma rastreável para comparação posterior com as
avaliações humanas.

A implementação inicial utilizará o alias `gpt-4.1`. O identificador do modelo
deverá ser definido em uma única variável de configuração, permitindo testar
outros modelos da OpenAI sem alterar a lógica do experimento, o corpus ou o
significado da tarefa. O suporte a outros provedores, como Gemini, não faz parte
desta versão.

## 2. Fontes de dados

### Atualização metodológica aprovada

A alternativa E é opcional: todos os CSVs devem conter A-D, e E somente será
enviada quando existir e estiver preenchida. Para identificar inequivocamente a
ocorrência anotada, `UD_token_IDs` será usado localmente para inserir
`<entidade>...</entidade>` ao redor da menção exata em todos os contextos. Os
IDs de tokens não são enviados ao modelo.

### 2.1. Questões do Revalida

Os arquivos CSV de `data/csv-questions/` contêm o texto estruturado das
questões. Eles fornecem:

- o `question_id`;
- o enunciado completo;
- as alternativas, que podem variar de A-D a A-E;
- e os demais metadados da questão.

Os CSVs deverão ser concatenados em memória para permitir a recuperação da
questão correspondente a cada planilha. O relacionamento será realizado pelo
`question_id`, no formato `revalida_<ano>_<numero_da_questao>`.

### 2.2. Planilhas de entidades

As planilhas estão atualmente armazenadas no arquivo compactado localizado em
`data/entities_by_question/`. O sistema deverá ler esse arquivo diretamente,
sem extrair ou duplicar as planilhas no repositório. Cada subpasta de questão
segue o padrão:

`<ano>_<numero_da_questao>`

Cada subpasta pode conter:

- uma planilha-base cujo nome começa com `revalida`;
- planilhas preenchidas pelos avaliadores humanos;
- e um template de anotação não preenchido.

A planilha-base será a fonte das entidades avaliadas pelo modelo e também o
modelo estrutural da planilha de resultado.

### 2.3. Sentenças em CoNLL-U

Os arquivos `data/conllu/Frases_prova_<ano>.conllu` serão utilizados para
recuperar a sentença de cada entidade. O relacionamento será feito a partir de
`Question_ID` e `Sentence_ID` da planilha-base.

Esses identificadores serão utilizados para recuperar o contexto textual da
menção. `UD_token_IDs` será usado localmente para localizar a ocorrência exata,
mas não será enviado diretamente ao modelo.

## 3. Delimitação do corpus

Serão incluídas somente as subpastas que contenham exatamente sete arquivos
`.xlsx`. Esse critério representa operacionalmente as questões destinadas a
cinco avaliadores humanos, além da planilha-base e do template de anotação.

O critério de inclusão considera exclusivamente a quantidade de arquivos. O
preenchimento das planilhas humanas não será validado para decidir se uma
questão participa da avaliação por LLM.

Na versão atualmente inspecionada dos dados, esse filtro seleciona 13 questões:

- `2014_10`;
- `2014_79`;
- `2015_17`;
- `2015_64`;
- `2016_62`;
- `2020_46`;
- `2021_87`;
- `2022_29`;
- `2023_39`;
- `2024_39`;
- `2025_65`;
- `2025_69`;
- `2025_84`.

Em cada pasta selecionada deverá existir exatamente uma planilha-base cujo nome
comece com `revalida`, desconsiderando diferenças entre letras maiúsculas e
minúsculas. A ausência ou duplicidade dessa planilha deverá ser tratada como
erro de entrada.

## 4. Estrutura das planilhas

As planilhas inspecionadas possuem quatro abas:

- `Validate_Entities`;
- `Config_Lists`;
- `Mention_Counts`;
- `Questions_Separated`.

A aba `Validate_Entities` contém uma linha por entidade e utiliza os seguintes
campos principais:

- `Mention_ID`: identificador da entidade;
- `Question_ID`: identificador da questão;
- `Sentence_ID`: identificador da sentença;
- `Source_section`: parte da questão em que a entidade ocorre;
- `Entity_type`: tipo semântico associado à entidade;
- `Preannotated_mention`: texto da entidade pré-anotada;
- `UD_token_IDs`: identificadores dos tokens da entidade;
- `Head_token_ID`: identificador do token principal;
- `Validate_entity`: validação humana da entidade;
- `Corrected_entity_type`: tipo corrigido pelo avaliador humano;
- `Corrected_mention`: menção corrigida pelo avaliador humano;
- `Priority`: prioridade atribuída pelo avaliador ou pelo modelo;
- `model_justification`: justificativa textual da prioridade atribuída pelo modelo;
- `Notes`: observações da anotação.

Algumas planilhas também possuem `Suggested_priority`. Essa coluna não faz parte
da entrada do modelo e não deverá permanecer nas planilhas de resultado, para
evitar vazamento de uma classificação preexistente.

## 5. Tarefa de classificação

Para cada questão selecionada, o modelo receberá:

- o enunciado completo;
- todas as alternativas disponíveis, de A-D ou de A-E;
- e um array JSON com todas as entidades da planilha-base.

O gabarito presente na coluna `correct_option` dos CSVs não deverá ser enviado
ao modelo.

Cada entidade enviada ao modelo conterá exclusivamente:

- `Mention_ID`;
- `Preannotated_mention`;
- `context`.

O campo `context` conterá a sentença completa em que a entidade ocorre, com a
ocorrência-alvo marcada por `<entidade>...</entidade>`. Por exemplo:

```json
{
  "Mention_ID": "revalida_2014_79_E001",
  "Preannotated_mention": "paciente",
  "context": "Uma <entidade>paciente</entidade> secundigesta, com idade gestacional de 30 semanas..."
}
```

Entidades repetidas continuarão como registros independentes. A ordem das
entidades deverá ser a mesma da aba `Validate_Entities`; a associação entre a
menção e seus tokens deve ser única, mesmo quando a mesma superfície ocorrer
mais de uma vez na sentença.

O texto da sentença deverá ser preservado como registrado no CoNLL-U, sem
normalização fora das tags. A preparação deverá ser interrompida se a sentença
ou a associação entre `UD_token_IDs` e uma ocorrência literal forem ambíguas.

Não serão enviados ao modelo:

- `Entity_type`;
- `Source_section`;
- `Sentence_ID`;
- `UD_token_IDs`;
- `Suggested_priority`;
- `Validate_entity`;
- `Corrected_entity_type`;
- `Corrected_mention`;
- prioridades humanas;
- ou as demais colunas da planilha.

Todas as entidades da planilha-base deverão ser avaliadas. As validações e
correções feitas posteriormente pelos avaliadores humanos não serão utilizadas
para filtrar ou modificar as entidades apresentadas ao modelo.

## 6. Escala de prioridade

A prioridade será sempre um número inteiro de 1 a 5. Valores fora desse
intervalo serão inválidos.

A instrução central da tarefa será:

> Sua avaliação final de prioridade (1 a 5, sendo 5 = essencial para responder
> à questão). Preencha sempre.

O valor 5 representa o maior grau de importância: uma entidade essencial para
responder à questão. A ordem da escala é crescente, de modo que valores maiores
representam maior importância para a resolução da questão.

Não será utilizada prioridade 0. Nenhuma transformação, agrupamento ou
normalização dos valores de 1 a 5 faz parte desta etapa.

## 7. Prompt e resposta do modelo

O prompt será escrito integralmente em português, mantido em
`notebooks/grade_entities/prompt.md` e preenchido dinamicamente para cada
questão. Ele deverá atribuir ao modelo a persona de um especialista médico. O
prompt não utilizará exemplos de classificações anteriores.

O modelo deverá atribuir uma prioridade a cada entidade recebida. A resposta
deverá conter somente JSON, sem explicações, comentários ou texto adicional, no
seguinte formato:

```json
{
  "question_id": "revalida_2014_10",
  "entities": [
    {
      "Mention_ID": "revalida_2014_10_E001",
      "Priority": 5,
      "justification": "A entidade descreve um achado essencial para distinguir a hipótese diagnóstica."
    }
  ]
}
```

A API deverá utilizar Structured Outputs com JSON Schema para restringir a
resposta a esse contrato. O schema deverá exigir:

- `question_id` como string;
- `entities` como array;
- `Mention_ID` como string;
- `Priority` como número inteiro entre 1 e 5;
- `justification` como string não vazia para cada prioridade;
- e ausência de propriedades adicionais.

Após a resposta, a aplicação também deverá verificar a correspondência exata
entre o `question_id` e os `Mention_ID` enviados e retornados.

Uma resposta inválida não deverá produzir planilha. A resposta bruta e o motivo
da invalidação deverão ser preservados em `invalid_responses.jsonl`. A questão
afetada poderá ser reenviada separadamente, sem repetir as questões válidas.

## 8. Execução inicial

A execução inicial será feita em um notebook Python com as seguintes condições:

- variável de configuração `MODEL_ID = "gpt-4.1"`;
- temperatura 0;
- limite máximo de 10.000 tokens de saída por requisição;
- coleta de log probabilities desativada;
- uma requisição por questão;
- envio das 13 requisições por batch;
- reutilização da infraestrutura disponível em `src/llm_calls.py`;
- e armazenamento da resposta associada ao `question_id` correspondente.

O notebook será organizado em células separadas e retomáveis para:

1. preparar e submeter o batch;
2. consultar seu status;
3. recuperar e validar as respostas;
4. gerar as planilhas.

O notebook não deverá permanecer bloqueado aguardando automaticamente a
conclusão do batch. O ID retornado na submissão deverá ser atribuído à variável
`BATCH_ID`, que será usada pelas células posteriores para consultar e recuperar
o batch sem criar um arquivo administrativo.

A implementação será organizada em:

- `src/grade_entities.py`, com a lógica reutilizável e testável;
- `notebooks/grade_entities/grade_entities.ipynb`, com a orquestração do
  experimento;
- `notebooks/grade_entities/prompt.md`, com o template do prompt.

Nenhuma chamada paga ou submissão real deverá ser realizada durante o
desenvolvimento ou os testes sem autorização explícita do usuário.

## 9. Planilhas de resultado

Deverá ser produzida uma planilha para cada combinação de questão e modelo.

A planilha-base deverá ser copiada integralmente, preservando suas quatro abas,
formatação, valores e estrutura. Na cópia:

- a coluna `Priority` da aba `Validate_Entities` será preenchida com os valores
  atribuídos pelo modelo;
- a coluna `model_justification` será preenchida com a justificativa retornada
  pelo modelo, imediatamente após `Priority`;
- a coluna `Suggested_priority`, quando presente, será removida;
- as demais informações originais serão preservadas.

Os resultados serão armazenados em:

`data/entities_by_question/llm_results/<model_id>/`

O nome de cada planilha seguirá o padrão:

`<ano>_<numero_da_questao>_<model_id>.xlsx`

O valor de `<model_id>` será obtido da mesma variável de configuração utilizada
na chamada à API. A execução inicial utilizará `gpt-4.1` tanto no diretório
quanto no nome dos arquivos.

O `batch_input.jsonl` deverá ser preservado no diretório do modelo como artefato
da execução. Quando houver respostas inválidas, também deverá ser criado
`invalid_responses.jsonl`. Não serão mantidos `batch_output.jsonl`, manifest,
cópia separada dos prompts renderizados ou arquivo com informações
administrativas do batch.

Antes de iniciar uma execução, o sistema deverá verificar se o diretório do
modelo já contém `batch_input.jsonl` ou planilhas de resultado. Nesse caso, a
execução deverá ser interrompida com uma mensagem clara, sem sobrescrever os
artefatos existentes.

Uma nova tentativa para questões inválidas deverá usar uma subpasta numerada:

`data/entities_by_question/llm_results/<model_id>/retries/retry_<numero>/`

Cada tentativa preservará seu próprio `batch_input.jsonl` e conterá somente as
questões inválidas da execução anterior. As planilhas recuperadas com sucesso
serão adicionadas ao diretório principal do modelo. Se a planilha correspondente
já existir, a escrita deverá ser interrompida em vez de sobrescrevê-la.

## 10. Resultado esperado

Ao final desta etapa deverá existir uma estrutura reproduzível capaz de:

- selecionar o corpus definido nesta especificação;
- construir uma avaliação independente para cada questão;
- executar as avaliações em batch com um LLM;
- validar e relacionar as prioridades retornadas às entidades originais;
- e gerar planilhas compatíveis com as utilizadas nas avaliações humanas.

As métricas de concordância, o tratamento analítico de avaliações humanas
incompletas e a comparação estatística entre humanos e modelos não fazem parte
desta etapa e deverão ser definidos em uma especificação posterior.
