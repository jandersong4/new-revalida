# Plano — Análise das Prioridades de Entidades por Humanos e LLMs

## 1. Finalidade

Este plano transforma `spec.md` em requisitos verificáveis para uma futura
implementação. Ele não autoriza nem executa a implementação, não modifica dados
e não realiza cálculos.

## 2. Entregáveis futuros

A futura implementação deverá produzir:

- uma rotina compartilhada de preparação em `scripts/`;
- `notebooks/grade_entities/01_heatmaps.ipynb`;
- `notebooks/grade_entities/02_mae.ipynb`;
- `notebooks/grade_entities/04_spearman.ipynb`;
- `notebooks/grade_entities/06_krippendorff_alpha.ipynb`;
- testes automatizados da seleção, consolidação e cálculos.

Não haverá arquivos derivados de resultados. Tabelas e gráficos existirão
somente nas saídas dos notebooks.

## 3. Requisitos funcionais

### REQ-001 — Ler as fontes sem modificá-las

- Ler as planilhas humanas diretamente do ZIP em
  `data/entities_by_question/`.
- Ler as planilhas dos modelos em
  `data/entities_by_question/llm_results/<model_id>/`.
- Não extrair cópias permanentes, sobrescrever planilhas ou persistir o dataset
  consolidado.
- Usar `Validate_Entities` e localizar campos por nome de cabeçalho.

### REQ-002 — Identificar e anonimizar os humanos

- Extrair o nome após o último `_`, removendo espaços nas extremidades.
- Ignorar arquivos iniciados por `revalida_` e arquivos cujo último componente
  seja `revalida`.
- Ignorar templates, nomes ausentes e nomes fora da lista aprovada.
- Aplicar exatamente: Alexandre→H1, Arthur→H2, Helena→H3, Laura→H4 e
  Martina→H5.
- Exibir somente H1–H5 nos resultados.

### REQ-003 — Selecionar questões elegíveis

- Descobrir as questões dinamicamente.
- Exigir exatamente um arquivo para cada um dos cinco humanos.
- Exigir alinhamento exato dos `Mention_ID` entre os cinco arquivos e a
  estrutura canônica.
- Exigir que cada humano tenha pelo menos uma prioridade válida na questão.
- Ignorar integralmente a questão quando um humano tiver zero prioridades
  válidas ou quando houver ausência, duplicidade ou ambiguidade de arquivo.
- Registrar toda exclusão e seu motivo.

### REQ-004 — Preservar o universo de entidades

- Manter todas as entidades das questões elegíveis.
- Não filtrar por `Validate_entity`.
- Não incorporar `Corrected_entity_type` ou `Corrected_mention`.
- Usar `Preannotated_mention` como texto canônico.
- Usar `(question_id, Mention_ID)` como chave e preservar menções repetidas.

### REQ-005 — Descobrir modelos elegíveis

- Inspecionar dinamicamente os diretórios de modelos.
- Exigir resultados completos para todas as questões elegíveis.
- Exigir todos os `Mention_ID` e prioridades inteiras de 1 a 5.
- Ignorar integralmente modelos incompletos ou ambíguos.
- Usar o identificador real do diretório nas tabelas e nos gráficos.
- Registrar modelos ignorados e os respectivos motivos.

### REQ-006 — Consolidar os dados em memória

- Produzir uma linha por `(question_id, Mention_ID)`.
- Incluir `Preannotated_mention`, `entity_order`, H1–H5 e uma coluna por modelo.
- Calcular `human_n` com a quantidade de valores humanos disponíveis.
- Calcular `human_mean` sem mínimo de avaliações e sem arredondamento.
- Definir `human_mean=NaN` quando os cinco valores estiverem ausentes.
- Calcular `llm_consensus` como média dos modelos elegíveis.
- Não imputar valores ausentes e não salvar o dataset consolidado.

### REQ-007 — Expor auditoria comum

- Informar questões e modelos incluídos e ignorados.
- Informar arquivos associados a H1–H5.
- Informar entidades por questão.
- Informar ausências por avaliador.
- Informar o número de entidades ou pares usados por resultado.
- Tornar divergências estruturais explícitas, sem escolher dados
  silenciosamente.

### REQ-008 — Construir o notebook de heatmaps

- Iniciar com a pergunta-alvo em um título Markdown.
- Exibir um heatmap por questão.
- Ordenar entidades por `human_mean` decrescente e `entity_order` crescente.
- Mostrar H1–H5, modelos reais e `LLM_CONSENSUS`.
- Usar escala fixa de 1 a 5 e indicar ausências.
- Distinguir visualmente humanos, modelos e consenso.
- Exibir tabela com `human_mean`, `human_n` e `llm_consensus`.
- Não salvar imagens ou tabelas.

