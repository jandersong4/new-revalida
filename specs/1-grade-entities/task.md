# Tasks - Avaliação de Prioridade de Entidades Médicas

Este checklist implementa os requisitos definidos em `spec.md` e `plan.md`.
As tarefas estão ordenadas por dependência e devem ser concluídas sem modificar
os datasets de origem nem realizar chamadas pagas durante o desenvolvimento e
os testes.

## TASK-001 - Preparar a estrutura da implementação

- [ ] Criar `src/grade_entities.py` para concentrar a lógica reutilizável e
  testável do pipeline.
- [ ] Criar o diretório `notebooks/grade_entities/`.
- [ ] Criar `notebooks/grade_entities/grade_entities.ipynb` para orquestrar a
  execução do experimento.
- [ ] Criar `notebooks/grade_entities/prompt.md` para armazenar o template do
  prompt em português.
- [ ] Definir no notebook uma célula de configuração com
  `MODEL_ID = "gpt-4.1"`, `TEMPERATURE = 0`, `MAX_TOKENS = 10000` e
  `BATCH_ID = None`.
- [ ] Centralizar na mesma célula os caminhos do ZIP de entidades, dos CSVs, dos
  arquivos CoNLL-U, do template e do diretório de saída.
- [ ] Obter a chave da OpenAI exclusivamente da variável de ambiente
  `OPENAI_API_KEY`, sem exibi-la ou persistir seu valor.
- [ ] Restringir esta versão a modelos da OpenAI, mantendo `MODEL_ID` facilmente
  alterável para outros modelos do mesmo provedor.

## TASK-002 - Carregar as questões em memória

- [ ] Implementar uma função pública tipada para localizar somente arquivos
  `*.csv` em `data/csv-questions/`, em ordem determinística.
- [ ] Ler cada CSV preservando o texto em português e sem alterar os arquivos de
  origem.
- [ ] Validar a presença das colunas `question_id`, `enunciado`, `A`, `B`,
  `C` e `D`; tratar `E` como opcional em memória.
- [ ] Concatenar os CSVs em um único DataFrame denominado `all_questions`.
- [ ] Manter `all_questions` somente em memória, sem gerar CSV, XLSX ou outro
  artefato intermediário.
- [ ] Criar um índice por `question_id` e rejeitar IDs ausentes, vazios ou
  duplicados.
- [ ] Implementar uma função que recupere exatamente uma questão pelo ID no
  formato `revalida_<ano>_<numero>`.

## TASK-003 - Selecionar as 13 planilhas-base

- [ ] Implementar leitura direta do ZIP em `data/entities_by_question/` com
  `zipfile.ZipFile`, sem extrair seu conteúdo.
- [ ] Tratar como pasta de questão somente diretórios cujo nome corresponda a
  `<ano>_<numero_da_questao>`.
- [ ] Contar somente arquivos `.xlsx` pertencentes diretamente a cada pasta de
  questão.
- [ ] Selecionar exclusivamente as pastas que contenham exatamente sete arquivos
  `.xlsx`.
- [ ] Localizar em cada pasta selecionada exatamente um arquivo cujo nome,
  removidos espaços externos, comece com `revalida`, sem diferenciar
  maiúsculas de minúsculas.
- [ ] Interromper a preparação se uma pasta elegível não possuir planilha-base
  ou possuir mais de uma.
- [ ] Ordenar as questões selecionadas por ano e número para produzir resultados
  determinísticos.
- [ ] Confirmar que os dados atuais selecionam exatamente os 13 IDs documentados
  em `spec.md`.
- [ ] Não inspecionar o preenchimento das planilhas humanas para decidir a
  inclusão de uma questão.

## TASK-004 - Ler e validar as entidades

- [ ] Ler a aba `Validate_Entities` de cada planilha-base diretamente dos bytes
  armazenados no ZIP.
- [ ] Validar a existência das quatro abas `Validate_Entities`,
  `Config_Lists`, `Mention_Counts` e `Questions_Separated`.
- [ ] Validar na aba principal as colunas `Mention_ID`, `Question_ID`,
  `Sentence_ID`, `Preannotated_mention` e `Priority`.
- [ ] Verificar que `Mention_ID`, `Question_ID`, `Sentence_ID` e
  `Preannotated_mention` não possuem valores ausentes.
- [ ] Verificar que cada `Mention_ID` é único dentro da questão.
- [ ] Verificar que todas as linhas possuem o mesmo `Question_ID` e que ele
  corresponde ao nome da pasta e ao ID recuperado nos CSVs.
- [ ] Preservar todas as linhas e sua ordem original, sem aplicar filtros de
  validação, correções ou prioridades humanas.
- [ ] Não utilizar `Entity_type`, `Source_section`, `Validate_entity`,
  `Corrected_entity_type`, `Corrected_mention` ou `Suggested_priority` na
  entrada do modelo.

