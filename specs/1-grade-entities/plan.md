# Plano de Implementação

## Requisitos

### Decisões aprovadas

- A coluna E é opcional nos CSVs; A-D permanecem obrigatórias.
- Todo `context` terá somente a ocorrência-alvo marcada com
  `<entidade>...</entidade>`, localizada localmente com `UD_token_IDs`.

### REQ-001 - Seleção das questões

O sistema deve percorrer diretamente as subpastas de questões presentes no
arquivo compactado de `data/entities_by_question/`, sem extrair ou duplicar seu
conteúdo no repositório.

Uma subpasta será incluída se:

- seu nome seguir o padrão `<ano>_<numero_da_questao>`;
- contiver exatamente sete arquivos `.xlsx`;
- e contiver exatamente um arquivo cujo nome comece com `revalida`, sem
  diferenciação entre letras maiúsculas e minúsculas.

O número de prioridades humanas preenchidas não será utilizado como critério de
inclusão. Com os dados atuais, o filtro deve selecionar 13 questões.

Para cada questão selecionada, o arquivo `revalida*.xlsx` será utilizado como:

- fonte das entidades;
- fonte dos identificadores necessários para relacionar entradas e respostas;
- e modelo estrutural da planilha de saída.

### REQ-002 - Recuperação do texto das questões

O sistema deve concatenar em memória os arquivos CSV de
`data/csv-questions/` e localizar cada questão pelo `question_id` no formato:

`revalida_<ano>_<numero_da_questao>`

Para cada questão deverá ser recuperado:

- o enunciado completo;
- as alternativas A-D;
- e a alternativa E, quando estiver presente.

A coluna `correct_option` não deverá ser incluída no prompt.

A ausência ou duplicidade do `question_id` deverá impedir a preparação daquela
questão e produzir um erro que identifique o registro afetado.

### REQ-003 - Leitura das entidades

As entidades deverão ser lidas da aba `Validate_Entities` da planilha-base.
Todas as linhas dessa aba deverão participar da avaliação, sem filtragem baseada
nas anotações humanas.

Para cada entidade, o prompt receberá exclusivamente:

- `Mention_ID`;
- `Preannotated_mention`;
- `context`.

O campo `context` deverá ser construído a partir dos arquivos
`data/conllu/Frases_prova_<ano>.conllu`. O sistema deverá combinar
`Question_ID`, `Sentence_ID` e `UD_token_IDs` localmente para recuperar a
sentença original e marcar somente a ocorrência-alvo; os IDs não são enviados
ao modelo.

Exemplo:

```json
{
  "Mention_ID": "revalida_2014_79_E001",
  "Preannotated_mention": "paciente",
  "context": "Uma paciente secundigesta, com idade gestacional de 30 semanas..."
}
```

Entidades repetidas deverão permanecer como registros independentes. Como o
corpus atual não contém o mesmo `Preannotated_mention` repetido em um mesmo
`Sentence_ID`, a entidade e a sentença serão suficientes para identificar a
ocorrência. A ordem original da aba `Validate_Entities` deverá ser preservada.

A preparação deverá falhar com uma mensagem clara se a sentença não puder ser
relacionada de forma inequívoca ou se essa premissa sobre repetições deixar de
ser válida. O texto recuperado do CoNLL-U não deverá ser normalizado.

Não deverão ser enviados `Entity_type`, `Source_section`, avaliações humanas,
correções humanas, `Sentence_ID`, `UD_token_IDs`, `Suggested_priority` ou
quaisquer outras colunas da planilha. `Sentence_ID` e `UD_token_IDs` serão
mantidos fora do prompt; somente `Sentence_ID` será utilizado para recuperar
`context`.

### REQ-004 - Construção do prompt

Deve ser criado um prompt em português em
`notebooks/grade_entities/prompt.md`, preenchido dinamicamente para cada
questão. O modelo deverá receber a persona de um especialista médico. Não serão
incluídos exemplos de entidades previamente classificadas.

O prompt deverá receber:

- o `question_id`;
- o enunciado completo;
- as alternativas disponíveis;
- e um array JSON contendo todas as entidades da questão.

O prompt deverá instruir o modelo a atribuir a todas as entidades uma prioridade
inteira de 1 a 5, em ordem crescente de importância. A definição central será:

> Sua avaliação final de prioridade (1 a 5, sendo 5 = essencial para responder
> à questão). Preencha sempre.

A resposta deverá conter somente JSON, sem explicações ou texto adicional, e
seguir este contrato:

```json
{
  "question_id": "revalida_2014_10",
  "entities": [
    {
      "Mention_ID": "revalida_2014_10_E001",
      "Priority": 5,
      "justification": "Justificativa concisa da prioridade."
    }
  ]
}
```

A requisição deverá usar Structured Outputs com JSON Schema. O schema deverá
exigir os campos exibidos no exemplo, restringir `Priority` a números
inteiros de 1 a 5 e rejeitar propriedades adicionais.

