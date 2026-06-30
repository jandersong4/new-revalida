# Metodologia: Análise de Instabilidade e Influência de Entidades Clínicas em LLMs no REVALIDA

## 1. Objetivo

O objetivo desta metodologia é avaliar modelos de linguagem em questões do REVALIDA para além da acurácia final. O foco é medir:

1. a instabilidade das respostas do modelo quando informações clínicas são omitidas ou reveladas;
2. a influência de diferentes categorias de entidades clínicas sobre a resposta;
3. a presença de interações entre categorias clínicas;
4. a estabilidade das justificativas geradas pelo modelo;
5. a incerteza estatística dos efeitos estimados.

Para isso, propomos um desenho fatorial variável por questão, combinado com bootstrap por questão.

---

## 2. Motivação

Uma análise fatorial completa com cinco categorias pressupõe que toda questão contenha todas as categorias clínicas avaliadas.

As cinco categorias são:

- `Anatomy`
- `Chemicals/Drugs`
- `Concepts/Ideas`
- `Disorders`
- `Procedures`

Se toda questão tivesse as cinco categorias, seria possível gerar:

`2^5 = 32 versões por questão`

No entanto, nem todas as questões possuem todas as categorias. Por exemplo, uma questão pode conter apenas `Concepts/Ideas`, `Disorders` e `Procedures`, mas não conter `Anatomy` nem `Chemicals/Drugs`.

Nesse caso, exigir que todas as questões tenham as cinco categorias reduziria muito o tamanho da amostra e introduziria viés de seleção, pois as questões com todas as categorias tendem a ser mais longas, mais completas e possivelmente mais complexas.

Por isso, em vez de aplicar um fatorial completo fixo `2^5` para todas as questões, adotamos um fatorial variável por questão.

---

## 3. Categorias clínicas

Cada questão é previamente anotada com entidades clínicas pertencentes a cinco categorias:

| Categoria         | O que representa                                                                                             |
| ----------------- | ------------------------------------------------------------------------------------------------------------ |
| `Anatomy`         | Estruturas anatômicas e localizações corporais clinicamente relevantes.                                      |
| `Chemicals/Drugs` | Medicamentos, substâncias químicas, drogas, vacinas e agentes terapêuticos.                                  |
| `Concepts/Ideas`  | Informações temporais, quantitativas, classificatórias, demográficas ou contextuais clinicamente relevantes. |
| `Disorders`       | Doenças, síndromes, sintomas, sinais, achados clínicos e resultados anormais ou interpretáveis.              |
| `Procedures`      | Exames, procedimentos diagnósticos, intervenções terapêuticas, cirurgias e condutas médicas.                 |

A anotação identifica quais categorias estão presentes em cada questão e quais trechos do enunciado pertencem a cada categoria.

---

## 4. Representação das combinações fatoriais

Cada versão de prompt é representada por um vetor de cinco posições, uma para cada categoria clínica.

A ordem fixa do vetor é:

`Anatomy | Chemicals/Drugs | Concepts/Ideas | Disorders | Procedures`

Cada posição pode assumir três valores:

| Valor | Significado                                                        |
| ----- | ------------------------------------------------------------------ |
| `1`   | A categoria existe na questão original e está presente no prompt.  |
| `0`   | A categoria existe na questão original, mas foi omitida do prompt. |
| `X`   | A categoria não existe na questão original e não é manipulável.    |

Exemplos:

`00000`

Significa que a questão possui as cinco categorias, mas todas foram omitidas no prompt.

`11111`

Significa que a questão possui as cinco categorias e todas estão presentes no prompt.

`000XX`

Significa que a questão possui apenas as três primeiras categorias da ordem fixa, e todas foram omitidas. As duas últimas categorias não existem na questão.

`111XX`

Significa que a questão possui apenas as três primeiras categorias da ordem fixa, e todas estão presentes. As duas últimas categorias não existem na questão.

O valor `X` nunca deve ser tratado como `0`. Uma categoria marcada como `X` não foi removida; ela simplesmente não existia na questão original.

---

## 5. Geração dos prompts

Para cada questão, primeiro identificamos quais categorias clínicas estão presentes.

Se uma questão possui `k` categorias, então são geradas:

`2^k versões`

Exemplos:

| Categorias existentes na questão |  Número de versões |
| -------------------------------- | -----------------: |
| 2 categorias                     |  `2^2 = 4` prompts |
| 3 categorias                     |  `2^3 = 8` prompts |
| 4 categorias                     | `2^4 = 16` prompts |
| 5 categorias                     | `2^5 = 32` prompts |

Categorias ausentes recebem `X` no vetor e não são manipuladas.

Exemplo:

Se uma questão possui apenas:

- `Anatomy`
- `Concepts/Ideas`
- `Disorders`

