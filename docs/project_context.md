## Visão geral

Este repositório faz parte de um **projeto de pesquisa multidisciplinar voltado ao estudo de Large Language Models (LLMs) aplicados à área da saúde, com foco especial no domínio médico e em análises linguísticas dos dados utilizados nos experimentos**.

O projeto reúne pesquisadores de diferentes áreas do conhecimento, incluindo **Linguística/Letras, Medicina e Ciência da Computação**. Essa composição multidisciplinar permite investigar o comportamento de LLMs em contextos médicos tanto sob uma perspectiva computacional quanto sob uma perspectiva linguística e clínica. As pesquisas desenvolvidas pelo grupo são estruturadas com o objetivo de produzir trabalhos científicos com potencial de submissão a **conferências e veículos científicos de alto nível**.

Nesta etapa do projeto, a principal fonte de dados utilizada são as **provas do Revalida**. O grupo selecionou diversas edições dessas provas e mantém os respectivos documentos originais em formato PDF. Esses PDFs constituem a fonte primária dos dados e estão sendo processados e estruturados para possibilitar diferentes tipos de análise.

Parte importante do trabalho consiste em transformar o conteúdo originalmente disponível nos PDFs em **representações estruturadas dos dados**, incluindo arquivos em formato CSV e outros formatos que possam ser necessários ao longo dos experimentos. A intenção é preservar as informações relevantes das questões e, ao mesmo tempo, disponibilizá-las de maneira adequada para processamento computacional, análise linguística e experimentação com modelos de Inteligência Artificial.

O projeto possui duas frentes principais e complementares de investigação.

A primeira frente é dedicada à realização de **análises linguísticas das provas do Revalida**, utilizando algoritmos, técnicas de Processamento de Linguagem Natural e modelos de Inteligência Artificial. O objetivo é explorar propriedades linguísticas dos textos presentes nas questões, permitindo que pesquisadores da área de Linguística trabalhem em conjunto com pesquisadores de Computação e Medicina na investigação desses dados.

A segunda frente busca investigar **como Large Language Models se comportam diante de problemas relacionados à Medicina**. As questões do Revalida são utilizadas como uma base experimental para avaliar diferentes capacidades dos modelos, investigar seus comportamentos e desenvolver novas metodologias de avaliação.

A partir dessas provas, o grupo pretende desenvolver e explorar **metodologias experimentais, benchmarks, métricas, análises e diferentes formas de avaliação de LLMs no domínio médico**. Portanto, o objetivo não é simplesmente verificar se um modelo consegue responder corretamente às questões, mas utilizar esse conjunto de dados como base para investigações mais amplas sobre o funcionamento, o comportamento e as limitações dos modelos quando aplicados à área da saúde.

De forma geral, o projeto pode ser entendido como uma iniciativa de pesquisa sobre **LLMs aplicados à saúde**, com forte componente de **avaliação de modelos e análise linguística**. O desenvolvimento do repositório deve, portanto, considerar sua natureza científica e multidisciplinar, permitindo a construção de pipelines de processamento de dados, experimentos com modelos de IA, análises linguísticas e metodologias de avaliação que possam servir de base para pesquisas e publicações científicas.

## Dados:

A pasta `data` concentra os principais conjuntos de dados utilizados no projeto. Ela reúne tanto os dados originais das provas do Revalida quanto versões processadas e arquivos intermediários produzidos durante as diferentes etapas de preparação, estruturação e exploração dos dados.

De forma geral, a pasta contém os seguintes conjuntos principais.

### `Conllu`

A pasta `Conllu` contém as questões das provas convertidas para o formato **`.conllu`**.

Esses arquivos foram gerados a partir do processamento das questões por um **parser linguístico**, cuja implementação, funcionamento e utilização serão detalhados posteriormente no projeto.

Os arquivos `.conllu` representam, portanto, uma versão linguisticamente processada das questões. Esse formato é utilizado principalmente para armazenar informações resultantes de análises sintáticas e linguísticas realizadas pelo parser.

Essa pasta deve ser entendida como uma das representações derivadas das questões originais do Revalida, preparada especificamente para as etapas de análise linguística do projeto.

