import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

URL_FRUITYVICE = "https://www.fruityvice.com/api/fruit"

app = FastAPI(title="API da Casa de Sucos 🍹")


# Modelo: o que o cliente envia para cadastrar um suco
class Suco(BaseModel):
    nome: str
    frutas: list[str] = Field(min_length=1, examples=[["banana", "strawberry"]])
    tem_gosto_de: str


# Modelo do bônus: só as frutas mudam no PUT
class AtualizacaoFrutas(BaseModel):
    frutas: list[str] = Field(min_length=1, examples=[["mango", "orange"]])


# "Banco de dados" em memória (um dicionário)
sucos = {}


def buscar_fruta(nome: str):
    try:
        resposta = requests.get(f"{URL_FRUITYVICE}/{nome.strip().lower()}", timeout=10)
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=503, detail="Não foi possível conectar à API Fruityvice. Tente novamente em instantes.")

    if resposta.status_code == 404:
        raise HTTPException(status_code=404, detail=f"A fruta '{nome}' não foi encontrada. Use o nome em inglês (ex: banana, apple, mango).")
    if resposta.status_code != 200:
        raise HTTPException(status_code=502, detail=f"A API Fruityvice respondeu com status {resposta.status_code}.")

    dados = resposta.json()
    # /fruit/all devolve uma lista, não uma fruta
    if not isinstance(dados, dict):
        raise HTTPException(status_code=404, detail=f"A fruta '{nome}' não foi encontrada. Use o nome em inglês (ex: banana, apple, mango).")

    return {
        "nome": dados["name"],
        "calorias": dados["nutritions"]["calories"],
        "acucar": dados["nutritions"]["sugar"],
    }


# Os valores da Fruityvice são por 100 g, então cada fruta conta como 100 g
def calcular_totais(frutas: list[str]):
    infos = [buscar_fruta(fruta) for fruta in frutas]
    total_calorias = sum(info["calorias"] for info in infos)
    total_acucar = round(sum(info["acucar"] for info in infos), 2)
    return total_calorias, total_acucar


@app.get("/")
def inicio():
    return {"mensagem": "Bem-vindo à API da Casa de Sucos! Acesse /docs"}


# GET - consultar uma fruta na Fruityvice
# Ex: /frutas/banana
@app.get("/frutas/{nome}")
def consultar_fruta(nome: str):
    return buscar_fruta(nome)


# POST - cadastrar um suco e calcular os valores nutricionais
@app.post("/sucos", status_code=201)
def cadastrar_suco(suco: Suco):
    total_calorias, total_acucar = calcular_totais(suco.frutas)
    novo_id = max(sucos.keys(), default=0) + 1
    sucos[novo_id] = {
        "id": novo_id,
        "nome": suco.nome,
        "frutas": suco.frutas,
        "tem_gosto_de": suco.tem_gosto_de,
        "total_calorias": total_calorias,
        "total_acucar": total_acucar,
    }
    return sucos[novo_id]


# GET - listar todos os sucos cadastrados
@app.get("/sucos")
def listar_sucos():
    return list(sucos.values())


# PUT (bônus) - trocar as frutas de um suco e recalcular
@app.put("/sucos/{suco_id}")
def atualizar_frutas(suco_id: int, atualizacao: AtualizacaoFrutas):
    if suco_id not in sucos:
        raise HTTPException(status_code=404, detail=f"Suco com id {suco_id} não encontrado.")
    total_calorias, total_acucar = calcular_totais(atualizacao.frutas)
    sucos[suco_id].update(
        frutas=atualizacao.frutas,
        total_calorias=total_calorias,
        total_acucar=total_acucar,
    )
    return sucos[suco_id]