## TASK-005 - Recuperar o contexto das entidades

- [ ] Implementar um leitor dos arquivos
  `data/conllu/Frases_prova_<ano>.conllu` que indexe os comentários
  `# sent_id` e `# text`.
- [ ] Converter `Question_ID` e `Sentence_ID` para o identificador de sentença
  utilizado no CoNLL-U, incluindo o preenchimento numérico necessário, por
  exemplo `revalida_2014_q079-s01`.
- [ ] Reconstruir literalmente `# text` e marcar a ocorrência-alvo com
  `<entidade>...</entidade>`, sem alterar o restante do contexto.
- [ ] Usar `UD_token_IDs` somente para localizar localmente a ocorrência; não
  enviá-lo ao modelo.
- [ ] Manter entidades textualmente repetidas como registros independentes.
- [ ] Permitir superfícies repetidas quando os tokens localizarem uma única
  ocorrência para cada entidade.
- [ ] Interromper a preparação da questão se a sentença estiver ausente,
  duplicada ou se a associação entre tokens e menção for ambígua.
- [ ] Produzir para o prompt somente `Mention_ID`, `Preannotated_mention` e
  `context`, preservando a ordem da planilha-base.

## TASK-006 - Criar e renderizar o prompt

- [ ] Definir em `prompt.md` placeholders inequívocos para `question_id`,
  `enunciado`, `alternativas` e `entities_json`.
- [ ] Iniciar o prompt atribuindo ao modelo a persona de um especialista médico.
- [ ] Manter o prompt zero-shot, sem exemplos de entidades previamente
  classificadas.
- [ ] Inserir o enunciado integral e as alternativas A-D.
- [ ] Inserir a alternativa E somente quando possuir conteúdo não vazio.
- [ ] Não incluir `correct_option`, imagens, tabelas ou outros metadados dos
  CSVs.
- [ ] Serializar as entidades em JSON UTF-8 com
  `ensure_ascii=False`, sem alterar os textos em português.
- [ ] Incluir exatamente a orientação: “Sua avaliação final de prioridade (1 a
  5, sendo 5 = essencial para responder à questão). Preencha sempre.”
- [ ] Explicitar que valores maiores representam maior importância e que todas
  as entidades devem receber um inteiro de 1 a 5.
- [ ] Exigir resposta exclusivamente em JSON, sem justificativas, comentários ou
  Markdown.
- [ ] Implementar uma função tipada que carregue o template, substitua todos os
  placeholders e falhe se algum placeholder permanecer sem valor.
- [ ] Validar que o prompt renderizado não contenha gabarito, prioridades humanas,
  `Suggested_priority`, `Entity_type` ou `Source_section`.

## TASK-007 - Definir o contrato de saída estruturada

- [ ] Implementar o JSON Schema de Structured Outputs com
  `additionalProperties: false` em todos os objetos.
- [ ] Exigir na raiz `question_id` como string e `entities` como array.
- [ ] Exigir em cada item de `entities` `Mention_ID` como string, `Priority`
  como inteiro com mínimo 1 e máximo 5 e `justification` como string não vazia.
- [ ] Marcar todos os campos do contrato como obrigatórios.
- [ ] Configurar o schema em modo estrito na requisição enviada à OpenAI.
- [ ] Manter uma validação complementar local, pois o schema não garante que os
  IDs retornados sejam exatamente os IDs enviados.

## TASK-008 - Adaptar a infraestrutura de batch da OpenAI

- [ ] Reutilizar a classe OpenAI existente em `src/llm_calls.py`, sem consultar
  ou copiar implementações da pasta CIIA.
- [ ] Estender a criação do JSONL para aceitar `custom_id` explícito por prompt,
  usando o próprio `question_id`.
- [ ] Estender a criação do JSONL para aceitar o `response_format` com o JSON
  Schema definido na TASK-007.
- [ ] Garantir que cada linha do JSONL use o endpoint
  `/v1/chat/completions`, método `POST` e um `custom_id` único.
- [ ] Configurar cada requisição com `MODEL_ID`, temperatura 0 e limite de
  10.000 tokens.
- [ ] Desativar `logprobs` e `top_logprobs` para este experimento.
- [ ] Preservar compatibilidade com os usos existentes de `src/llm_calls.py`
  sempre que a mudança puder ser feita por parâmetros opcionais.
- [ ] Permitir recuperar o conteúdo concluído do batch em memória, sem salvar
  `batch_output.jsonl`.
- [ ] Não executar upload, submissão ou chamada real à API durante a
  implementação e os testes.

## TASK-009 - Preparar o batch inicial

- [ ] Criar uma requisição para cada uma das 13 questões, contendo todas as
  entidades daquela questão.
