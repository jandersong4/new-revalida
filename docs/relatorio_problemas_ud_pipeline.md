# Problemas do `UD_pipeline.py`

Data da análise: 21 de agosto de 2026.

Escopo: implementação antiga comentada e refatoração em andamento em
`src/UD_pipeline.py`, CSVs canônicos de `data/csv-questions/` e CoNLL-U atuais
de `data/conllu/`. Nenhum serviço externo foi executado.

## Contexto técnico mínimo

- O UDPipe transforma texto em sentenças e tokens, atribui lema, classe
  gramatical e traços morfológicos e produz uma árvore de dependências em
  CoNLL-U.
- No UDPipe 2, a tokenização/segmentação vem do UDPipe 1; o restante usa uma
  arquitetura neural conjunta, com embeddings contextuais e parser biaffine.
- O modelo configurado, `portuguese-porttinari-ud-2.17-251125`, foi treinado com
  o treebank Porttinari, de gênero jornalístico, e não com textos médicos.
- O corpus atual possui 13 arquivos, 1.300 questões e 11.913 sentenças.

## Problemas e soluções possíveis

### 1. O programa atual não executa o pipeline

- **Problema:** quase toda a implementação está comentada; `main()` apenas
  calcula anos e caminhos e encerra com código 0, inclusive com `--help`.
- **Solução possível:** manter a refatoração incremental, mas reativar cada etapa
  com testes antes de conectá-la ao `main()`.

### 2. A implementação antiga usa a fonte errada (AINDA NÃO FOI ALTERADO)

- **Problema:** `load_question_records()` lê `data/json-questions/`, que contém
  artefatos intermediários, embora os CSVs sejam a fonte estruturada canônica.
- **Solução possível:** substituir o carregador por leitura exclusiva de
  `data/csv-questions/<ano>.csv` e registrar esse arquivo como entrada.

### 3. A migração para CSV está incompleta

- **Problema:** `get_test_years()` apenas encontra os anos; não existe ainda um
  carregador CSV. Além disso, os campos multilinha tornam `wc -l` inválido e um
  campo grande de `images` excede o limite padrão de `csv` em Python.
- **Solução possível:** usar `csv.DictReader` com `newline=""`, UTF-8 e limite de
  campo adequado; contar registros pelo parser CSV, nunca por linhas físicas.

### 4. O esquema varia entre os anos

- **Problema:** 2011–2013 possuem alternativas `A`–`E`; 2014–2025 possuem
  `A`–`D`. O código antigo tenta sempre cinco alternativas e não valida o esquema.
- **Solução possível:** declarar e validar explicitamente o esquema permitido por
  ano, falhando em colunas ausentes, inesperadas, duplicatas ou valores vazios.

### 5. A cobertura é fixada artificialmente em 100 questões

- **Problema:** `EXPECTED_QUESTIONS_PER_YEAR = 100` rejeita qualquer tamanho
  diferente. Os CSVs atuais têm 100 registros cada, mas o relatório anterior
  identificou provas de 2011–2015 com questões até 110.
- **Solução possível:** usar a quantidade real do CSV e decidir metodologicamente
  se as questões 101–110 devem entrar antes de alterar os dados canônicos.

### 6. A unidade de análise não está definida

- **Problema:** o código concatena enunciado e todas as alternativas, mas não está
  documentado se a análise desejada é do enunciado, de cada alternativa, de cada
  par `enunciado + alternativa` ou da questão completa.
- **Solução possível:** escolher e documentar uma dessas unidades antes de
  regenerar o corpus; essa escolha altera diretamente os resultados linguísticos.

### 7. As fronteiras dos campos são destruídas

- **Problema:** `normalize_statement()` converte quebras de linha em espaços e os
  rótulos `A:`–`E:` não são usados. Com isso, alternativas distintas podem formar
  uma única sentença e uma única árvore sintática.
- **Solução possível:** enviar campos separadamente ao parser ou preservar
  fronteiras estruturais inequívocas, de acordo com a unidade de análise adotada.

### 8. A normalização mistura limpeza com perda de informação

- **Problema:** espaços são colapsados, marcadores de imagem são apagados e
  Markdown de tabelas/ênfase é enviado como linguagem comum. Isso altera texto,
  tokens e relações e elimina contexto multimodal.
- **Solução possível:** separar texto original, texto preparado e metadados;
  definir regras próprias para imagens, tabelas e Markdown, sem sobrescrever o
  original.

### 9. O filtro de tamanho remove conteúdo legítimo

- **Problema:** `MIN_SENTENCE_LENGTH = 3` descarta blocos como `II.` e partes de
  `12. ed.`. No corpus atual isso causa perdas em 2011/57, 2011/90 e 2022/99.
- **Solução possível:** remover o filtro; se algum descarte for indispensável,
  usar uma regra metodológica explícita e registrar cada exclusão.

### 10. O texto de saída não é sempre fiel à entrada

- **Problema:** além das perdas, 2012/66 muda `leuc./mL` para `leuc. /mL`. O
  pipeline não compara o CSV com o texto reconstruído do CoNLL-U.
