# new-revalida

Repositorio para organizar dados, PDFs e scripts relacionados ao Revalida.

## Estrutura do repositorio

```text
.
├── data/
│   ├── csv-questions/     # Planilhas e CSVs com questoes por ano
│   └── pdfs-revalida/     # PDFs das provas por ano
├── notebooks/             # Notebooks de analise e experimentos
├── src/
│   ├── UD_pipeline.py     # Pipeline principal do projeto
│   └── llm_calls.py       # Funcoes para chamadas a LLMs
├── requirements.txt       # Dependencias Python do projeto
└── README.md
```

## Criar ambiente virtual

Na raiz do repositorio, crie o ambiente virtual:

```bash
python3 -m venv .venv
```

## Ativar o ambiente virtual

No Linux/macOS:

```bash
source .venv/bin/activate
```

No Windows:

```bash
.venv\Scripts\activate
```

Quando o ambiente estiver ativo, o terminal normalmente mostra `(.venv)` antes do caminho.

## Instalar dependencias

Com o ambiente virtual ativado, instale as dependencias listadas em `requirements.txt`:

```bash
pip install -r requirements.txt
```

Se o arquivo `requirements.txt` ainda estiver vazio, nenhum pacote sera instalado.

## Adicionar ou atualizar dependencias

Para instalar uma nova dependencia:

```bash
pip install nome-do-pacote
```

Depois de instalar ou atualizar pacotes, atualize o `requirements.txt`:

```bash
pip freeze > requirements.txt
```

Para atualizar pacotes ja instalados:

```bash
pip install --upgrade nome-do-pacote
pip freeze > requirements.txt
```

## Desativar o ambiente virtual

Para sair do ambiente virtual:

```bash
deactivate
```
