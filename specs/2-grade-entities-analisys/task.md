# Tarefas futuras — Análise das Prioridades de Entidades

Este checklist descreve trabalho futuro. Nenhuma tarefa abaixo faz parte da
elaboração dos arquivos de especificação atuais.

## TASK-001 — Preparar a estrutura da análise

- [ ] Confirmar autorização explícita para iniciar a implementação.
- [ ] Revisar `spec.md` e `plan.md` antes de alterar código.
- [ ] Inspecionar o estado do repositório e preservar mudanças não relacionadas.
- [ ] Definir o nome do script compartilhado em `scripts/`.
- [ ] Verificar dependências existentes sem instalar ou atualizar pacotes.
- [ ] Registrar qualquer dependência nova que necessite aprovação.

## TASK-002 — Implementar a descoberta dos anotadores humanos

- [ ] Ler o ZIP de anotações humanas sem extrair cópias permanentes.
- [ ] Enumerar arquivos `.xlsx` por pasta de questão.
- [ ] Remover a extensão e espaços nas extremidades do nome.
- [ ] Extrair o componente após o último `_`.
- [ ] Ignorar arquivos iniciados por `revalida_`.
- [ ] Ignorar arquivos cujo componente final seja `revalida`.
- [ ] Ignorar `InsiraNome`, `seunome`, nomes ausentes e nomes desconhecidos.
- [ ] Reconhecer `2025_84_Martina .xlsx` como Martina.
- [ ] Rejeitar duplicidade ou ambiguidade de arquivo por humano e questão.

## TASK-003 — Aplicar a anonimização

- [ ] Mapear Alexandre para H1.
- [ ] Mapear Arthur para H2.
- [ ] Mapear Helena para H3.
- [ ] Mapear Laura para H4.
- [ ] Mapear Martina para H5.
- [ ] Garantir que notebooks, tabelas e gráficos exibam somente H1–H5.
- [ ] Manter o mapeamento nominal restrito à especificação e à auditoria interna.

## TASK-004 — Selecionar questões elegíveis

- [ ] Exigir exatamente um arquivo para H1, H2, H3, H4 e H5.
- [ ] Validar a presença da aba `Validate_Entities`.
- [ ] Validar os campos `Mention_ID`, `Question_ID`,
  `Preannotated_mention` e `Priority`.
- [ ] Validar o alinhamento dos `Mention_ID` entre os cinco humanos.
- [ ] Validar que cada humano possui ao menos uma prioridade válida na questão.
- [ ] Ignorar integralmente uma questão quando algum humano tiver zero
  prioridades válidas.
- [ ] Registrar questões ignoradas e motivos.
- [ ] Incluir automaticamente futuras questões que satisfaçam os critérios.

## TASK-005 — Validar e preservar as entidades

- [ ] Usar `(question_id, Mention_ID)` como chave única.
- [ ] Preservar a ordem canônica das entidades.
- [ ] Manter todas as entidades, independentemente de `Validate_entity`.
- [ ] Manter entidades marcadas como `No`, `Edit` ou sem validação.
- [ ] Usar sempre `Preannotated_mention` como texto canônico.
- [ ] Ignorar `Corrected_entity_type` e `Corrected_mention` nas métricas.
- [ ] Preservar menções repetidas como unidades independentes.
- [ ] Rejeitar `Mention_ID` ausente ou duplicado.

## TASK-006 — Descobrir modelos elegíveis

- [ ] Enumerar os diretórios em `data/entities_by_question/llm_results/`.
- [ ] Usar o nome real do diretório como `model_id`.
- [ ] Exigir uma planilha para toda questão humana elegível.
- [ ] Validar o conjunto e a ordem dos `Mention_ID`.
- [ ] Exigir prioridade inteira de 1 a 5 para toda entidade.
- [ ] Ignorar integralmente modelos com resultados incompletos.
- [ ] Registrar modelos ignorados e motivos.
- [ ] Permitir automaticamente futuros modelos completos.

## TASK-007 — Consolidar os dados comuns em memória