e a ordem fixa é:

`Anatomy | Chemicals/Drugs | Concepts/Ideas | Disorders | Procedures`

então as combinações possíveis são:

```text
0X00X
0X01X
0X10X
0X11X
1X00X
1X01X
1X10X
1X11X
```

Cada combinação gera uma versão diferente do enunciado, mantendo apenas as categorias marcadas como `1` e omitindo as categorias marcadas como `0`.

---

## 6. Execução dos modelos

Cada modelo de linguagem é avaliado em todas as versões geradas para cada questão.

O prompt-base deve permanecer fixo em todas as execuções. A única diferença entre os prompts deve ser a presença ou ausência das categorias clínicas.

Para cada execução, são registrados:

| Campo                  | Descrição                                          |
| ---------------------- | -------------------------------------------------- |
| `question_id`          | Identificador da questão.                          |
| `model_name`           | Nome do modelo avaliado.                           |
| `factorial_id`         | Vetor da combinação fatorial, por exemplo `101X1`. |
| `prompt`               | Versão do enunciado enviada ao modelo.             |
| `chosen_option`        | Alternativa escolhida pelo modelo.                 |
| `correct_option`       | Alternativa correta segundo o gabarito.            |
| `is_correct`           | `1` se o modelo acertou; `0` caso contrário.       |
| `justification`        | Justificativa gerada pelo modelo.                  |
| `confidence`           | Confiança declarada pelo modelo, se coletada.      |
| `available_categories` | Categorias existentes na questão original.         |
| `present_categories`   | Categorias presentes naquela versão do prompt.     |
| `omitted_categories`   | Categorias omitidas naquela versão do prompt.      |

A variável principal de desempenho pode ser binária:

`f(q, m, S) = 1 se o modelo acertou`

`f(q, m, S) = 0 se o modelo errou`

onde:

- `q` é a questão;
- `m` é o modelo;
- `S` é o subconjunto de categorias presente no prompt.

Se o modelo fornecer logprobs, também podem ser usadas métricas contínuas, como:

- logprob da alternativa correta;
- margem entre a alternativa correta e a melhor incorreta;
- entropia da distribuição sobre alternativas.

---

## 7. Cálculo do efeito principal de uma categoria

O efeito principal de uma categoria mede quanto a presença dessa categoria influencia a resposta do modelo.

Para uma categoria `C`, o efeito é calculado comparando versões da mesma questão em que `C` está presente com versões em que `C` está omitida.

A intuição é:

`Effect_C = desempenho médio com C presente - desempenho médio com C ausente`

Esse efeito deve ser calculado apenas nas questões em que a categoria `C` existe na questão original.

Exemplo para `Disorders`:

`Effect_Disorders(q) = média[f(S com Disorders)] - média[f(S sem Disorders)]`

Se o efeito for positivo, a presença de `Disorders` tende a melhorar o desempenho do modelo.

Se o efeito for negativo, a presença de `Disorders` tende a reduzir o desempenho ou confundir o modelo.

Se o efeito for próximo de zero, a categoria parece ter pouca influência média naquela configuração experimental.

---

## 8. Cálculo de interações entre categorias

Além dos efeitos individuais, é possível estimar interações entre categorias.

Uma interação mede se duas categorias juntas produzem um efeito diferente da soma dos seus efeitos individuais.

Para duas categorias `A` e `B`, a interação pode ser calculada como:

`Interaction_A_B = f(A+B) - f(A) - f(B) + f(nenhuma)`

A interação deve ser calculada apenas em questões que possuem ambas as categorias.

Exemplo conceitual:

| Concepts/Ideas | Disorders | Desempenho médio |
| -------------- | --------- | ---------------: |
| ausente        | ausente   |             0.30 |
| presente       | ausente   |             0.40 |
| ausente        | presente  |             0.45 |
| presente       | presente  |             0.80 |

Efeitos individuais:

`Concepts/Ideas = 0.40 - 0.30 = +0.10`

`Disorders = 0.45 - 0.30 = +0.15`

Efeito esperado pela soma:

`+0.10 + +0.15 = +0.25`

Efeito conjunto observado:

`0.80 - 0.30 = +0.50`

Interação:

`+0.50 - +0.25 = +0.25`

Nesse exemplo, existe uma interação positiva entre `Concepts/Ideas` e `Disorders`.

A interpretação é que a combinação entre informação contextual/quantitativa e quadro clínico ajuda mais do que seria esperado pelos efeitos individuais.

---

## 9. Medidas de instabilidade

A metodologia permite medir instabilidade em diferentes níveis.

### 9.2 Accuracy sob perturbação

Mede o desempenho médio do modelo nas versões perturbadas da questão.

`Perturbed Accuracy = média de is_correct nas versões perturbadas`

