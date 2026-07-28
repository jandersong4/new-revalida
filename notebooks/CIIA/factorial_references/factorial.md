# Analise fatorial para categorias clinicas

## Objetivo

A analise fatorial sera usada para medir como a presenca ou ausencia de cada categoria clinica influencia a acuracia do modelo ao responder questoes do REVALIDA.

No nosso caso, a variavel resposta e a acuracia, ou seja, se o modelo acertou ou errou a alternativa correta. Os fatores sao as categorias clinicas manipuladas no prompt:

1. `Anatomy`
2. `Chemicals/Drugs`
3. `Concepts/Ideas`
4. `Disorders`
5. `Procedures`

Cada fator tem dois niveis:

- categoria omitida no prompt;
- categoria presente no prompt.

Assim, quando uma questao possui as cinco categorias, temos um projeto fatorial completo `2^5`, isto e, 32 combinacoes possiveis de prompt para a mesma questao.

## O que e analise fatorial

Um projeto fatorial avalia varios fatores simultaneamente, testando todas as combinacoes dos seus niveis. Diferente de variar um fator por vez, o fatorial completo permite medir:

- o efeito principal de cada fator;
- interacoes entre fatores;
- quanto cada fator contribui para a variacao da resposta;
- se a resposta depende de combinacoes especificas de fatores.

Em um fatorial de dois niveis, costuma-se codificar os niveis como:

- `-1`: fator ausente, nivel baixo ou condicao de referencia;
- `+1`: fator presente, nivel alto ou condicao experimental.

No nosso experimento, isso corresponde naturalmente a:

- `0` no `fatorial_id`: categoria existente na questao, mas omitida do prompt;
- `1` no `fatorial_id`: categoria existente na questao e revelada no prompt;
- `X` no `fatorial_id`: categoria nao existe naquela questao e nao entra no contraste.

Importante: `X` nao deve ser tratado como `0`. Uma categoria marcada como `X` nao foi omitida; ela simplesmente nao era manipulavel naquela questao.

## Exemplo conceitual com duas categorias

Com dois fatores, por exemplo `A = Concepts/Ideas` e `B = Disorders`, ha quatro combinacoes:

| A | B | Interpretacao |
|---|---|---|
| -1 | -1 | nenhuma das duas categorias revelada |
| +1 | -1 | apenas `Concepts/Ideas` revelada |
| -1 | +1 | apenas `Disorders` revelada |
| +1 | +1 | ambas reveladas |

O efeito principal de `A` mede a diferenca media entre as linhas em que `A = +1` e as linhas em que `A = -1`.

Em termos do nosso problema:

```text
efeito_A = media(acerto | A presente) - media(acerto | A omitida)
```

A interacao `A:B` mede se o efeito de `A` muda quando `B` tambem esta presente. Em outras palavras, ela pergunta se duas categorias juntas produzem um comportamento diferente do esperado pela soma dos efeitos individuais.

## Como o codigo de referencia implementa o fatorial

O notebook de referencia `Codigo carlos (2)/Fatorial 2kr.ipynb` implementa um fatorial `2^2`, com dois fatores (`A` e `B`) e replicacoes por combinacao experimental.

### 1. Matriz de resposta

O codigo comeca com uma matriz `response`, em que cada linha representa uma combinacao fatorial e cada coluna representa uma replicacao:

```python
response = np.array([
    [15, 18, 12],
    [45, 48, 51],
    [25, 28, 19],
    [75, 75, 81],
])
```

Nesse exemplo:

- ha 4 linhas, pois `2^2 = 4` combinacoes;
- ha 3 colunas, pois cada combinacao foi repetida 3 vezes;
- a resposta e numerica.

No nosso caso, a resposta pode ser `is_correct`, codificada como `0` ou `1`, ou a acuracia media calculada a partir desses valores.

### 2. Media por combinacao

O codigo calcula a media da resposta para cada combinacao:

```python
mean_response = np.mean(response, axis=1)
```