- [ ] Criar uma linha por `(question_id, Mention_ID)`.
- [ ] Incluir `Preannotated_mention` e `entity_order`.
- [ ] Criar colunas H1–H5.
- [ ] Criar uma coluna por identificador real de modelo.
- [ ] Validar prioridades não ausentes como inteiros de 1 a 5.
- [ ] Preservar ausências humanas como `NaN`.
- [ ] Calcular `human_n` sem impor mínimo por entidade.
- [ ] Calcular `human_mean` com os valores humanos disponíveis.
- [ ] Preservar `human_mean` fracionário.
- [ ] Definir `human_mean=NaN` quando os cinco valores estiverem ausentes.
- [ ] Calcular `llm_consensus` como média dos modelos elegíveis.
- [ ] Preservar `llm_consensus` fracionário.
- [ ] Não salvar o dataset consolidado.

## TASK-008 — Produzir a auditoria comum

- [ ] Listar questões elegíveis.
- [ ] Listar questões ignoradas e motivos.
- [ ] Listar os arquivos associados a H1–H5.
- [ ] Listar modelos elegíveis.
- [ ] Listar modelos ignorados e motivos.
- [ ] Contar entidades por questão.
- [ ] Contar ausências por avaliador.
- [ ] Expor contagens de pares usados por métrica.

## TASK-009 — Construir `01_heatmaps.ipynb`

- [ ] Adicionar a pergunta-alvo como título Markdown.
- [ ] Carregar a estrutura comum sem modificar as entradas.
- [ ] Exibir os dados de auditoria relevantes.
- [ ] Gerar um heatmap por questão elegível.
- [ ] Ordenar por `human_mean` decrescente e `entity_order` crescente.
- [ ] Mostrar H1–H5 na ordem aprovada.
- [ ] Mostrar todos os modelos com seus identificadores reais.
- [ ] Mostrar `LLM_CONSENSUS` como coluna final.
- [ ] Separar visualmente humanos, modelos e consenso.
- [ ] Usar escala fixa de 1 a 5.
- [ ] Exibir valores ausentes de forma distinta de zero.
- [ ] Desambiguar rótulos de menções repetidas com `Mention_ID`.
- [ ] Exibir tabela com `human_mean`, `human_n` e `llm_consensus`.
- [ ] Não salvar imagens ou tabelas.

## TASK-010 — Construir `02_mae.ipynb`

- [ ] Adicionar a pergunta-alvo como título Markdown.
- [ ] Usar `human_mean` como referência humana.
- [ ] Excluir somente os pares afetados por valores ausentes.
- [ ] Calcular erro absoluto por entidade e modelo.
- [ ] Calcular MAE por questão e registrar `n_entities`.
- [ ] Calcular a média dos MAEs por questão como resultado principal.
- [ ] Calcular MAE agrupado por entidades como resultado complementar.
- [ ] Não calcular MAE para `LLM_CONSENSUS`.
- [ ] Exibir tabelas de resultados.
- [ ] Exibir gráfico do resumo macro.
- [ ] Exibir dot plot por questão.
- [ ] Não salvar resultados.

## TASK-011 — Construir `04_spearman.ipynb`

- [ ] Adicionar a pergunta-alvo como título Markdown.
- [ ] Definir `HUMAN_CONSENSUS` como `human_mean`.
- [ ] Excluir somente os pares afetados por valores ausentes.
- [ ] Calcular Spearman por questão e modelo.
- [ ] Usar ranks médios para empates por biblioteca consolidada.
- [ ] Registrar `NaN` e `constant_input` para vetor constante.
- [ ] Registrar `NaN` e `insufficient_pairs` para pares insuficientes.
- [ ] Calcular a média dos coeficientes válidos por questão como resultado
  principal.
- [ ] Calcular Spearman agrupado por entidades como resultado complementar.
- [ ] Exibir mediana, mínimo, máximo, questões válidas e pares usados.
- [ ] Não calcular Spearman para `LLM_CONSENSUS`.
- [ ] Exibir dot plot por questão com eixo de -1 a 1 e linha em zero.
- [ ] Exibir a distribuição dos resultados por modelo.
- [ ] Não salvar resultados.

## TASK-012 — Definir o cálculo de Krippendorff

