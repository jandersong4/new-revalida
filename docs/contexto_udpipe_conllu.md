# UDPipe, Universal Dependencies e CoNLL-U

## Objetivo desta documentação

Esta documentação apresenta o contexto teórico do processamento linguístico
utilizado no projeto. O objetivo é explicar, de forma independente de uma
implementação específica, o que são:

- análise linguística automática;
- Universal Dependencies;
- UDPipe;
- parsing de dependências; e
- arquivos CoNLL-U.

No fluxo geral da pesquisa, as questões estruturadas são transformadas em uma
representação linguística que permite estudar palavras, lemas, classes
gramaticais, propriedades morfológicas e relações sintáticas. O CoNLL-U é o
formato que armazena essa representação; o UDPipe é uma das ferramentas capazes
de produzi-la automaticamente.

## O que é parsing linguístico

Em processamento de linguagem natural, *parsing* é a análise da estrutura de um
texto. Ele não deve ser confundido com o parsing de uma linguagem de programação.
No contexto linguístico, o objetivo é representar como as palavras de uma
sentença se relacionam.

Considere a frase:

> O médico examinou o paciente.

Uma análise de dependências pode representá-la assim:

```text
examinou (raiz)
├── médico (sujeito)
│   └── O (determinante)
├── paciente (objeto)
│   └── o (determinante)
└── . (pontuação)
```

O verbo `examinou` é o núcleo principal da sentença. `médico` depende do verbo
como sujeito e `paciente` depende dele como objeto. Os artigos dependem dos
substantivos que determinam.

Essa representação é chamada de **árvore de dependências**. Na análise básica,
cada palavra possui:

- um único núcleo, chamado de *head*, exceto a raiz;
- uma relação que descreve sua função em relação ao núcleo; e
- uma posição dentro da sentença.

A raiz recebe `HEAD = 0` e a relação `root`. As demais palavras apontam para o
identificador de outra palavra da mesma sentença.

## O que é Universal Dependencies

**Universal Dependencies**, normalmente abreviado como **UD**, é um projeto
internacional que define convenções comuns para anotação gramatical em diversos
idiomas. Ele procura representar morfologia e sintaxe de maneira comparável
entre línguas, sem eliminar características específicas de cada uma.

UD define, entre outros elementos:

- classes gramaticais universais, como `NOUN`, `VERB`, `ADJ` e `PRON`;
- traços morfológicos, como gênero, número, pessoa, tempo e modo;
- relações sintáticas, como `nsubj`, `obj`, `det` e `amod`;
- regras para representar palavras contraídas e palavras compostas; e
- o formato CoNLL-U para armazenar as anotações.

Um conjunto de textos anotados segundo essas convenções é chamado de
**treebank**. Treebanks revisados manualmente podem ser usados como dados de
treinamento e avaliação de modelos automáticos.

### Alguns rótulos frequentes

| Rótulo | Significado geral |
|---|---|
| `root` | Raiz da sentença |
| `nsubj` | Sujeito nominal |
| `obj` | Objeto |
| `det` | Determinante |
| `amod` | Modificador adjetival |
| `advmod` | Modificador adverbial |
| `nmod` | Modificador nominal |
| `obl` | Nominal oblíquo |
| `case` | Elemento que marca caso, frequentemente uma preposição |
| `aux` | Verbo auxiliar |
| `cop` | Cópula |
| `conj` | Elemento coordenado |
| `cc` | Conjunção coordenativa |
| `punct` | Pontuação |

O significado exato de cada relação é definido pelas diretrizes de Universal
Dependencies e deve ser interpretado em conjunto com a estrutura completa da
sentença.

## O que é UDPipe

**UDPipe** é uma família de ferramentas treináveis para processamento
linguístico baseado em Universal Dependencies. A partir de texto bruto, um
pipeline completo pode realizar:

1. segmentação do texto em sentenças;
2. tokenização;
3. separação de palavras sintáticas em tokens contraídos;
4. lematização;
5. classificação gramatical;
6. identificação de traços morfológicos; e
7. parsing de dependências.

O UDPipe 1 implementa o pipeline completo. O UDPipe 2 introduz modelos neurais
mais fortes para etiquetagem, lematização e parsing. No serviço oficial do
UDPipe 2, a segmentação e a tokenização são realizadas por componentes herdados
do UDPipe 1, e as etapas posteriores utilizam o modelo neural selecionado.

### Etapas do processamento

#### Segmentação de sentenças

Determina onde uma sentença termina e a seguinte começa. Pontos, interrogações
e exclamações são sinais importantes, mas não suficientes: um ponto também pode
pertencer a uma abreviação, referência ou número.

Quebras estruturais conhecidas — por exemplo, entre campos de uma tabela ou
entre alternativas de uma questão — não são necessariamente fronteiras
linguísticas reconhecidas pelo modelo. Quando essas informações são removidas
antes do processamento, o segmentador precisa tentar inferi-las novamente.

