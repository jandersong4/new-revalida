# CSV Question Problems

- **Cobertura incompleta de 2011–2015:** os PDFs possuem questões até a 110,
  mas os CSVs e JSONs terminam na questão 100. Há 50 questões potencialmente
  ausentes.

- **Transcrição incorreta em 2011/1, alternativa E:** o CSV registra
  `requer antibioticoterapia antiespasmódicos.`, enquanto o PDF contém
  `requer antibioticoterapia imediata e uso de antiespasmódicos.`.

- **Transcrição incorreta em 2012/17, alternativa E:** o CSV registra
  `manutenção oxigênio.`, enquanto o PDF contém `manutenção do oxigênio.`.

- **Inconsistência entre `image_count` e `images`:** foram encontradas 55
  questões em que a quantidade declarada não corresponde às imagens armazenadas.

- **Imagens maiores que o limite do Excel:** 42 valores da coluna `images`
  ultrapassam o limite de 32.767 caracteres por célula. Os XLSX existentes
  truncam esses valores, embora os CSVs preservem o conteúdo completo.

- **Marcadores de gabarito heterogêneos:** questões anuladas ou sem resposta
  usam `X`, `N`, `ANULADA`, `Anulada`, `—` ou valor vazio, dificultando filtros
  e comparações.

- **Esquema diferente entre os anos:** os CSVs de 2011–2013 possuem a coluna
  `E`; as provas posteriores possuem apenas `A`–`D`. No arquivo consolidado,
  `E` deve ser nulo quando a alternativa não existir. Isso é esperado e não é
  considerado erro.