### REQ-009 — Construir o notebook de MAE

- Usar `human_mean` como referência.
- Calcular erro absoluto por entidade para cada modelo individual.
- Calcular MAE por questão com o número de pares válidos.
- Calcular como resultado principal a média dos MAEs das questões.
- Calcular MAE agrupado por entidades como resultado complementar.
- Não calcular MAE para `LLM_CONSENSUS`.
- Exibir tabelas, gráfico do resumo macro e dot plot por questão.
- Não salvar resultados.

### REQ-010 — Construir o notebook de Spearman

- Usar `human_mean` como `HUMAN_CONSENSUS`.
- Calcular Spearman separadamente por questão e modelo.
- Tratar empates com ranks médios por biblioteca estatística consolidada.
- Retornar `NaN` e status explícito para vetores constantes ou pares
  insuficientes.
- Calcular como resultado principal a média dos coeficientes válidos por
  questão.
- Calcular Spearman agrupado por entidades como resultado complementar.
- Apresentar estatísticas descritivas adicionais.
- Não calcular Spearman para `LLM_CONSENSUS`.
- Não salvar resultados.

### REQ-011 — Construir o notebook de Krippendorff

- Usar nível de mensuração ordinal.
- Calcular os grupos Humans, LLMs e Humans + LLMs.
- Excluir `human_mean` e `llm_consensus` das matrizes de avaliadores.
- Usar o tratamento nativo de valores ausentes.
- Tratar o alpha global como resultado principal.
- Calcular alpha por questão somente como resultado exploratório.
- Registrar `NaN` e status quando o cálculo não for definido.
- Exibir tabelas e gráficos globais e por questão.
- Não calcular alpha de um modelo individual com humanos.
- Não salvar resultados.

### REQ-012 — Manter as análises descritivas

- Não calcular intervalos de confiança.
- Não executar bootstrap.
- Não executar testes de hipótese.
- Não produzir p-valores.
- Não implementar concordância exata, concordância ±1, bias ou leave-one-out.

## 4. Requisitos não funcionais

### REQ-NF-001 — Reprodutibilidade

- Registrar fontes, data de execução e versões das bibliotecas.
- Tornar visíveis as regras de inclusão, exclusão e valores ausentes.
- Preservar contagens e status necessários para auditar cada resultado.

### REQ-NF-002 — Integridade dos dados

- Tratar todas as entradas como somente leitura.
- Preservar `Mention_ID` e `Preannotated_mention`.
- Não substituir nem corrigir silenciosamente prioridades.
- Não sobrescrever dados, respostas de modelos ou outputs anteriores.

### REQ-NF-003 — Clareza dos notebooks

- Usar português nas explicações e perguntas-alvo.
- Separar preparação, auditoria, cálculo, tabelas e visualizações.
- Identificar claramente resultados principais, complementares e exploratórios.
- Explicar que métricas com pesos por questão e por entidade não são
  equivalentes.

## 5. Sequência futura de trabalho

1. Implementar e testar a descoberta dos arquivos humanos.
2. Implementar e testar a elegibilidade das questões.
3. Implementar e testar a descoberta dos modelos completos.
4. Implementar a consolidação em memória e o relatório de auditoria.
5. Construir e verificar o notebook de heatmaps.
6. Construir e verificar o notebook de MAE.
7. Construir e verificar o notebook de Spearman.
8. Definir e registrar a biblioteca de Krippendorff antes do cálculo.
9. Construir e verificar o notebook de Krippendorff.
10. Executar validação integrada sem alterar nem salvar dados derivados.

## 6. Validação futura

A futura implementação deverá verificar, com fixtures pequenas e com uma
execução somente leitura sobre o corpus real:

- normalização de espaços no nome do anotador;
- anonimização correta H1–H5;
- rejeição de templates, planilhas-base e nomes desconhecidos;
- exclusão de questão quando um humano não possui nenhuma prioridade válida;
- aceitação de ausências pontuais e cálculo da média com valores disponíveis;
- preservação de entidades `Yes`, `No`, `Edit` e sem validação;
- alinhamento exato por `Mention_ID`;
- exclusão integral de modelo incompleto;
- preservação de médias fracionárias;
- contagens usadas no MAE e em Spearman;
- estados não calculáveis de Spearman;
- matrizes corretas dos três grupos de alpha;
- tratamento nativo de ausências no alpha;
- ausência de qualquer escrita de resultados pelos notebooks.

## 7. Condições para iniciar a implementação futura

Antes de implementar, será necessário:

- obter autorização explícita para a implementação;
- escolher e registrar a biblioteca de Krippendorff's Alpha ordinal;
- verificar as dependências já disponíveis;
- pedir aprovação antes de adicionar ou atualizar dependências;
- preservar as alterações locais preexistentes no repositório.