- **Solução possível:** reconstruir o texto com `FORM` e `SpaceAfter=No` e comparar
  automaticamente com a representação de entrada documentada.

### 11. Identificadores e campos de proveniência são recriados incorretamente

- **Problema:** o CSV já possui `question_id`, mas o código cria outro formato;
  `statement_raw` exclui as alternativas e `SentenceRecord.text_raw` contém texto
  devolvido pelo UDPipe, enquanto `text_clean` é uma cópia idêntica.
- **Solução possível:** preservar o `question_id` canônico e nomear separadamente
  texto original, texto preparado, texto devolvido e texto reconstruído.

### 12. O modelo não foi validado no domínio do Revalida

- **Problema:** Porttinari é jornalístico. As métricas oficiais do modelo são do
  teste do próprio treebank e não demonstram qualidade em terminologia médica,
  abreviações, unidades, tabelas ou estilo de prova. O treebank também não fornece
  `XPOS`, por isso essa coluna fica `_`.
- **Solução possível:** avaliar modelos portugueses em uma amostra Revalida
  anotada manualmente; manter Porttinari somente se o resultado e a ausência de
  `XPOS` forem adequados ao objetivo científico.

### 13. `--skip-udpipe` ainda depende do serviço remoto

- **Problema:** a opção omite tagger e parser, mas continua chamando o UDPipe para
  tokenizar. O nome sugere uma execução sem UDPipe que não existe.
- **Solução possível:** separar claramente `--tokenize-only`, `--skip-remote` e
  processamento completo, ou remover a opção ambígua.

### 14. A conexão TLS é insegura

- **Problema:** `check_hostname = False` e `CERT_NONE` desativam a autenticação do
  servidor que produz o dado científico derivado.
- **Solução possível:** usar a validação TLS padrão e falhar com mensagem clara se
  o certificado não puder ser validado.

### 15. A execução remota não é reprodutível nem isolada

- **Problema:** cada questão gera uma chamada externa, sem cache de resposta,
  manifesto, hash de entrada ou cliente substituível em testes. Uma falha tardia
  pode deixar anos antigos e novos misturados.
- **Solução possível:** isolar o cliente UDPipe, armazenar respostas/manifesto,
  usar mocks nos testes e produzir toda a execução em diretório temporário antes
  de promovê-la atomicamente.

### 16. Saída padrão e corpus canônico são concorrentes

- **Problema:** a saída padrão é `src/outputs/`, mas o corpus usado está em
  `data/conllu/`; arquivos são abertos com `w` e podem ser sobrescritos sem uma
  etapa explícita de revisão.
- **Solução possível:** gerar em uma pasta versionada de staging, validar e só
  promover para `data/conllu/` mediante decisão explícita.

### 17. Os metadados de execução são incompletos e parcialmente fixos

- **Problema:** servidor e modelo são configuráveis, mas gerador e licença são
  escritos de forma fixa. Também faltam hash dos CSVs, commit, data, parâmetros e
  versão do pipeline.
- **Solução possível:** gerar um manifesto por execução e obter metadados reais do
  modelo/servidor, sem afirmar uma licença fixa para configurações diferentes.

### 18. A validação é estrutural e circular

- **Problema:** o validador confere contagens produzidas pelo próprio fluxo, dez
  colunas, `sent_id` e uma raiz, mas não detecta texto perdido, `HEAD` inválido,
  ciclos, tokenização suspeita, campos ausentes ou conformidade UD completa.
- **Solução possível:** validar cobertura diretamente contra os CSVs, fidelidade
  textual e grafos; depois executar também o `validate.py` oficial de Universal
  Dependencies.

### 19. Faltam testes para os casos que já falharam

- **Problema:** não há testes do pipeline para alternativas `E`, tabelas, imagens,
  listas romanas, referências, unidades médicas, falhas HTTP ou retomada segura.
- **Solução possível:** criar testes unitários com pequenas fixtures reais e
  cliente UDPipe simulado antes de descomentar e refatorar cada etapa.

## Ordem recomendada

1. Decidir unidade de análise e cobertura das questões 101–110.
2. Implementar e testar o carregador CSV, preservando esquema e identificadores.
3. Definir preparação textual sem perda de fronteiras ou metadados.
4. Isolar o cliente UDPipe e fortalecer proveniência, staging e validação.
5. Avaliar o modelo em amostra médica e só então regenerar todo o corpus.

Não se recomenda corrigir os CoNLL-U manualmente: qualquer correção deve partir
dos CSVs e regenerar conjuntamente texto, tokens, lemas e dependências.

## Fontes técnicas primárias

- [UDPipe 2 — descrição oficial](https://ufal.mff.cuni.cz/udpipe/2)
- [Modelos UDPipe 2 / UD 2.17](https://ufal.mff.cuni.cz/udpipe/2/models)
- [UD Portuguese Porttinari](https://universaldependencies.org/treebanks/pt_porttinari/index.html)
- [Artigo do UDPipe 2.0](https://aclanthology.org/K18-2020/)
- [Especificação CoNLL-U](https://universaldependencies.org/format.html)
- [Validador oficial de Universal Dependencies](https://universaldependencies.org/contributing/validation.html)