#### Tokenização

Divide a sentença em unidades de superfície. Pontuação costuma ser separada das
palavras, mas contrações exigem representação adicional.

Em português, `do` é um token de superfície que corresponde a duas palavras
sintáticas:

```text
do → de + o
```

O CoNLL-U representa essa situação com uma linha de intervalo para o token de
superfície e linhas individuais para as palavras sintáticas.

#### Lematização

Associa cada palavra à sua forma de dicionário:

```text
examinou → examinar
médicos  → médico
foram    → ir ou ser, conforme o contexto
```

A lematização depende do contexto. Formas ambíguas podem receber análises
diferentes em sentenças diferentes.

#### Etiquetagem gramatical e morfológica

A ferramenta atribui uma classe gramatical universal (`UPOS`) e, quando o
treebank fornece essa informação, uma classe específica do idioma (`XPOS`).
Também pode atribuir traços como:

```text
Gender=Masc|Number=Sing
Mood=Ind|Tense=Past|VerbForm=Fin
```

#### Parsing de dependências

Depois que as palavras foram identificadas e classificadas, o parser escolhe o
núcleo de cada palavra e o rótulo da relação. O resultado básico deve formar uma
árvore dirigida com uma raiz.

Modelos modernos tratam essa tarefa como um problema estatístico: calculam quais
ligações são mais prováveis considerando as palavras e seu contexto. A árvore é
uma predição do modelo, não uma descrição infalível da sentença.

## O que é CoNLL-U

**CoNLL-U** é um formato textual tabular definido pelo projeto Universal
Dependencies. O arquivo é codificado em UTF-8, cada sentença é separada por uma
linha vazia e cada palavra sintática ocupa uma linha com dez colunas separadas
por tabulação.

As dez colunas são:

| Coluna | Nome | Conteúdo |
|---:|---|---|
| 1 | `ID` | Posição da palavra na sentença |
| 2 | `FORM` | Forma encontrada no texto |
| 3 | `LEMMA` | Forma de dicionário |
| 4 | `UPOS` | Classe gramatical universal |
| 5 | `XPOS` | Classe gramatical específica do idioma |
| 6 | `FEATS` | Traços morfológicos |
| 7 | `HEAD` | ID do núcleo sintático; `0` indica a raiz |
| 8 | `DEPREL` | Relação de dependência básica |
| 9 | `DEPS` | Relações de dependência aprimoradas |
| 10 | `MISC` | Informações adicionais, como espaçamento |

O caractere `_` representa uma informação ausente ou não preenchida.

### Exemplo completo

```conllu
# sent_id = exemplo-1
# text = O médico examinou o paciente.
1	O	o	DET	_	Definite=Def|Gender=Masc|Number=Sing|PronType=Art	2	det	_	_
2	médico	médico	NOUN	_	Gender=Masc|Number=Sing	3	nsubj	_	_
3	examinou	examinar	VERB	_	Mood=Ind|Number=Sing|Person=3|Tense=Past|VerbForm=Fin	0	root	_	_
4	o	o	DET	_	Definite=Def|Gender=Masc|Number=Sing|PronType=Art	5	det	_	_
5	paciente	paciente	NOUN	_	Gender=Masc|Number=Sing	3	obj	_	SpaceAfter=No
6	.	.	PUNCT	_	_	3	punct	_	_
```

Nesse exemplo:

- `examinou` é a raiz porque possui `HEAD = 0` e `DEPREL = root`;
- `médico` aponta para o verbo como `nsubj`;
- `paciente` aponta para o verbo como `obj`;
- os artigos apontam para seus substantivos como `det`; e
- `SpaceAfter=No` informa que não havia espaço entre `paciente` e o ponto.

### Comentários e metadados

Linhas iniciadas por `#` armazenam metadados. Para cada sentença, os campos mais
importantes são:

```text
# sent_id = identificador-unico
# text = texto original da sentença
```

Também podem existir marcadores de documento e parágrafo, como `# newdoc` e
`# newpar`. Projetos podem acrescentar outros comentários para preservar
proveniência, campo de origem, questão, alternativa ou versão do processamento.

### Tokens com múltiplas palavras sintáticas

Uma contração pode ser representada assim:

```conllu
1-2	Do	_	_	_	_	_	_	_	_
1	De	de	ADP	_	_	3	case	_	_
2	o	o	DET	_	Definite=Def|Gender=Masc|Number=Sing|PronType=Art	3	det	_	_
3	paciente	paciente	NOUN	_	Gender=Masc|Number=Sing	4	obl	_	_
```

A linha `1-2` representa o token de superfície `Do`. As linhas `1` e `2`
representam as palavras sintáticas `De` e `o`, que participam da árvore.

## Como interpretar uma anotação

Uma leitura básica pode seguir esta ordem:

1. conferir `# text` para conhecer a sentença analisada;
2. localizar a palavra com `HEAD = 0` e `DEPREL = root`;
3. seguir `HEAD` para descobrir de qual palavra cada token depende;
4. interpretar `DEPREL` para entender a função da ligação;
5. consultar `UPOS`, `LEMMA` e `FEATS` para a análise morfológica; e
6. verificar `MISC` e linhas de intervalo para reconstruir o texto corretamente.

Visualizadores de dependências podem transformar essas colunas em diagramas,
mas o arquivo CoNLL-U permanece a representação principal e auditável.

## Avaliação de parsers

Duas métricas frequentes para parsing de dependências são:

- **UAS — Unlabeled Attachment Score:** proporção de palavras cujo núcleo foi
  previsto corretamente, ignorando o rótulo da relação;
- **LAS — Labeled Attachment Score:** proporção de palavras cujo núcleo e cuja
  relação foram previstos corretamente.

Também existem métricas para segmentação, tokenização, lemas, classes
gramaticais e traços morfológicos.

Resultados publicados para um modelo normalmente são medidos no conjunto de
teste do treebank usado em sua construção. Um resultado alto nesse conjunto não
garante o mesmo desempenho em outro domínio. Textos médicos podem conter
terminologia, abreviações, unidades, símbolos, enumerações e estruturas pouco
frequentes em textos jornalísticos ou de uso geral.

## Limitações importantes

### A anotação é automática

O UDPipe produz hipóteses linguísticas. Ele pode errar:

- limites de sentença;
- separação de tokens;
- lemas;
- classes gramaticais;
- traços morfológicos;
- núcleos; e
- rótulos de dependência.

Um arquivo estruturalmente válido como CoNLL-U ainda pode conter análises
linguisticamente incorretas.

### Erros se propagam entre etapas

Se duas sentenças forem fundidas na segmentação, o parser receberá uma única
sequência e construirá uma única árvore. Se um sinal de pontuação permanecer
preso a uma palavra, o lema, a classe e as dependências também podem ser
afetados.

Por isso, a qualidade da preparação textual e da segmentação é tão importante
quanto a qualidade do parser.

### O domínio do treinamento importa

Um modelo aprende padrões dos treebanks e textos usados em seu treinamento. A
qualidade deve ser verificada no domínio de interesse, preferencialmente com uma
amostra representativa revisada manualmente.

### Validade formal não é fidelidade textual

Um validador pode confirmar que existem dez colunas, uma raiz e identificadores
válidos. Isso não demonstra que:

- todo o texto de origem foi preservado;
- nenhuma unidade foi fundida ou descartada;
- a árvore está linguisticamente correta; ou
- todas as questões esperadas estão presentes.

Validação estrutural, comparação com a fonte e revisão linguística são etapas
complementares.

## Papel no projeto Revalida

No contexto do projeto, os tipos de arquivo possuem funções diferentes:

```text
PDF original
    ↓ extração e estruturação
CSV de questões
    ↓ definição da unidade de análise e preparação textual
UDPipe
    ↓ segmentação, tokenização, morfologia e sintaxe
CoNLL-U
    ↓
análises linguísticas e experimentos
```

- Os **PDFs** são a evidência original das provas.
- Os **CSVs** são a principal representação estruturada das questões.
- Os **CoNLL-U** são dados derivados produzidos pelo processamento linguístico.

O CoNLL-U não substitui o texto estruturado nem corrige problemas presentes na
entrada. Ele acrescenta uma camada de análise linguística que deve permanecer
rastreável até a questão e o arquivo de origem.

## Boas práticas para trabalhar com esse tipo de dado

- Definir antes do processamento qual é a unidade de análise.
- Preservar fronteiras conhecidas entre documentos, questões e campos.
- Manter separadas as versões original e preparada do texto.
- Registrar modelo, versão, parâmetros, data, código e entradas da execução.
- Não sobrescrever fontes ou resultados anteriores durante a geração.
- Usar identificadores estáveis para ligar sentenças às questões.
- Comparar o texto reconstruído do CoNLL-U com o texto de entrada.
- Executar o validador oficial de Universal Dependencies.
- Revisar manualmente uma amostra representativa do domínio.
- Tratar análises automáticas como predições, não como anotações de referência.

## Referências

- [Universal Dependencies](https://universaldependencies.org/)
- [Especificação do formato CoNLL-U](https://universaldependencies.org/format.html)
- [Relações de dependência de Universal Dependencies](https://universaldependencies.org/u/dep/)
- [Validação de arquivos UD](https://universaldependencies.org/contributing/validation.html)
- [UDPipe 2](https://ufal.mff.cuni.cz/udpipe/2)
- [Modelos UDPipe 2](https://ufal.mff.cuni.cz/udpipe/2/models)
- [UDPipe 2.0 Prototype at CoNLL 2018 UD Shared Task](https://aclanthology.org/K18-2020/)
- [UD Portuguese Porttinari](https://universaldependencies.org/treebanks/pt_porttinari/index.html)
