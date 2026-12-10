# DOJO Avatar: Campeonato de Dobra 🔥🌪️🪨🌊

Versão da trilha **IA & Dados** do Coding Dojo "Campeonato de Dobra": uma API em Python com FastAPI para cadastrar um time de 3 lutadores, barrar qualquer ficha fora das regras e enviar o time para a arena do campeonato.

| Pedido no dojo (trilha IA & Dados) | Onde está |
|---|---|
| API em Python com FastAPI | `main.py` |
| Modelos e validações com Pydantic | classes `Lutador` e `Equipe` em `main.py` |
| Repositório em memória (dicionário) | dicionários `equipes` e `lutadores` em `main.py` |
| Testes das regras com pytest | `test_main.py` |
| Envio do time à arena com httpx | `enviar_time.py` |

## Regras que o CRUD garante

A API segue o mesmo contrato da arena: mesmas rotas, mesmos códigos de erro e mesmo formato de resposta de erro.

| Regra | Exemplo recusado | Resposta |
|---|---|---|
| Exatamente 3 lutadores por equipe | equipe com 2 ou com 4 | 400 |
| Elemento é `FOGO`, `AR`, `TERRA` ou `AGUA` | "Metal", "ÁGUA" ou vazio | 400 |
| As 5 habilidades, em maiúsculas e sem acento | `forca` ou habilidade faltando | 400 |
| Valores exatamente 50, 60, 70, 85 e 100, sem repetir | 100, 100, 70, 50, 45 | 400 |
| Ordem de combate com 3 habilidades diferentes | FORCA, FORCA, STAMINA | 400 |
| teamKey de 4 a 40 caracteres | "abc" | 400 |
| Header `X-Team-Key` presente | header faltando | 400 |
| `X-Team-Key` do header igual ao `teamKey` do corpo | header "abc1", corpo "abc2" | 403 |
| Só a própria equipe altera o time | chave de outra equipe | 403 |
| teamKey única no campeonato | dois grupos com a mesma chave | 409 |
| Ordem repetida ao trocar só a ordem | `PUT .../ordem-combate` com FORCA duas vezes | 422 |
| No máximo 3 lutadores | repor um 4º lutador | 422 |
| Id inexistente | `GET /api/lutadores/999` | 404 |

Toda resposta de erro vem no formato da arena:

```json
{
  "timestamp": "2026-12-10T10:09:17",
  "status": 400,
  "erro": "Erro de validação",
  "mensagem": "Um ou mais campos estão inválidos.",
  "detalhes": ["lutadores[0].habilidades: Os valores devem ser exatamente 50, 60, 70, 85 e 100, sem repetição."]
}
```

## Rotas

| Método | Rota | O que faz | Precisa de `X-Team-Key` |
|---|---|---|---|
| POST | `/api/equipes` | Cadastra a equipe com os 3 lutadores | sim |
| GET | `/api/equipes` | Lista todas as equipes | não |
| GET | `/api/equipes/{id}` | Uma equipe e seus lutadores | não |
| GET | `/api/equipes/{id}/lutadores` | Só os lutadores de uma equipe | não |
| GET | `/api/lutadores/{id}` | Um lutador | não |
| PUT | `/api/lutadores/{id}` | Troca a ficha inteira do lutador | sim |
| PUT | `/api/lutadores/{id}/ordem-combate` | Troca só a ordem de combate | sim |
| DELETE | `/api/lutadores/{id}` | Remove um lutador | sim |
| POST | `/api/equipes/{id}/lutadores` | Repõe um lutador removido | sim |
| DELETE | `/api/equipes/{id}` | Apaga a equipe inteira | sim |

As consultas nunca mostram a ordem de combate nem a teamKey, para os adversários não espiarem a estratégia.

## Estratégia do time

Pela regra da arena, a pontuação de um round é `valor × multiplicador do elemento × multiplicador da habilidade`. Fiz uma simulação das batalhas com essas regras (lutador 1 contra lutador 1 e assim por diante, 3 rounds por duelo, vence quem ganhar mais duelos) para decidir o time:

| Estratégia | Contra um time aleatório |
|---|---|
| Colocar os 3 maiores valores (100, 85 e 70) nas habilidades da ordem de combate | 72% de vitórias, 25% de derrotas |

As conclusões:

1. **Só as 3 habilidades da ordem de combate entram na luta.** Por isso cada lutador coloca 100, 85 e 70 nelas, e os valores 60 e 50 ficam nas habilidades que nunca são usadas.
2. **Nenhuma habilidade é melhor que as outras:** cada uma vence duas (×1,2) e perde para duas (×0,85). O mesmo vale para os elementos: cada um vence um (×1,25) e perde para outro (×0,8). Então cada lutador usa um trio de habilidades diferente e um elemento diferente, para o time não ficar todo exposto ao mesmo contra-ataque.

| Lutador | Elemento | Ordem de combate (valor) | Fora da luta |
|---|---|---|---|
| ZUKO | FOGO | FORCA (100), VELOCIDADE (85), INTELIGENCIA (70) | STAMINA 60, DOMINIO_TECNICA 50 |
| TOPH | TERRA | STAMINA (100), DOMINIO_TECNICA (85), FORCA (70) | VELOCIDADE 60, INTELIGENCIA 50 |
| KATARA | AGUA | INTELIGENCIA (100), DOMINIO_TECNICA (85), VELOCIDADE (70) | FORCA 60, STAMINA 50 |

## Como rodar

Dentro da pasta `dojo_avatar`:

```bash
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs

Testes das regras:

```bash
pytest
```

## Enviar o time para a arena

```bash
python enviar_time.py
```

O script valida o time com os mesmos modelos do CRUD antes de enviar e usa os headers que a arena exige (`X-Team-Key` e `X-Tunnel-Skip-AntiPhishing-Page`). Dá para trocar a arena e a chave por variáveis de ambiente:

```bash
TEAM_KEY=outra-chave python enviar_time.py
ARENA_URL=http://127.0.0.1:8000 python enviar_time.py
```

O segundo comando envia o time para o próprio CRUD rodando localmente, que responde igual à arena: `201` no primeiro envio e `409` se a mesma teamKey for enviada de novo.