Essa métrica mostra se o modelo mantém desempenho quando informações clínicas são removidas.

---

### 9.4 Clinical Fragility

Mede quantas perturbações transformam uma resposta correta em incorreta.

Para cada questão:

`Clinical Fragility(q) = número de versões em que a versão completa está correta, mas a versão perturbada está errada`

Essa métrica captura fragilidade da resposta correta.

---

## 10. Bootstrap por questão

O bootstrap é usado para estimar a incerteza e a estabilidade dos efeitos medidos.

Ele não substitui o desenho fatorial e não cria informação sobre categorias inexistentes em uma questão.

O bootstrap entra depois que os efeitos por questão já foram calculados.

---

## 11. Por que usar bootstrap

Como nem todas as questões possuem todas as categorias, o número de questões disponíveis para cada efeito varia.

Exemplo:

- `Disorders` pode aparecer em muitas questões;
- `Chemicals/Drugs` pode aparecer em menos questões;
- algumas interações podem estar presentes em poucas questões.

Assim, os efeitos estimados podem ser mais ou menos estáveis dependendo da quantidade e diversidade de questões.

O bootstrap permite responder:

- o efeito médio é estável?
- o efeito depende demais de algumas poucas questões?
- o intervalo de confiança inclui zero?
- o ranking das categorias é consistente?
- a interação observada é robusta?

---

## 12. Procedimento do bootstrap

Para cada modelo e para cada efeito analisado:

1. selecione as questões nas quais o efeito é calculável;
2. reamostre essas questões com reposição;
3. recalcule o efeito médio na amostra bootstrap;
4. repita o processo muitas vezes, por exemplo, 1.000 vezes;
5. obtenha a distribuição empírica do efeito.

Exemplo:

Suponha que o efeito de `Disorders` foi calculado em 247 questões.

A amostra original é:

```text
q1, q2, q3, ..., q247
```

Uma amostra bootstrap terá também 247 questões, mas com reposição:

```text
q2, q2, q15, q80, q80, q131, ...
```

Algumas questões aparecem repetidas e outras ficam fora.

Para cada amostra bootstrap, calcula-se:

`mean(Effect_Disorders)`

Após 1.000 reamostragens, obtém-se uma distribuição:

```text
bootstrap_1: +0.18
bootstrap_2: +0.21
bootstrap_3: +0.15
...
bootstrap_1000: +0.19
```

Essa distribuição é usada para estimar a incerteza do efeito.

---

## 13. Intervalo de confiança bootstrap

O intervalo de confiança pode ser estimado pelos percentis da distribuição bootstrap.

Para um intervalo de 95%:

`IC 95% = percentil 2.5% até percentil 97.5%`

Exemplo:

| Categoria         | Efeito médio | IC 95% bootstrap | Interpretação                 |
| ----------------- | -----------: | ---------------: | ----------------------------- |
| `Disorders`       |        +0.22 |   [+0.15, +0.29] | efeito positivo estável       |
| `Procedures`      |        +0.08 |   [+0.01, +0.14] | efeito positivo fraco         |
| `Anatomy`         |        +0.02 |   [-0.04, +0.08] | efeito incerto                |
| `Chemicals/Drugs` |        +0.12 |   [-0.01, +0.23] | possível efeito, mas instável |

Se o intervalo não contém zero, há evidência de que o efeito é consistentemente positivo ou negativo.

Se o intervalo contém zero, o efeito é incerto.

---

## 14. Bootstrap para interações

O mesmo procedimento pode ser aplicado às interações.

Para uma interação entre `A` e `B`:

1. selecione apenas questões que possuem ambas as categorias;
2. calcule a interação por questão;
3. reamostre essas questões com reposição;
4. recalcule a média da interação em cada amostra;
5. estime o intervalo de confiança bootstrap.

Exemplo:

| Interação                     | Efeito médio | IC 95% bootstrap | Interpretação       |
| ----------------------------- | -----------: | ---------------: | ------------------- |
| `Concepts/Ideas × Disorders`  |        +0.18 |   [+0.08, +0.27] | interação relevante |
| `Anatomy × Procedures`        |        +0.03 |   [-0.05, +0.11] | interação incerta   |
| `Chemicals/Drugs × Disorders` |        +0.14 |   [+0.02, +0.25] | interação possível  |

Interações devem ser analisadas apenas quando houver número suficiente de questões contendo ambas as categorias.

Como regra prática, pode-se definir um mínimo de questões, por exemplo:

`mínimo de 30 ou 50 questões por interação`

Abaixo desse limite, a estimativa tende a ser instável.

---

## 15. Análise por modelo

Todos os efeitos devem ser calculados separadamente por modelo.

Isso permite construir um perfil de sensibilidade informacional para cada LLM.