- [ ] Verificar que os 13 `custom_id` correspondem aos 13 `question_id`
  selecionados e são únicos.
- [ ] Resolver o diretório de execução como
  `data/entities_by_question/llm_results/<MODEL_ID>/`.
- [ ] Antes de escrever qualquer artefato, interromper se o diretório já contiver
  `batch_input.jsonl` ou planilhas `.xlsx`.
- [ ] Gravar as 13 requisições em
  `data/entities_by_question/llm_results/<MODEL_ID>/batch_input.jsonl`.
- [ ] Não criar XLSX separado de prompts, manifest, arquivo administrativo do
  batch ou cópia adicional dos prompts renderizados.
- [ ] Validar localmente cada linha do JSONL antes de disponibilizá-lo para
  submissão.

## TASK-010 - Validar as respostas do batch

- [ ] Associar cada item retornado ao `question_id` por meio de `custom_id`.
- [ ] Tratar erros de requisição, ausência de conteúdo e respostas recusadas como
  resultados inválidos.
- [ ] Fazer parse estrito do JSON retornado, sem extrair JSON de texto adicional.
- [ ] Verificar que o `question_id` interno é idêntico ao `custom_id`.
- [ ] Rejeitar `Mention_ID` desconhecido, ausente ou duplicado.
- [ ] Verificar igualdade exata entre o conjunto de IDs enviados e retornados.
- [ ] Rejeitar prioridade booleana, fracionária, textual ou fora do intervalo de
  1 a 5.
- [ ] Produzir para cada resposta válida um mapeamento
  `Mention_ID -> {Priority, justification}`.
- [ ] Não gerar planilha para nenhuma resposta inválida.
- [ ] Criar `invalid_responses.jsonl` somente quando houver falhas, registrando
  pelo menos `question_id`, resposta bruta e motivo da invalidação.
- [ ] Preservar separadamente respostas válidas e inválidas para permitir retry
  somente das questões com falha.

## TASK-011 - Gerar as planilhas de resultado

- [ ] Carregar novamente, a partir do ZIP, os bytes da planilha-base
  correspondente à resposta válida.
- [ ] Usar uma biblioteca que preserve abas, estilos, fórmulas, validações e
  dimensões ao abrir e salvar o XLSX.
- [ ] Localizar as colunas pelo nome do cabeçalho, sem depender de posições
  numéricas fixas.
- [ ] Preencher `Priority` por correspondência de `Mention_ID`, gravando
  valores inteiros.
- [ ] Inserir `model_justification` imediatamente após `Priority` e preencher
  a justificativa correspondente para cada `Mention_ID`.
- [ ] Remover a coluna `Suggested_priority` quando ela existir.
- [ ] Preservar as quatro abas e todas as demais colunas e valores.
- [ ] Validar antes de salvar que todas as linhas receberam exatamente uma
  prioridade.
- [ ] Gerar o nome
  `<ano>_<numero_da_questao>_<MODEL_ID>.xlsx` no diretório principal do modelo.
- [ ] Interromper se o arquivo de destino já existir, sem sobrescrevê-lo.
- [ ] Reabrir o arquivo gerado e verificar as quatro abas, a ausência de
  `Suggested_priority` e o preenchimento integral de `Priority`.

## TASK-012 - Implementar retries

- [ ] Criar retries somente a partir da lista de questões inválidas da execução
  anterior.
- [ ] Resolver automaticamente a próxima pasta disponível no formato
  `retries/retry_01`, `retries/retry_02` e assim sucessivamente.
- [ ] Gerar em cada retry um novo `batch_input.jsonl` contendo apenas as
  questões ainda inválidas.
- [ ] Aplicar ao retry os mesmos parâmetros, prompt, schema e validações do batch
  inicial.
- [ ] Armazenar um novo `invalid_responses.jsonl` dentro da pasta do retry
  somente se a tentativa também produzir respostas inválidas.
- [ ] Adicionar planilhas recuperadas ao diretório principal do modelo sem
  modificar resultados válidos existentes.
- [ ] Interromper se uma planilha recuperada já existir no diretório principal.
- [ ] Não submeter retries automaticamente; cada nova chamada paga exigirá ação
  explícita do usuário no notebook.

## TASK-013 - Montar o notebook de execução

- [ ] Adicionar uma célula Markdown explicando entradas, saídas, custos externos
  e a necessidade de autorização antes da submissão.
- [ ] Adicionar uma célula de configuração com caminhos, `MODEL_ID`,
  `TEMPERATURE`, `MAX_TOKENS` e `BATCH_ID`.
- [ ] Adicionar uma célula local para carregar e validar os dados, renderizar os
  prompts e criar `batch_input.jsonl`.
- [ ] Adicionar uma célula separada e claramente identificada para upload e
  submissão paga do batch.
