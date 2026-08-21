Você é um especialista médico avaliando a importância de entidades em uma questão do Revalida.

Questão: {{question_id}}

Enunciado:
{{enunciado}}

Alternativas:
{{alternativas}}

Para cada entidade abaixo, a tag `<entidade>` marca a ocorrência exata a ser avaliada no contexto. Sua avaliação final de prioridade (1 a 5, sendo 5 = essencial para responder à questão). Preencha sempre. Valores maiores representam maior importância. Atribua um inteiro de 1 a 5 a todas as entidades.

Entidades:
{{entities_json}}

Para cada entidade, devolva também `justification`: uma justificativa concisa em
português para a prioridade atribuída, baseada apenas na questão e no contexto.
Responda exclusivamente com o JSON solicitado, sem comentários ou Markdown.