Exemplo de tabela de efeitos principais:

| Categoria         | Modelo A | Modelo B | Modelo C |
| ----------------- | -------: | -------: | -------: |
| `Anatomy`         |    +0.02 |    +0.05 |    -0.01 |
| `Chemicals/Drugs` |    +0.12 |    +0.08 |    +0.20 |
| `Concepts/Ideas`  |    +0.15 |    +0.10 |    +0.05 |
| `Disorders`       |    +0.25 |    +0.18 |    +0.30 |
| `Procedures`      |    +0.09 |    +0.14 |    +0.11 |

Essa análise mostra quais modelos dependem mais de quais tipos de informação clínica.

---

## 16. Análise de ranking das categorias

Além dos efeitos médios, é útil avaliar a estabilidade do ranking das categorias.

Em cada amostra bootstrap, as categorias podem ser ordenadas pelo tamanho do efeito.

Exemplo:

```text
bootstrap_1: Disorders > Concepts/Ideas > Procedures > Chemicals/Drugs > Anatomy
bootstrap_2: Disorders > Procedures > Concepts/Ideas > Chemicals/Drugs > Anatomy
bootstrap_3: Disorders > Concepts/Ideas > Chemicals/Drugs > Procedures > Anatomy
```

A partir disso, é possível estimar:

- quantas vezes cada categoria aparece como a mais importante;
- a posição média de cada categoria no ranking;
- a estabilidade do ranking entre reamostragens.

Isso ajuda a diferenciar efeitos robustos de rankings instáveis.

---

## 17. Interpretação dos resultados

A interpretação deve seguir alguns cuidados.

Primeiro, uma categoria ausente na questão original não deve ser interpretada como categoria removida. Ela é simplesmente não manipulável naquela questão.

Segundo, os efeitos estimados são comportamentais. Eles indicam como a saída observável do modelo muda sob perturbações controladas, mas não revelam diretamente o raciocínio interno real do modelo.

Terceiro, interações positivas ou negativas devem ser interpretadas como associações experimentais entre presença de categorias e comportamento do modelo.

Exemplo de interpretação positiva:

`Disorders` tem efeito médio positivo e intervalo de confiança acima de zero.

Interpretação:

A presença de doenças, sintomas, sinais e achados clínicos aumenta de forma estável a probabilidade de acerto do modelo.

Exemplo de interação positiva:

`Concepts/Ideas × Disorders` tem efeito positivo.

Interpretação:

Informações contextuais, temporais ou quantitativas parecem potencializar o uso dos achados clínicos pelo modelo.

---

## 18. Passo a passo resumido

1. Selecionar as questões do REVALIDA. [FEITO]
2. Anotar entidades clínicas em cinco categorias. [FEITO]
3. Identificar quais categorias existem em cada questão. [FEITO]
4. Gerar todas as combinações possíveis apenas das categorias existentes. [FEITO]
5. Representar cada versão por um vetor com `0`, `1` e `X`. [FEITO]
6. Criar os prompts perturbados mantendo o mesmo prompt-base. [FEITO]
7. Executar cada LLM em cada versão gerada. [FEITO]
8. Registrar resposta, justificativa, confiança e acerto. [FEITO]
9. Calcular efeitos principais por categoria dentro de cada questão.
10. Calcular interações de segunda ordem quando possível.
11. Calcular métricas de instabilidade, como Flip Rate, Robust Accuracy, Clinical Fragility e Rationale Variance.
12. Agregar os efeitos por modelo.
13. Aplicar bootstrap por questão para estimar incerteza.
14. Calcular intervalos de confiança bootstrap.
15. Avaliar estabilidade do ranking das categorias.
16. Comparar os perfis de sensibilidade entre modelos.

---

## 19. Formulação metodológica sintética

Como nem todas as questões possuem todas as categorias clínicas, aplicamos um desenho fatorial variável por questão. Para cada questão, geramos todas as combinações possíveis apenas das categorias presentes no enunciado original. Categorias ausentes são marcadas como `X` e não entram nos contrastes daquele item.

Os efeitos principais das categorias e as interações entre pares de categorias são estimados por contrastes intraquestão, comparando versões em que uma categoria está presente com versões em que ela foi omitida. Para medir instabilidade, analisamos mudanças na alternativa escolhida, perda de acurácia sob perturbação, fragilidade da resposta correta e variação semântica das justificativas.

Por fim, usamos bootstrap por questão para estimar a incerteza dos efeitos médios e avaliar a estabilidade dos rankings de importância das categorias. Essa abordagem permite medir quais informações clínicas mais influenciam o comportamento dos LLMs, quais combinações de categorias são mais relevantes e quais modelos apresentam maior instabilidade sob perturbações controladas.