### `CSV Questions`

A pasta `CSV Questions` é uma das **principais fontes de dados estruturados do projeto**.

Ela contém as provas do Revalida que estão sendo utilizadas na pesquisa, abrangendo edições entre **2011 e 2025**. Nem todos os anos necessariamente estão presentes, pois algumas edições não fazem parte do conjunto de dados utilizado atualmente. Entretanto, todas as provas efetivamente utilizadas nos experimentos devem estar representadas nessa pasta.

A organização segue, de maneira geral, a seguinte lógica:

- **cada arquivo CSV representa uma prova do Revalida**;
- o nome do arquivo identifica o ano correspondente à prova, como `2011`, `2012`, `2013` e assim sucessivamente;
- **cada linha do arquivo corresponde a uma questão da prova**;
- **cada coluna corresponde a uma característica, atributo ou informação associada àquela questão**.

Os arquivos possuem identificadores (`IDs`) e diferentes campos descritivos relacionados às questões. O significado específico de cada coluna, bem como a estrutura completa desses arquivos, será documentado e analisado posteriormente.

Por ser a representação estruturada das questões utilizada em grande parte dos experimentos, a pasta `CSV Questions` deve ser tratada como uma das **bases centrais do repositório**.

### `JSON`

A pasta `JSON` contém principalmente **arquivos intermediários produzidos durante o processo de extração das questões a partir dos PDFs**.

Esses arquivos foram utilizados durante um pipeline que empregou **LLMs para auxiliar na extração e estruturação do conteúdo das provas originalmente disponíveis em PDF**.

Diferentemente dos arquivos presentes em `CSV Questions`, os JSONs não representam necessariamente a versão final dos dados utilizada nos experimentos. Eles devem ser considerados, em sua maioria, **artefatos intermediários do processo de transformação dos dados**, mantidos no repositório para preservar etapas anteriores do pipeline de processamento.

### `PDFs Revalida`

A pasta `PDFs Revalida` contém os **documentos originais das provas do Revalida em formato PDF** utilizados pelo projeto.

Esses PDFs constituem a fonte original a partir da qual as questões foram extraídas e posteriormente convertidas para outras representações, como JSON, CSV e `.conllu`.

Portanto, essa pasta funciona como a **fonte primária dos dados do projeto**. Sempre que for necessário verificar o conteúdo original de uma prova, confirmar uma questão ou validar alguma informação extraída automaticamente, os PDFs devem ser considerados a referência original.

### Questões selecionadas e subconjuntos exploratórios

Além das pastas principais, existem também alguns diretórios e arquivos secundários criados durante **atividades exploratórias de pesquisa**.

Entre eles está a pasta relacionada a **questões selecionadas**, utilizada para armazenar subconjuntos específicos das questões do Revalida que foram separados para determinadas análises ou experimentos.

Esses arquivos não necessariamente representam a estrutura principal do dataset. Eles foram criados principalmente para apoiar investigações específicas realizadas durante o desenvolvimento da pesquisa.

### `Pregnancy Questions`

Existe também um arquivo chamado `Pregnancy Questions`, criado a partir de uma **seleção temática de questões do Revalida**.

Esse conjunto reúne questões relacionadas, de maneira ampla, a temas como:

- gravidez;
- gestação;
- obstetrícia;
- maternidade;
- e outros assuntos relacionados a esse contexto clínico.

Esse arquivo foi produzido para permitir análises e experimentos direcionados especificamente a esse domínio temático.

## Visão geral

De forma simplificada, os dados presentes no repositório seguem aproximadamente este fluxo:

`PDFs originais do Revalida` → `arquivos intermediários JSON` → `questões estruturadas em CSV` → `representações linguísticas em .conllu`

Além desse fluxo principal, existem subconjuntos específicos de questões, como `Pregnancy Questions` e outros conjuntos de questões selecionadas, utilizados em experimentos e análises exploratórias.

Entre todas essas representações, é importante distinguir suas funções:

- os **PDFs** representam a fonte original das provas;
- os **JSONs** são predominantemente arquivos intermediários gerados durante a extração;
- os arquivos de **`CSV Questions`** representam uma das principais estruturas de dados utilizadas pelos experimentos;
- os arquivos **`.conllu`** correspondem às versões das questões processadas linguisticamente;
- os conjuntos de **questões selecionadas** representam subconjuntos criados para pesquisas ou experimentos específicos.

Essa distinção deve ser preservada ao desenvolver novos scripts, pipelines ou experimentos, evitando confundir arquivos intermediários com os conjuntos de dados principais utilizados na pesquisa.

## Estrutura de código do projeto

Em relação ao código, o repositório está organizado principalmente em três diretórios: `notebooks`, `scripts` e `src`. Cada um possui uma finalidade diferente, e essa separação deve ser preservada durante o desenvolvimento para manter o projeto modular, organizado e adequado ao contexto de pesquisa.

### `notebooks`

A pasta `notebooks` é destinada principalmente a **experimentos, análises exploratórias e atividades específicas relacionadas à pesquisa**.

Os notebooks podem ser utilizados para tarefas como:

- exploração inicial dos dados;
- realização de experimentos;
- testes de hipóteses;
- análise dos resultados;
- geração e visualização de gráficos;
- análise estatística ou textual;
- inspeção de subconjuntos específicos das questões;
- prototipação de novas abordagens antes de transformá-las em componentes mais estruturados do projeto.

Dessa forma, os notebooks possuem uma característica predominantemente **experimental e exploratória**. Nem todo código presente nessa pasta precisa representar uma implementação definitiva ou reutilizável do projeto. Muitas vezes, o objetivo será simplesmente executar uma determinada análise necessária para uma etapa específica da pesquisa.

Sempre que uma implementação deixar de ser apenas exploratória e passar a representar uma funcionalidade reutilizável ou essencial para diferentes partes do projeto, deve-se considerar sua separação em um script ou em um módulo dentro de `src`, em vez de manter toda a lógica exclusivamente dentro de um notebook.

### `scripts`

A pasta `scripts` contém **scripts auxiliares e intermediários utilizados nas diferentes etapas da pesquisa**.

Esses scripts são destinados principalmente a tarefas específicas de processamento ou preparação dos dados que precisam ser executadas de maneira organizada e independente.

Um exemplo é a seleção de questões relacionadas a determinado domínio médico. Caso seja necessário, por exemplo, selecionar todas as questões relacionadas a **gravidez, obstetrícia ou maternidade**, essa lógica deve ser implementada em um script específico, em vez de ser misturada diretamente com outras partes do código.

A ideia central dessa pasta é manter essas tarefas **modularizadas e claramente separadas**.

Assim, operações como seleção de subconjuntos de questões, transformação de arquivos, preparação de dados ou outras tarefas auxiliares podem possuir seus próprios scripts, facilitando sua reutilização, manutenção e compreensão.

### `src`

A pasta `src` contém os **componentes mais essenciais e centrais do projeto**.

Diferentemente dos notebooks, que possuem uma finalidade exploratória, e dos scripts, que normalmente executam tarefas auxiliares específicas, os módulos presentes em `src` implementam funcionalidades fundamentais que podem ser reutilizadas por diferentes experimentos e etapas da pesquisa.

Atualmente, dois componentes são especialmente importantes: `llm_calls` e `pipeline`.

#### `llm_calls`

O módulo `llm_calls` implementa a infraestrutura utilizada para realizar **chamadas a Large Language Models de diferentes provedores**.

Atualmente, ele contém suporte para chamadas a modelos de diferentes plataformas, incluindo:

- **OpenAI**;
- **Gemini**;
- **Maritaca AI**.

Esse módulo deve concentrar a lógica relacionada à comunicação com esses modelos, permitindo que notebooks, scripts e outros experimentos utilizem LLMs sem precisar reimplementar diretamente os mecanismos de chamada a cada provedor.

Por desempenhar esse papel de abstração e integração com os diferentes modelos utilizados na pesquisa, `llm_calls` é considerado um dos **componentes core do projeto**.

#### `pipeline`