- [ ] Escolher uma biblioteca consolidada com suporte a alpha ordinal.
- [ ] Documentar biblioteca, versão e convenção de dados ausentes.
- [ ] Obter aprovação antes de adicionar uma dependência.
- [ ] Criar testes de referência com resultados conhecidos.
- [ ] Confirmar que a matriz usa avaliadores nas linhas e itens nas colunas, ou
  adaptar explicitamente ao contrato da biblioteca escolhida.

## TASK-013 — Construir `06_krippendorff_alpha.ipynb`

- [ ] Adicionar a pergunta-alvo como título Markdown.
- [ ] Usar apenas prioridades brutas inteiras nas matrizes.
- [ ] Calcular alpha ordinal de H1–H5.
- [ ] Calcular alpha ordinal de todos os modelos elegíveis.
- [ ] Calcular alpha ordinal de H1–H5 com todos os modelos elegíveis.
- [ ] Não incluir `human_mean` ou `llm_consensus` nas matrizes.
- [ ] Não calcular alpha de um modelo individual com os humanos.
- [ ] Usar o tratamento nativo de valores ausentes.
- [ ] Calcular o alpha global como resultado principal.
- [ ] Calcular alpha por questão como resultado exploratório.
- [ ] Registrar `NaN` e motivo quando o cálculo não for definido.
- [ ] Exibir tabela e gráfico globais.
- [ ] Exibir tabela e dot plot exploratórios por questão.
- [ ] Não salvar resultados.

## TASK-014 — Adicionar testes automatizados

- [ ] Testar extração e normalização dos nomes humanos.
- [ ] Testar todos os casos de arquivos ignorados.
- [ ] Testar o mapeamento H1–H5.
- [ ] Testar rejeição de humano ausente ou duplicado.
- [ ] Testar exclusão de questão com anotador totalmente vazio.
- [ ] Testar aceitação de ausência pontual.
- [ ] Testar média humana com 1 a 5 valores disponíveis.
- [ ] Testar preservação de médias fracionárias.
- [ ] Testar preservação de entidades independentemente da validação.
- [ ] Testar alinhamento de `Mention_ID`.
- [ ] Testar rejeição integral de modelo incompleto.
- [ ] Testar MAE por entidade, questão, macro e agrupado.
- [ ] Testar Spearman com empates, vetor constante e pares insuficientes.
- [ ] Testar os três grupos de Krippendorff's Alpha.
- [ ] Testar ausências no alpha.
- [ ] Garantir que testes e notebooks não escrevam resultados no repositório.

## TASK-015 — Executar validação integrada somente leitura

- [ ] Validar a estrutura dos quatro notebooks.
- [ ] Executar células em ordem sem salvar artefatos derivados.
- [ ] Confirmar que cada notebook começa com a pergunta-alvo.
- [ ] Confirmar que questões com anotador totalmente vazio são ignoradas.
- [ ] Confirmar que apenas modelos completos são incluídos.
- [ ] Confirmar que todos os resultados informam suas contagens efetivas.
- [ ] Confirmar que `LLM_CONSENSUS` aparece apenas no heatmap e na tabela
  descritiva.
- [ ] Confirmar que não existem cálculos de concordância exata, bias,
  leave-one-out, intervalos de confiança, bootstrap ou testes de hipótese.
- [ ] Confirmar que nenhum dado-fonte ou resultado preexistente foi modificado.

## Critérios de conclusão da futura implementação

- [ ] A seleção de questões e modelos é dinâmica e auditável.
- [ ] Os cinco humanos aparecem anonimizados conforme o mapeamento aprovado.
- [ ] Todas as entidades elegíveis são preservadas.
- [ ] `human_mean` é a referência principal de MAE e Spearman.
- [ ] Os resumos principais de MAE e Spearman dão o mesmo peso às questões.
- [ ] O alpha global ordinal é principal e o alpha por questão é exploratório.
- [ ] Somente os três grupos aprovados de alpha são calculados.
- [ ] Os quatro notebooks exibem, mas não salvam, tabelas e gráficos.
- [ ] Os dados originais permanecem inalterados.
