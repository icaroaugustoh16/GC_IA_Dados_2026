# Cidadela de Westeros 🐉

API em Python com FastAPI para os meistres da Cidadela organizarem o registro dos personagens de Westeros: cadastrar, consultar, atualizar e remover personagens. Os dados ficam salvos em SQLite com SQLModel, então não se perdem quando a API reinicia.

Os três níveis do desafio foram feitos:

- **Nível 1:** CRUD completo de personagens, com filtro opcional por casa.
- **Nível 2:** validação com Pydantic (422 para nome ou casa ausentes e idade negativa), persistência em SQLite com SQLModel e testes de todas as rotas pelo Swagger.
- **Nível 3:** entidade Casa (nome, lema, região) ligada a cada personagem, paginação com `offset` e `limit` e testes automatizados com pytest.

## Como instalar e rodar

Dentro da pasta `cidadela_westeros`:

```bash
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Depois abra o Swagger em http://127.0.0.1:8000/docs.

O banco `westeros.db` é criado automaticamente na primeira execução, já com as grandes casas de Westeros cadastradas (Stark, Lannister, Targaryen, Baratheon, Greyjoy, Tyrell, Martell, Arryn e Tully).

Para rodar os testes automatizados:

```bash
pytest
```

Os testes usam um banco em memória e não mexem no `westeros.db`.

## Personagem

| Campo | Tipo | Regra |
|---|---|---|
| `id` | inteiro | gerado automaticamente |
| `nome` | texto | obrigatório |
| `casa` | texto | obrigatório, precisa ser uma casa cadastrada |
| `titulo` | texto | opcional |
| `idade` | inteiro | opcional, não pode ser negativa |
| `vivo` | booleano | padrão `true` |

```json
{
  "nome": "Arya Stark",
  "casa": "Stark",
  "titulo": "Ninguém",
  "idade": 18,
  "vivo": true
}
```

## Endpoints

### Personagens

| Método | Rota | O que faz | Status |
|---|---|---|---|
| POST | `/personagens` | Cadastra um personagem | 201, 404 se a casa não existir, 422 se os dados forem inválidos |
| GET | `/personagens` | Lista todos, com filtro opcional `?casa=Stark` e paginação `?offset=0&limit=100` | 200 |
| GET | `/personagens/{id}` | Busca um personagem | 200, ou 404 se não existir |
| PUT | `/personagens/{id}` | Atualiza um personagem | 200, ou 404 se não existir |
| DELETE | `/personagens/{id}` | Remove um personagem | 204, ou 404 se não existir |

### Casas (bônus)

| Método | Rota | O que faz | Status |
|---|---|---|---|
| POST | `/casas` | Cadastra uma casa (nome, lema, região) | 201, ou 409 se já existir |
| GET | `/casas` | Lista todas as casas | 200 |
| GET | `/casas/{nome}` | Mostra a casa e os personagens ligados a ela | 200, ou 404 se não existir |

## Prints do /docs

Nos prints a API rodou na porta 8001 porque a 8000 estava ocupada na minha máquina; o comportamento é o mesmo.

### Rotas disponíveis

![Rotas no Swagger](prints/00_docs_rotas.png)

### Testes de cada rota

| Teste | Resultado |
|---|---|
| [POST /personagens (Arya Stark)](prints/01_post_personagem_201.png) | 201, personagem cadastrado com id 1 |
| [POST /personagens com idade -5](prints/02_post_personagem_idade_negativa_422.png) | 422, idade não pode ser negativa |
| [POST /personagens sem nome](prints/03_post_personagem_sem_nome_422.png) | 422, nome é obrigatório |
| [GET /personagens?casa=Stark](prints/04_get_personagens_filtro_casa.png) | 200, só Arya e Sansa |
| [GET /personagens?offset=1&limit=2](prints/05_get_personagens_paginacao.png) | 200, segunda e terceira posições da lista |
| [GET /personagens/1](prints/06_get_personagem_200.png) | 200, Arya Stark |
| [PUT /personagens/1](prints/07_put_personagem_200.png) | 200, título e idade da Arya atualizados |
| [DELETE /personagens/3](prints/08_delete_personagem_204.png) | 204, Tyrion removido |
| [GET /personagens/3](prints/09_get_personagem_inexistente_404.png) | 404, personagem não existe mais |
| [POST /casas (Bolton)](prints/10_post_casa_201.png) | 201, casa cadastrada |
| [GET /casas/Stark](prints/11_get_casa_com_personagens.png) | 200, casa Stark com Arya e Sansa |