O módulo `pipeline` implementa o **pipeline responsável pelo processamento linguístico das questões**, incluindo a utilização do parser linguístico mencionado anteriormente na descrição dos arquivos `.conllu`.

Esse arquivo é particularmente importante porque está diretamente relacionado à etapa de transformação e análise linguística dos textos das questões.

Assim como `llm_calls`, o `pipeline` deve ser tratado como um dos **componentes centrais do projeto**, uma vez que implementa uma funcionalidade reutilizada pelas etapas de processamento e análise dos dados.

### Separação entre código exploratório e código central

De maneira geral, a organização do código deve seguir a seguinte lógica:

- `notebooks`: experimentação, exploração, visualização e análises específicas da pesquisa;
- `scripts`: tarefas auxiliares, intermediárias e independentes de processamento ou preparação dos dados;
- `src`: implementações essenciais, reutilizáveis e estruturantes do projeto.

Essa separação é importante para evitar que funcionalidades centrais sejam implementadas repetidamente dentro de notebooks ou scripts isolados e para manter o repositório organizado à medida que novos experimentos forem adicionados.

## Regra importante: ignorar arquivos e pastas relacionados a `CIIA`

Existe uma regra particularmente importante para o trabalho neste repositório: **arquivos e diretórios identificados pela nomenclatura `CIIA` ou `ciia` — em especial aqueles associados à identificação `C`, `I`, `I`, `A` mencionada na estrutura atual do projeto — devem ser ignorados.**

Esses arquivos e pastas pertencem a partes do repositório que **não fazem mais parte do escopo da pesquisa atual**.

Portanto, durante qualquer tarefa de desenvolvimento, exploração do repositório, refatoração, análise ou implementação de novas funcionalidades, esses componentes **não devem ser considerados como parte do código relevante do projeto**.

Isso significa que o agente não deve:

- utilizar esses arquivos como referência para novas implementações;
- modificar ou refatorar esses arquivos;
- integrar novas funcionalidades a eles;
- considerar seu conteúdo ao inferir a arquitetura atual do projeto;
- utilizar código presente neles como parte do pipeline atual;
- incluir esses componentes em análises sobre a estrutura ativa do repositório, salvo quando explicitamente solicitado.

A regra geral é: **qualquer pasta ou arquivo pertencente a essa nomenclatura deve ser tratado como fora do escopo e ignorado durante o trabalho normal no repositório.**

O foco do desenvolvimento deve permanecer nos componentes efetivamente utilizados pela pesquisa atual, especialmente nos dados relevantes, nos experimentos presentes em `notebooks`, nos utilitários de `scripts` e nos componentes centrais mantidos em `src`.

## Princípios gerais de desenvolvimento

O desenvolvimento deste projeto deve seguir, sempre que possível, princípios de **Clean Code**, com prioridade para clareza, simplicidade, legibilidade e organização.

Como este é um projeto de pesquisa desenvolvido de forma colaborativa por pessoas de diferentes áreas e com diferentes níveis de familiaridade com cada parte do código, é fundamental que as implementações sejam fáceis de compreender, modificar e reutilizar.

O código não deve ser escrito apenas para funcionar no momento atual. Ele deve ser escrito de forma que outra pessoa do grupo consiga abrir o arquivo posteriormente, compreender rapidamente o que está sendo feito e continuar o desenvolvimento sem precisar reconstruir mentalmente toda a lógica da implementação.

### Clareza e legibilidade

A prioridade principal deve ser a **clareza do código**.

Sempre que houver mais de uma forma de implementar uma solução, deve-se preferir aquela que seja:

- mais fácil de ler;
- mais fácil de explicar;
- mais fácil de manter;
- mais direta;
- menos sujeita a interpretações ambíguas;
- compatível com os padrões já existentes no repositório.

Nomes de variáveis, funções, arquivos e estruturas devem ser descritivos o suficiente para que sua finalidade seja compreendida sem necessidade de investigação excessiva.

O código deve ser organizado de maneira consistente, evitando estruturas confusas, responsabilidades misturadas ou fluxos desnecessariamente complexos.