### REQ-005 - Execução com GPT-4.1

Deve ser criado um notebook Python responsável pela execução inicial do
experimento.

As avaliações deverão:

- definir o modelo em uma variável central `MODEL_ID`, inicialmente configurada
  como `gpt-4.1`;
- utilizar essa variável em todas as requisições e caminhos dependentes do
  modelo;
- aceitar nesta versão somente modelos disponibilizados pela OpenAI;
- utilizar temperatura 0;
- utilizar `max_tokens=10000`;
- desativar `logprobs`;
- criar uma requisição por questão;
- enviar todas as 13 requisições em um único batch;
- utilizar o prompt definido no `REQ-004`;
- e manter a associação entre cada resposta e seu `question_id`.

A implementação deve reutilizar a infraestrutura existente em
`src/llm_calls.py` quando ela atender aos requisitos definidos, sem executar uma
chamada paga durante o desenvolvimento ou os testes.

O notebook deverá separar o fluxo em células retomáveis para:

1. preparar e submeter o batch;
2. consultar o status do batch sob demanda;
3. recuperar e validar as respostas após a conclusão;
4. gerar as planilhas válidas.

O notebook não deverá aguardar a conclusão em um laço de monitoramento
automático. A célula de submissão deverá exibir o identificador retornado pela
API, e as células posteriores deverão usar uma variável `BATCH_ID` preenchida
com esse valor. Nenhum arquivo administrativo será criado para armazenar o ID.

### REQ-006 - Validação das respostas

Antes da geração das planilhas, cada resposta deverá ser validada para garantir
que:

- seja um JSON válido;
- contenha apenas prioridades inteiras de 1 a 5;
- contenha uma prioridade para todos os `Mention_ID` enviados;
- não contenha IDs desconhecidos ou duplicados;
- e possa ser associada inequivocamente à questão de origem.

Uma resposta inválida não deverá gerar uma planilha. Sua resposta bruta e o
motivo da invalidação deverão ser armazenados em
`invalid_responses.jsonl`. O sistema deverá permitir criar um novo batch apenas
com as questões inválidas, sem reenviar as respostas válidas.

Cada nova tentativa deverá usar uma subpasta numerada no formato:

`data/entities_by_question/llm_results/<model_id>/retries/retry_<numero>/`

Essa subpasta deverá conter seu próprio `batch_input.jsonl`. As planilhas
recuperadas deverão ser adicionadas ao diretório principal do modelo, desde que
não exista uma planilha anterior para a mesma questão.

### REQ-007 - Geração das planilhas de resultado

Para cada questão avaliada deverá ser gerada uma cópia da planilha-base, com as
quatro abas, formatação, valores e estrutura preservados.

Na cópia:

- a coluna `Priority` da aba `Validate_Entities` deverá receber as prioridades
  atribuídas pelo modelo;
- uma coluna `model_justification`, após `Priority`, deverá receber as
  justificativas correspondentes do modelo;
- a coluna `Suggested_priority`, quando presente, deverá ser removida;
- e as demais informações deverão permanecer inalteradas.

Deve ser gerada uma planilha por questão e por modelo, com nome no formato:

`<ano>_<numero_da_questao>_<model_id>.xlsx`

As planilhas e o arquivo `batch_input.jsonl` deverão ser armazenados em:

`data/entities_by_question/llm_results/<model_id>/`

O `<model_id>` deverá ser obtido diretamente de `MODEL_ID`. Na primeira
execução, o diretório será `gpt-4.1`.

Não deverão ser persistidos `batch_output.jsonl`, manifest, cópias separadas dos
prompts renderizados ou arquivo administrativo do batch. O arquivo
`invalid_responses.jsonl` será criado somente se alguma resposta for inválida.

Antes de criar qualquer artefato, o sistema deverá verificar se o diretório do
modelo já contém `batch_input.jsonl` ou planilhas `.xlsx`. Se contiver, deverá
interromper a execução com uma mensagem clara, sem modificar os arquivos
existentes.

## Etapas previstas

1. Implementar a seleção e a validação das 13 pastas de questões.
2. Implementar a concatenação e a indexação dos CSVs por `question_id`.
3. Implementar a leitura das entidades e a construção dos contextos com os
   arquivos CoNLL-U.
4. Criar e versionar o template Markdown do prompt em português.
5. Implementar o contrato JSON Schema e seu validador complementar.
6. Preparar as requisições do batch no notebook.
7. Integrar células separadas de submissão, consulta, recuperação e validação.
8. Gerar as planilhas de resultado preservando a estrutura original.
9. Validar o fluxo localmente com respostas simuladas, sem chamadas pagas.

## Arquivos da implementação

- `src/grade_entities.py`: seleção de dados, construção dos prompts, validação
  das respostas e geração das planilhas;
- `notebooks/grade_entities/grade_entities.ipynb`: configuração e orquestração
  das etapas do experimento;
- `notebooks/grade_entities/prompt.md`: template versionado do prompt em
  português.
