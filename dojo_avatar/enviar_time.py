import os

import httpx

from main import Equipe

ARENA = os.getenv("ARENA_URL", "https://qz489507-8080.brs.devtunnels.ms")
TEAM_KEY = os.getenv("TEAM_KEY", "icaro-dojo-avatar")

TIME = {
    "nome": "Dobradores do Ícaro",
    "teamKey": TEAM_KEY,
    "lutadores": [
        {
            "nome": "ZUKO",
            "elemento": "FOGO",
            "habilidades": {"FORCA": 100, "VELOCIDADE": 85, "INTELIGENCIA": 70, "STAMINA": 60, "DOMINIO_TECNICA": 50},
            "ordemCombate": ["FORCA", "VELOCIDADE", "INTELIGENCIA"],
        },
        {
            "nome": "TOPH",
            "elemento": "TERRA",
            "habilidades": {"STAMINA": 100, "DOMINIO_TECNICA": 85, "FORCA": 70, "VELOCIDADE": 60, "INTELIGENCIA": 50},
            "ordemCombate": ["STAMINA", "DOMINIO_TECNICA", "FORCA"],
        },
        {
            "nome": "KATARA",
            "elemento": "AGUA",
            "habilidades": {"INTELIGENCIA": 100, "DOMINIO_TECNICA": 85, "VELOCIDADE": 70, "FORCA": 60, "STAMINA": 50},
            "ordemCombate": ["INTELIGENCIA", "DOMINIO_TECNICA", "VELOCIDADE"],
        },
    ],
}


def enviar_time():
    Equipe.model_validate(TIME)
    headers = {"X-Team-Key": TIME["teamKey"], "X-Tunnel-Skip-AntiPhishing-Page": "true"}
    try:
        resposta = httpx.post(f"{ARENA}/api/equipes", json=TIME, headers=headers, timeout=20)
    except httpx.HTTPError as erro:
        print(f"Não foi possível falar com a arena em {ARENA}: {erro}")
        return None
    print(resposta.status_code, resposta.text)
    return resposta


if __name__ == "__main__":
    enviar_time()