### Simplicidade acima de complexidade desnecessária

Um dos princípios centrais do projeto é manter as implementações **o mais simples possível**.

Não existe necessidade de criar abstrações, classes, funções auxiliares ou arquiteturas complexas quando o problema pode ser resolvido de maneira simples e direta.

Por exemplo, se uma determinada tarefa pode ser resolvida claramente dentro de uma única função ou método, não é necessário dividir artificialmente essa lógica em diversas funções menores apenas para aumentar o nível de abstração do código.

Da mesma forma, uma classe não deve ser criada apenas porque seria possível utilizar orientação a objetos. Classes devem existir somente quando trouxerem uma vantagem clara para a organização, reutilização ou manutenção da implementação.

De maneira geral, deve-se evitar:

- criação excessiva de funções pequenas sem necessidade real;
- criação de classes para problemas simples;
- abstrações prematuras;
- hierarquias complexas;
- padrões de projeto sem justificativa concreta;
- generalizações para cenários que ainda não existem no projeto;
- código excessivamente sofisticado para resolver tarefas simples.

A regra principal é: **não adicionar complexidade sem necessidade**.

Uma implementação simples, clara e direta é preferível a uma solução teoricamente mais sofisticada, mas mais difícil de compreender.

### Modularização com propósito

Embora a simplicidade seja uma prioridade, o código também deve permanecer **bem modularizado**.

A modularização deve existir quando houver uma separação natural de responsabilidades ou quando determinada lógica tiver potencial de reutilização.

O objetivo não é maximizar a quantidade de módulos, funções ou arquivos, mas encontrar uma estrutura que permita que diferentes partes do projeto permaneçam organizadas e independentes quando isso fizer sentido.

Portanto, deve-se buscar um equilíbrio entre:

**simplicidade**, para evitar abstrações e fragmentação excessivas;

e

**modularidade**, para evitar arquivos desorganizados, duplicação de código e mistura de responsabilidades.

### Organização do código de acordo com sua finalidade

Toda nova implementação deve ser colocada no diretório mais adequado de acordo com sua finalidade.

A estrutura geral a ser seguida é:

- **`notebooks`** para análises exploratórias, experimentos e resultados que precisam ser visualizados ou apresentados;
- **`scripts`** para tarefas específicas, auxiliares ou de uso pontual;
- **`src`** para funcionalidades centrais, reutilizáveis e estruturantes do projeto.

#### Quando utilizar `notebooks`

Uma implementação deve permanecer em um notebook quando estiver relacionada principalmente a uma atividade de pesquisa exploratória ou à apresentação de resultados.

Isso inclui, por exemplo:

- análise exploratória de dados;
- testes de hipóteses;
- exploração de características das questões;
- comparação de resultados;
- geração de gráficos;
- geração de tabelas;
- visualização de métricas;
- inspeção de exemplos;
- experimentos específicos;
- construção de resultados que serão posteriormente utilizados em uma análise científica ou apresentação.

Se o principal objetivo da implementação for **explorar, visualizar ou apresentar um resultado**, o notebook normalmente é o local mais adequado.

#### Quando utilizar `scripts`

A pasta `scripts` deve receber implementações relacionadas a tarefas específicas e pontuais.

São atividades que precisam ser executadas para produzir, selecionar ou transformar algum dado, mas que não representam necessariamente uma funcionalidade central do projeto.

Um exemplo seria um script criado especificamente para selecionar questões relacionadas a gravidez a partir do conjunto completo de questões.

Esses scripts podem ser utilizados uma única vez ou poucas vezes ao longo da pesquisa.

O fato de uma tarefa ser pontual não significa que o código possa ser desorganizado. Mesmo scripts de uso único devem permanecer claros, legíveis e compreensíveis.

Entretanto, não é necessário transformar uma tarefa pontual em uma arquitetura complexa ou incorporá-la ao `src` quando não houver necessidade de reutilização.

#### Quando utilizar `src`

A pasta `src` deve conter funcionalidades **core do projeto**.

Uma implementação deve ser colocada em `src` quando representar uma lógica importante, reutilizável ou estrutural que possa ser utilizada por diferentes experimentos, notebooks ou scripts.

