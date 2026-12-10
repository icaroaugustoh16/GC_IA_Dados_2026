# API da Casa de Sucos 🍹

API em Python com FastAPI para uma Casa de Sucos. Ela consulta a API pública [Fruityvice](https://www.fruityvice.com/api/fruit/) para obter as informações nutricionais das frutas e calcula as calorias e o açúcar de cada suco cadastrado.

Para os cálculos, cada fruta informada conta como 100 g (os valores da Fruityvice já são por 100 g).

## Endpoints

| Método | Rota | O que faz |
|---|---|---|
| GET | `/frutas/{nome}` | Consulta uma fruta na Fruityvice e retorna `nome`, `calorias` e `acucar` |
| POST | `/sucos` | Cadastra um suco, consulta as frutas e calcula `total_calorias` e `total_acucar` |
| GET | `/sucos` | Lista todos os sucos cadastrados com os valores nutricionais |
| PUT | `/sucos/{id}` | **Bônus:** troca as frutas de um suco e recalcula os valores |

Os nomes das frutas devem ser em inglês, como na Fruityvice (ex: `banana`, `strawberry`, `mango`, `orange`).

### Exemplo de cadastro (POST /sucos)

Corpo enviado:

```json
{
  "nome": "Vitamina Tropical",
  "frutas": ["banana", "strawberry"],
  "tem_gosto_de": "Tamarindo"
}
```

Resposta (201):

```json
{
  "id": 1,
  "nome": "Vitamina Tropical",
  "frutas": ["banana", "strawberry"],
  "tem_gosto_de": "Tamarindo",
  "total_calorias": 125,
  "total_acucar": 22.6
}
```

## Tratamento de erros

| Situação | Código | Mensagem |
|---|---|---|
| Fruta não existe na Fruityvice | 404 | `A fruta 'pitanga' não foi encontrada. Use o nome em inglês (ex: banana, apple, mango).` |
| Suco com id inexistente no PUT | 404 | `Suco com id 99 não encontrado.` |
| Lista de frutas vazia ou campo faltando | 422 | Validação automática do FastAPI |
| Fruityvice fora do ar | 503 | `Não foi possível conectar à API Fruityvice. Tente novamente em instantes.` |

Se qualquer fruta do suco não for encontrada, o suco não é cadastrado.

## Como executar

Dentro da pasta `aula_14`:

```bash
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Depois abra o Swagger em http://127.0.0.1:8000/docs.

Os sucos ficam guardados em memória, então somem quando o servidor reinicia.

## Testes

Teste automático que passa por todas as rotas (usa a Fruityvice de verdade, precisa de internet):

```bash
python test_main.py
```

## Evidências dos testes no Swagger

| Teste | Resultado |
|---|---|
| [GET /frutas/banana](evidencias/01_get_fruta_banana.png) | 200, nome, calorias e açúcar da banana |
| [GET /frutas/pitanga](evidencias/02_get_fruta_nao_encontrada_404.png) | 404 com mensagem amigável |
| [POST /sucos](evidencias/03_post_suco.png) | 201, Vitamina Tropical com 125 kcal e 22.6 g de açúcar |
| [POST /sucos com fruta inexistente](evidencias/04_post_suco_fruta_inexistente_404.png) | 404, suco não cadastrado |
| [GET /sucos](evidencias/05_get_sucos.png) | 200, lista com o suco cadastrado |
| [PUT /sucos/1](evidencias/06_put_suco_bonus.png) | 200, frutas trocadas para mango, orange e banana: 199 kcal e 39.1 g |
| [PUT /sucos/99](evidencias/07_put_suco_inexistente_404.png) | 404, suco não encontrado |

![POST /sucos no Swagger](evidencias/03_post_suco.png)