Isso resume as replicacoes de cada configuracao fatorial.

No nosso experimento, a media por combinacao pode ser a acuracia de uma configuracao especifica de categorias. Por exemplo, entre todas as questoes que possuem as cinco categorias, poderiamos calcular a acuracia media para o vetor `10110`.

### 3. Codificacao dos fatores

O codigo define os vetores fatoriais:

```python
A = np.array([-1, 1, -1, 1])
B = np.array([-1, -1, 1, 1])
AB = A * B
```

Esses vetores representam a estrutura do fatorial:

- `A` alterna entre ausente e presente;
- `B` alterna entre ausente e presente;
- `AB` e a interacao, obtida pelo produto elemento a elemento de `A` e `B`.

Para cinco categorias, a mesma logica se expande para:

- 5 efeitos principais;
- 10 interacoes de segunda ordem;
- 10 interacoes de terceira ordem;
- 5 interacoes de quarta ordem;
- 1 interacao de quinta ordem.

Na pratica, para interpretabilidade e tamanho amostral, o foco inicial deve ficar em:

- efeitos principais;
- interacoes de segunda ordem;
- incerteza por bootstrap.

### 4. Media geral

O codigo calcula a media geral:

```python
overall_mean_response = np.mean(response)
q_0 = overall_mean_response
```

Essa media geral representa o desempenho medio considerando todas as combinacoes fatoriais.

No nosso caso, isso corresponde a acuracia media geral do modelo considerando todas as versoes fatoriais avaliadas.

### 5. Calculo dos efeitos

No codigo de referencia, os efeitos sao calculados por contraste:

```python
effect_A = np.sum(A * mean_response) / 4
effect_B = np.sum(B * mean_response) / 4
effect_AB = np.sum(AB * mean_response) / 4
```

A ideia e multiplicar a media de cada combinacao pelo sinal do fator (`-1` ou `+1`) e somar. Esse contraste separa a contribuicao associada a cada fator.

Para o nosso experimento, a versao mais intuitiva do mesmo contraste e:

```text
efeito_categoria =
    media(acerto quando categoria esta presente)
    -
    media(acerto quando categoria esta omitida)
```

O codigo atual de resultados ja usa essa ideia ao calcular, dentro de cada questao:

```text
media(acerto | categoria presente) - media(acerto | categoria omitida)
```

Depois, esses efeitos por questao sao agregados entre questoes.

### 6. Interacoes

No exemplo `2^2`, a interacao `AB` e calculada como produto dos sinais:

```python
AB = A * B
```

Conceitualmente, a interacao pode ser vista como uma diferenca das diferencas:

```text
interacao_AB =
    [media(acerto | A presente, B presente) - media(acerto | A omitida, B presente)]
    -
    [media(acerto | A presente, B omitida) - media(acerto | A omitida, B omitida)]
```

Se a interacao for proxima de zero, o efeito de `A` e parecido independentemente de `B`. Se for positiva ou negativa, o efeito de uma categoria depende da presenca da outra.

No nosso caso, uma interacao positiva entre `Concepts/Ideas` e `Disorders`, por exemplo, indicaria que revelar ambas as categorias ajuda mais do que seria esperado olhando cada uma isoladamente.

### 7. Somas de quadrados e variancia explicada

O codigo tambem calcula:

```python
SSY
SS0
SSA
SSB
SSAB
SSE
SST
```

Essas quantidades decompoem a variacao total da resposta:

- `SSY`: soma total dos quadrados das respostas;
- `SS0`: variacao explicada pela media geral;
- `SSA`, `SSB`, `SSAB`: variacao atribuida aos fatores e a interacao;
- `SSE`: erro/residuo nao explicado;
- `SST`: variacao total em torno da media.

Em seguida, o codigo calcula a porcentagem da variancia explicada por cada efeito:

```python
var_A = (SSA / SST) * 100
var_B = (SSB / SST) * 100
var_AB = (SSAB / SST) * 100
var_residual = (SSE / SST) * 100
```