- [ ] Exibir o ID retornado pela submissão para que seja atribuído manualmente a
  `BATCH_ID`.
- [ ] Adicionar uma célula reutilizável que consulte uma única vez o status de
  `BATCH_ID`.
- [ ] Não implementar laço de polling ou espera automática.
- [ ] Adicionar uma célula para recuperar em memória as respostas quando o batch
  estiver concluído.
- [ ] Adicionar uma célula para validar respostas e gerar somente as planilhas
  válidas.
- [ ] Adicionar uma célula opcional para preparar o próximo retry.
- [ ] Não persistir `batch_output.jsonl`, informações administrativas do batch
  ou manifest.

## TASK-014 - Adicionar testes automatizados

- [ ] Criar `tests/test_grade_entities.py` com fixtures pequenas em diretórios
  temporários.
- [ ] Testar concatenação apenas de CSVs e rejeição de `question_id` duplicado.
- [ ] Testar seleção apenas de pastas com sete XLSX e validação da planilha-base.
- [ ] Testar leitura direta do ZIP sem extração.
- [ ] Testar conversão de `Question_ID` e `Sentence_ID` para `sent_id`
  CoNLL-U e recuperação literal de `# text`.
- [ ] Testar falha quando uma sentença estiver ausente ou quando a mesma menção
  se repetir no mesmo `Sentence_ID`.
- [ ] Testar que o prompt contém somente os campos autorizados e nunca contém
  gabarito ou prioridades preexistentes.
- [ ] Testar o JSON Schema e todas as regras complementares de validação.
- [ ] Testar criação do JSONL com `custom_id=question_id`, temperatura 0,
  10.000 tokens, Structured Outputs e logprobs desativado.
- [ ] Mockar upload, submissão, consulta e download para garantir que os testes
  nunca chamem a API.
- [ ] Testar geração da planilha, preservação das quatro abas, remoção de
  `Suggested_priority` e preenchimento de `Priority`.
- [ ] Testar proteção contra sobrescrita e numeração dos retries.
- [ ] Adicionar testes de regressão para qualquer alteração necessária em
  `src/llm_calls.py`.

## TASK-015 - Executar a validação local ponta a ponta

- [ ] Executar `python3 -m compileall src scripts`.
- [ ] Executar os testes relevantes com `pytest`.
- [ ] Preparar uma simulação de respostas válidas e inválidas sem acesso à API.
- [ ] Executar o fluxo completo em diretório temporário usando os 13 casos reais
  como entradas somente de leitura.
- [ ] Confirmar que o corpus atual produz 13 prompts e 13 linhas no JSONL.
- [ ] Confirmar que as planilhas-base contêm, em conjunto, 467 entidades.
- [ ] Confirmar que uma simulação totalmente válida gera 13 planilhas.
- [ ] Confirmar que uma resposta inválida gera registro em
  `invalid_responses.jsonl`, não gera sua planilha e aparece no próximo retry.
- [ ] Validar que o notebook é um arquivo JSON válido e que suas células locais
  podem ser executadas sem submeter batch.

## TASK-016 - Executar o experimento autorizado

- [ ] Revisar manualmente `batch_input.jsonl` antes do upload.
- [ ] Confirmar que o diretório de `gpt-4.1` não contém resultados anteriores.
- [ ] Obter autorização explícita do usuário antes da chamada paga.
- [ ] Executar a célula de upload e submissão do batch.
- [ ] Registrar manualmente o ID exibido na variável `BATCH_ID`.
- [ ] Consultar o status sob demanda até alcançar um estado terminal.
- [ ] Se o batch concluir, recuperar as respostas em memória, validar e gerar as
  planilhas.
- [ ] Se o batch falhar, expirar ou for cancelado, não gerar planilhas e
  apresentar o estado ao usuário.
- [ ] Revisar `invalid_responses.jsonl`, quando existir, antes de preparar um
  retry.
- [ ] Obter nova autorização explícita antes de submeter qualquer retry pago.

## Critérios de conclusão

- [ ] As 13 questões corretas são selecionadas sem extrair o ZIP.
- [ ] Os prompts contêm questão, alternativas e entidades contextualizadas, sem
  gabarito ou dados humanos de prioridade.
- [ ] O modelo e os parâmetros podem ser alterados pela célula de configuração.
- [ ] O batch usa uma requisição por questão e Structured Outputs.
- [ ] Respostas inválidas nunca produzem planilhas.
- [ ] Cada planilha válida preserva a estrutura da base, remove
  `Suggested_priority` e preenche integralmente `Priority`.
- [ ] Nenhum dado de origem ou resultado anterior é sobrescrito.
- [ ] Todos os testes locais passam sem realizar chamadas externas.
- [ ] A execução paga permanece separada e depende de autorização explícita.
