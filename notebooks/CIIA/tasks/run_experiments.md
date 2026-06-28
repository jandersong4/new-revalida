# Descrição geral

A partir de agora você vai me ajudar a desenvolver meus experimentos de pesquisa. O objetivo é rodar alguns prompts em llms para que esses llms respondam questões do revalida. Após isso irei avaliar o desempenho. Vou fazer alguns testes mais complexos como omitir ou não algumas entidades da questão e realizar uma análise fatorial.

Sua tarefa nesse momento é me ajudar a rodar todos os prompts para minha análise fatorial.

# Vamos ao passo a passo da tarefa:

1 - Obtendo csv total
Vamos construir esse código passo a passo. Primeiro você deve construir uma célula obtendo todas as questões disponíveis para o trabalho. Para isso acesse a pasta data>>csv-questions e concatene todos os csvs presentes ali. Atenção, existem arquivos xlsx que devem ser ignorados. Ao final print a quantidade de linhas do csv.

2 - Obtendo os prompts:
Nessa célula você deve acessar a pasta data >> ciia >> factorial_prompts.csv cada linha contém uma questão e uma dada combinação do fatorial e seu prompt. leia esse csv. Para cada linha você deve fazer um join com a questão existente no csv total. Ou seja, com base no question_id vc deve acrescentar todas as colunas dessa determinada questão presente no csv total à esse dataset do factorial_prompts.csv

3-Batch calls
A ideia é passar cada um dos prompts das questões em um LLM (Usaremos o GPT-4.1) para que o LLM responda a questão. Para isso você usará as funções presentes no llm_calls.py para criar uma chamada em batch em que passarei todas as questões juntas e após isso. guardarei o resultado da resposta em um dataset. Um ponto extremamente importante é que o dataset final terá 6024 questões ou até mais. Acredito que tenha limite de tokens de input no batch ou até mesmo um limite de requisição. Preciso que você crie uma estratégia de dividir as questões em vários batchs (não muitos, apenas o essencial). De forma que seja possível rodar todas elas

3.2 - construindo o jsonl
Você deve usar as funções do darquivo llm_calls.py, as funções focadas nos modelos da open ai com o objetivo de usar o gpt-4.1 para essa tarefa.
Crie uma celula onde você criará o arquivo jsonl. Esse arquivo criado deve ser salvo na pasta data>>jsonl o nome do arquivo deve ser "question_answering.jsonl". O modelo a ser usado é o gpt-4.1 com temperatura 0 e usando o structured output com o seguinte json:

{
"question_id": "id da questão"
"resposta": "A/B/C/D",
"justificativa": "Explique de forma breve e objetiva por que essa é a alternativa correta.",
"descarte": "Explique brevemente por que cada uma das outras alternativas está incorreta.",
"confianca": "alta/média/baixa"
}

3.3 - Enviando jsonl e fazendo requisição em batch.
Implemente o envio do jsonl para que as questões sejam processadas

3.4 obtendo as respostas.
Crie uma celula na qual o codigo ficará consultando a requisição em batch até que ela esteja concluída. Ela deve aguardar todos os batchs Quando concluída deve obter os resultados.

Importante: No final vamos gerar um csv com as respostas das questões. Acho importaante haver uma estratégia de forma que caso um batch ou alguma questão falhe em uma nova tentativa de rodar o código deverá haver uma estratégia que confira o dataset de respostas e verifique se a questão e sua combinação já não existem ali, se existir não deve ser rodada novamente. Caso não exista deve então ser rodada e adicionada no csv de respostas. Isso seria interessante de ser implementado antes do Batch calls.

4 - criando csv com a resposta final
Crie um csv em que cada linha corresponde a uma questão e sua combinação para a análise fatorial. Logo, não pode existir duas ou mais linhas com mesmo question_id e fatorial_id. A combinação desses ids deve ser única por linha. O csv final deve conter todas as colunas presentes no join anterior. As novas colunas serão
full_response: O json completo da resposta
chosen_option: A partir do json deve ser extraída a alternativa escolhida pelo LLM
prompt: prompt enviado ao modelo
model_name: id do modelo usado
is_correct: Coluna que é o resultado da comparação do chosen_option com o correct_option. "TRUE" se for verdadeiro e "FALSE" se for falso.

As demais colunas devem ser mantidas.

Crie um notebook chamado 'run_experiments.ipynb' implementando toda essa lógica
A chamada do modelo não deve implementar o structured_output