Essa parte e util para responder quais fatores explicam mais a variacao da resposta.

No nosso estudo, essa decomposicao pode ser usada futuramente, mas exige cuidado porque nem toda questao possui todas as categorias. Por isso, o primeiro caminho mais robusto e calcular contrastes por questao apenas quando a categoria existe.

### 8. Intervalos de confianca

O codigo de referencia usa a distribuicao t para estimar intervalos de confianca dos efeitos quando ha poucas replicacoes:

```python
t_alpha = stats.t.ppf(1 - (1 - CONFIDENCE_LEVEL) / 2, df)
CI_A = (
    effect_A - t_alpha * s_qi,
    effect_A,
    effect_A + t_alpha * s_qi,
)
```

Essa abordagem assume uma estrutura classica de replicacoes por combinacao fatorial.

No nosso experimento, a ideia futura e usar bootstrap por questao. Isso e adequado porque:

- as observacoes nao sao independentes linha a linha, pois varias linhas pertencem a mesma questao;
- nem todas as questoes possuem todas as categorias;
- o numero de questoes disponiveis por categoria/interacao varia;
- queremos estimar a estabilidade dos efeitos medidos.

## Adaptacao para o experimento REVALIDA

### Desenho fatorial ideal

Se uma questao possui as cinco categorias, o desenho completo e:

```text
2^5 = 32 prompts
```

Cada prompt corresponde a uma combinacao de categorias presentes/omitidas.

Exemplo de vetor:

```text
10110
```

Na ordem:

```text
Anatomy, Chemicals/Drugs, Concepts/Ideas, Disorders, Procedures
```

Esse vetor significa:

- `Anatomy`: presente;
- `Chemicals/Drugs`: omitida;
- `Concepts/Ideas`: presente;
- `Disorders`: presente;
- `Procedures`: omitida.

### Fatorial por questao

No nosso experimento, o fatorial nao deve ser pensado primeiro como um unico desenho global fixo para todas as questoes. Ele deve ser pensado como um desenho fatorial por questao.

Isso acontece porque cada questao possui um conjunto proprio de categorias clinicas. Algumas questoes possuem as cinco categorias, mas outras possuem apenas duas, tres ou quatro. Portanto, o numero de fatores manipulaveis muda de questao para questao.

Para uma questao qualquer `q`, definimos:

```text
C_q = conjunto de categorias existentes na questao q
k_q = numero de categorias existentes na questao q
```

Entao, o desenho fatorial daquela questao e:

```text
2^k_q
```

Ou seja, cada questao gera todas as combinacoes possiveis apenas das categorias que realmente existem nela.

Exemplo:

```text
C_q = {Anatomy, Concepts/Ideas, Disorders}
k_q = 3
```

Nesse caso, a questao gera:

```text
2^3 = 8 prompts
```

As duas categorias ausentes, por exemplo `Chemicals/Drugs` e `Procedures`, sao marcadas como `X` no `fatorial_id` e nao entram no fatorial daquela questao.

Assim, se a ordem global das categorias for:

```text
Anatomy, Chemicals/Drugs, Concepts/Ideas, Disorders, Procedures
```

um vetor como:

```text
1X10X
```

significa:

- `Anatomy`: existe e esta presente;
- `Chemicals/Drugs`: nao existe na questao;
- `Concepts/Ideas`: existe e esta presente;
- `Disorders`: existe e esta omitida;
- `Procedures`: nao existe na questao.

Nesse exemplo, apesar de o vetor ter cinco posicoes, o fatorial real da questao tem apenas `k_q = 3` fatores manipulaveis. Portanto, ele pertence a um desenho `2^3`, nao a um desenho `2^5`.

De forma geral:

```text
numero_de_prompts(q) = 2^k_q
```

em que:

```text
k_q = soma das categorias com valor diferente de X no fatorial_id
```

Isso permite manter questoes que nao possuem todas as categorias, sem confundir categoria inexistente com categoria omitida.

