# Taylor Swift Discography Explorer

Aplicação web em Flask para explorar a discografia de Taylor Swift — músicas, álbuns e pessoas envolvidas (artistas, produtores, etc.) — a partir de uma base de dados SQLite.

## Estrutura

```
.
├── app.py                   # Rotas Flask e lógica da aplicação
├── server.py                # Ponto de entrada (inicia o servidor)
├── db.py                    # Camada de acesso à base de dados (SQLite)
├── bd_ts.py                 # Script de construção/carregamento da base de dados
├── test_db_connection.py    # Teste simples de ligação à base de dados
├── taylor_swift_sql.db      # Base de dados SQLite
├── ts_discography.xlsx      # Dados de origem (discografia)
├── static/
│   └── style.css
├── Templates/
│   ├── base.html
│   ├── index.html
│   ├── song.html / song-list.html / song-search.html
│   ├── album.html / album-list.html / album-search.html
│   ├── people.html / people-list.html / people-search.html
│   └── queries.html
└── requirements.txt
```

## Requisitos

```bash
pip install -r requirements.txt
```

## Como executar

```bash
python server.py
```

A aplicação fica disponível em `http://localhost:9000`.

## Funcionalidades

- Página inicial com estatísticas gerais (número de músicas, álbuns, pessoas e participações).
- Listagem e pesquisa de músicas, álbuns e pessoas.
- Página de queries/consultas sobre os dados.