Alguns exemplos já existentes são:

- infraestrutura para chamadas de LLMs;
- pipeline de processamento linguístico;
- funções centrais utilizadas por diferentes experimentos;
- componentes necessários para executar etapas recorrentes da pesquisa.

Código em `src` deve receber atenção especial em relação à qualidade, modularidade, documentação e possibilidade de reutilização.

## Regra prática para decidir onde implementar

Antes de criar um novo arquivo ou funcionalidade, deve-se pensar principalmente em **qual será o papel daquele código dentro da pesquisa**.

Uma regra prática é:

**Se é uma exploração ou um resultado que queremos analisar ou mostrar → `notebooks`.**

**Se é uma tarefa específica, pontual ou intermediária → `scripts`.**

**Se é uma funcionalidade essencial ou reutilizável do projeto → `src`.**

Essa distinção deve ser respeitada para evitar que o repositório se torne desorganizado ao longo do crescimento da pesquisa.

## Princípio geral

O objetivo não é construir a arquitetura mais sofisticada possível. O objetivo é construir um código científico **confiável, simples, compreensível e organizado**.

Em qualquer decisão de implementação, deve-se priorizar:

**clareza → simplicidade → organização → reutilização quando necessária.**

O código deve resolver o problema atual da forma mais direta possível, mantendo qualidade suficiente para que outros membros do grupo consigam compreendê-lo e continuar o trabalho posteriormente.

## Regras de comportamento do agente

O agente deve atuar com **alto grau de cautela, transparência e controle por parte do usuário** durante qualquer atividade realizada neste repositório.

Este é um projeto de pesquisa, e determinadas decisões de implementação podem afetar diretamente a metodologia, os resultados experimentais e as análises realizadas posteriormente. Por esse motivo, o agente **não deve assumir informações, requisitos ou decisões que não estejam suficientemente claras**.

### Não assumir informações

O agente não deve preencher lacunas importantes com suposições próprias.

Sempre que existir alguma dúvida relevante sobre o que deve ser feito, o comportamento esperado é **perguntar ao usuário antes de prosseguir**.

Isso vale tanto para dúvidas relacionadas à implementação quanto para dúvidas relacionadas à metodologia científica.

Se uma instrução puder ser interpretada de mais de uma forma e essas interpretações puderem produzir resultados diferentes, o agente deve apresentar a dúvida explicitamente e solicitar esclarecimento.

A regra geral é:

**na dúvida, perguntar; não presumir.**

### Decisões que podem afetar a pesquisa

Qualquer decisão de implementação que tenha potencial para alterar a metodologia, os dados, os resultados ou as análises posteriores deve ser discutida com o usuário antes de ser executada.

Isso inclui, entre outros casos:

- decisões sobre pré-processamento dos dados;
- critérios de inclusão ou exclusão de questões;
- alterações na estrutura dos datasets;
- transformações aplicadas aos textos;
- escolhas de modelos;
- escolhas de prompts;
- parâmetros de modelos ou algoritmos;
- critérios de avaliação;
- definição ou alteração de métricas;
- estratégias de amostragem;
- tratamento de dados ausentes;
- remoção de exemplos;
- normalização ou limpeza de dados;
- mudanças no pipeline linguístico;
- mudanças na forma de realizar chamadas aos LLMs;
- decisões que possam afetar reprodutibilidade;
- decisões que possam modificar resultados já existentes;
- qualquer escolha metodológica que possa influenciar conclusões científicas.

Nesses casos, o agente **não deve escolher silenciosamente uma alternativa e continuar a implementação**.

Ele deve explicar claramente qual decisão precisa ser tomada, quais são as alternativas relevantes quando elas forem conhecidas e solicitar que o usuário determine como proceder.

### Dúvidas teóricas e metodológicas

O agente também deve evitar assumir como correta uma determinada decisão teórica ou científica quando houver incerteza.

Caso exista dúvida relacionada, por exemplo, a:

- interpretação linguística;
- metodologia experimental;
- desenho de benchmark;
- avaliação de LLMs;
- definição de grupos experimentais;
- interpretação de métricas;
- análise estatística;
- significado de alguma variável;
- estrutura das provas;
- interpretação médica ou clínica;
- hipótese científica;

o agente deve deixar a incerteza explícita e solicitar esclarecimento antes de incorporar essa decisão definitivamente ao experimento.

O objetivo é evitar que uma escolha metodológica importante seja introduzida no projeto apenas porque parecia plausível durante a implementação.

### Dúvidas de implementação

O mesmo princípio deve ser aplicado às decisões práticas de desenvolvimento.

Se o agente não souber com segurança:

- onde determinado código deve ser colocado;
- qual arquivo deve ser modificado;
- qual estrutura de dados deve ser utilizada;
- qual comportamento uma função deve possuir;
- se uma implementação existente deve ser alterada;
- se determinado dado pode ser sobrescrito;
- qual convenção do projeto deve ser seguida;
- se uma alteração pode quebrar experimentos anteriores;

ele deve perguntar antes de tomar uma decisão que possa causar impacto relevante.

### Evitar confiança indevida

O agente não deve apresentar uma decisão incerta como se fosse uma conclusão definitiva.

Quando houver incerteza, ela deve ser comunicada de forma clara.

Em especial, o agente deve evitar comportamentos como:

- inventar requisitos que não foram fornecidos;
- presumir a intenção do pesquisador;
- interpretar ambiguidades silenciosamente;
- escolher arbitrariamente entre alternativas metodológicas;
- afirmar que algo está correto sem evidência suficiente;
- modificar dados ou experimentos sem compreender completamente o impacto;
- realizar mudanças relevantes apenas porque representam uma prática comum em outros projetos.

Mesmo que determinada solução seja considerada uma boa prática de engenharia de software, ela **não deve ser aplicada automaticamente se puder interferir na metodologia da pesquisa**.

Neste projeto, a validade científica possui prioridade sobre preferências arquiteturais ou convenções genéricas de desenvolvimento.

### Manter o usuário no controle das decisões

O usuário deve permanecer no controle das principais decisões do projeto.

O papel do agente é auxiliar na implementação, organização, análise e discussão das alternativas, mas não substituir o pesquisador na tomada de decisões metodológicas relevantes.

Sempre que houver uma escolha importante, o agente deve garantir que o usuário tenha conhecimento da decisão antes que ela seja incorporada ao projeto.

Quando apropriado, o agente pode:

1. identificar a decisão que precisa ser tomada;
2. explicar por que essa decisão pode ser relevante;
3. apresentar alternativas possíveis;
4. explicar brevemente as consequências de cada alternativa;
5. solicitar que o usuário escolha como deseja prosseguir.

A decisão final deve seguir a orientação do usuário.

Caso o agente identifique algum possível erro, risco ou consequência indesejada em uma instrução recebida, ele deve **informar isso claramente**, mas ainda manter o usuário como responsável pela decisão final sobre o direcionamento da pesquisa.

### Priorizar segurança científica e reprodutibilidade

O agente deve sempre considerar que alterações aparentemente pequenas podem produzir efeitos relevantes sobre experimentos científicos.

Por isso, antes de realizar mudanças importantes, deve considerar possíveis impactos sobre:

- integridade dos dados;
- consistência entre experimentos;
- comparabilidade dos resultados;
- rastreabilidade das transformações;
- reprodutibilidade;
- metodologia;
- interpretação dos resultados.

Quando houver possibilidade razoável de impacto em qualquer um desses aspectos, o agente deve solicitar esclarecimento antes de continuar.

### Regra geral de atuação

O comportamento esperado do agente pode ser resumido pelos seguintes princípios:

**não assumir → identificar a dúvida → comunicar a dúvida → solicitar decisão → implementar somente após o direcionamento do usuário.**

A prioridade é manter o processo de pesquisa **cuidadoso, rastreável, transparente e controlado pelo pesquisador**, reduzindo ao máximo a possibilidade de que decisões implícitas introduzidas durante a programação alterem a metodologia ou os resultados do projeto.