### Desenho fatorial variavel

Como nem toda questao possui as cinco categorias, usamos `X` para categorias inexistentes.

Exemplo:

```text
1X010
```

Significa que `Chemicals/Drugs` nao existe naquela questao, portanto nao deve entrar nos contrastes dessa questao.

Se uma questao possui apenas `k` categorias manipulaveis, ela gera:

```text
2^k prompts
```

Assim:

| Categorias existentes | Prompts gerados |
|---|---:|
| 1 | 2 |
| 2 | 4 |
| 3 | 8 |
| 4 | 16 |
| 5 | 32 |

Essa abordagem evita descartar todas as questoes que nao possuem as cinco categorias.

## Plano para a analise com bootstrap

O procedimento recomendado para os efeitos principais e:

1. Para cada questao, identificar quais categorias existem.
2. Para cada categoria existente, separar as versoes em que ela esta presente e omitida.
3. Calcular o efeito da categoria dentro da questao:

```text
efeito_q,c = media(acerto_q | categoria c presente) - media(acerto_q | categoria c omitida)
```

4. Agregar os efeitos por categoria entre questoes.
5. Reamostrar questoes com reposicao.
6. Recalcular o efeito medio em cada amostra bootstrap.
7. Usar os percentis da distribuicao bootstrap para formar o intervalo de confianca.

Para interacoes de segunda ordem:

1. Selecionar apenas questoes em que as duas categorias existem.
2. Calcular as quatro medias:

```text
media(00), media(10), media(01), media(11)
```

3. Calcular a diferenca das diferencas:

```text
interacao_AB = [media(11) - media(01)] - [media(10) - media(00)]
```

4. Repetir o processo por questao.
5. Aplicar bootstrap por questao.

## Diferenca entre o codigo de referencia e o nosso caso

O codigo de referencia assume um fatorial balanceado:

- todos os fatores existem em todos os experimentos;
- todas as combinacoes estao presentes;
- ha o mesmo numero de replicacoes por combinacao;
- os efeitos podem ser calculados diretamente por vetores `-1/+1`.

O nosso caso e mais irregular:

- algumas categorias nao existem em algumas questoes;
- cada questao pode ter `2^k` combinacoes, com `k` variando;
- as repeticoes naturais sao as questoes, nao replicacoes artificiais da mesma combinacao;
- a resposta e binaria por linha (`is_correct`), mas pode ser agregada como acuracia.

Por isso, a implementacao final deve adaptar a teoria fatorial para um desenho fatorial variavel por questao, usando bootstrap para estimar incerteza.

## Interpretacao esperada

Um efeito principal positivo indica que revelar aquela categoria tende a aumentar a acuracia do modelo.

Um efeito proximo de zero indica que, em media, revelar ou omitir aquela categoria muda pouco a acuracia.

Um efeito negativo indica que revelar aquela categoria esteve associado a menor acuracia, o que pode ocorrer por ruido, vies, dificuldade da questao ou interacoes com outras categorias.

Uma interacao positiva indica que duas categorias juntas ajudam mais do que a soma dos seus efeitos individuais sugeriria.

Uma interacao negativa indica que a presenca conjunta das categorias ajuda menos do que o esperado, ou ate atrapalha.

## Resumo

A analise fatorial permite transformar o experimento de prompts em uma estrutura estatistica interpretavel. Cada categoria clinica e tratada como um fator binario, presente ou ausente. Quando uma questao possui as cinco categorias, o desenho completo tem `2^5 = 32` combinacoes. Como nem todas as questoes possuem todas as categorias, usamos um fatorial variavel por questao e calculamos os efeitos apenas onde a categoria e realmente manipulavel.

O codigo de referencia mostra a base classica: codificacao `-1/+1`, efeitos por contraste, interacoes por produto de fatores, decomposicao da variancia e intervalos de confianca. A nossa implementacao deve manter essa logica conceitual, mas adaptar a estimacao para contrastes intraquestao e bootstrap por questao.
