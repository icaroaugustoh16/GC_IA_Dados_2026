from datetime import datetime
from enum import Enum
from itertools import count
from typing import Annotated

from fastapi import FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

VALORES_PERMITIDOS = [50, 60, 70, 85, 100]


class Elemento(str, Enum):
    FOGO = "FOGO"
    AR = "AR"
    TERRA = "TERRA"
    AGUA = "AGUA"


class Habilidade(str, Enum):
    FORCA = "FORCA"
    VELOCIDADE = "VELOCIDADE"
    STAMINA = "STAMINA"
    INTELIGENCIA = "INTELIGENCIA"
    DOMINIO_TECNICA = "DOMINIO_TECNICA"


class Lutador(BaseModel):
    nome: str = Field(min_length=1)
    elemento: Elemento
    habilidades: dict[Habilidade, int]
    ordemCombate: list[Habilidade]

    @field_validator("habilidades")
    @classmethod
    def validar_habilidades(cls, habilidades):
        if set(habilidades) != set(Habilidade):
            raise ValueError("Informe as 5 habilidades: FORCA, VELOCIDADE, STAMINA, INTELIGENCIA e DOMINIO_TECNICA.")
        if sorted(habilidades.values()) != VALORES_PERMITIDOS:
            raise ValueError("Os valores devem ser exatamente 50, 60, 70, 85 e 100, sem repetição.")
        return habilidades

    @field_validator("ordemCombate")
    @classmethod
    def validar_ordem(cls, ordem):
        if len(ordem) != 3 or len(set(ordem)) != 3:
            raise ValueError("A ordem de combate precisa de 3 habilidades diferentes.")
        return ordem


class Equipe(BaseModel):
    nome: str = Field(min_length=1)
    teamKey: str = Field(min_length=4, max_length=40)
    lutadores: list[Lutador] = Field(min_length=3, max_length=3)


class ErroArena(Exception):
    def __init__(self, status: int, erro: str, mensagem: str, detalhes: list[str] | None = None):
        self.status = status
        self.erro = erro
        self.mensagem = mensagem
        self.detalhes = detalhes or []


ChaveEquipe = Annotated[str, Header(alias="X-Team-Key")]

app = FastAPI(title="Campeonato de Dobra 🔥🌪️🪨🌊")

equipes: dict[int, dict] = {}
lutadores: dict[int, dict] = {}
ids_equipe = count(1)
ids_lutador = count(1)


def resposta_erro(status: int, erro: str, mensagem: str, detalhes: list[str]):
    return JSONResponse(
        status_code=status,
        content={
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "status": status,
            "erro": erro,
            "mensagem": mensagem,
            "detalhes": detalhes,
        },
    )


@app.exception_handler(ErroArena)
async def tratar_erro_arena(request: Request, exc: ErroArena):
    return resposta_erro(exc.status, exc.erro, exc.mensagem, exc.detalhes)


def nome_do_campo(local: tuple) -> str:
    texto = ""
    for parte in local[1:]:
        if isinstance(parte, int):
            texto += f"[{parte}]"
        else:
            texto += f".{parte}" if texto else str(parte)
    return texto or str(local[0])


@app.exception_handler(RequestValidationError)
async def tratar_validacao(request: Request, exc: RequestValidationError):
    detalhes = [f"{nome_do_campo(e['loc'])}: {e['msg'].removeprefix('Value error, ')}" for e in exc.errors()]
    return resposta_erro(400, "Erro de validação", "Um ou mais campos estão inválidos.", detalhes)


def buscar_equipe(equipe_id: int):
    if equipe_id not in equipes:
        raise ErroArena(404, "Não encontrado", f"Equipe com id {equipe_id} não existe.")
    return equipes[equipe_id]


def buscar_lutador(lutador_id: int):
    if lutador_id not in lutadores:
        raise ErroArena(404, "Não encontrado", f"Lutador com id {lutador_id} não existe.")
    return lutadores[lutador_id]


def conferir_chave(equipe_id: int, chave: str):
    if buscar_equipe(equipe_id)["teamKey"] != chave:
        raise ErroArena(403, "Acesso negado", "A X-Team-Key não confere com a chave desta equipe.")


def ids_dos_lutadores(equipe_id: int):
    return [lutador_id for lutador_id, lutador in lutadores.items() if lutador["equipeId"] == equipe_id]


def lutador_publico(lutador_id: int):
    lutador = lutadores[lutador_id]
    return {
        "id": lutador_id,
        "equipeId": lutador["equipeId"],
        "nome": lutador["nome"],
        "elemento": lutador["elemento"],
        "habilidades": lutador["habilidades"],
    }


def lutador_completo(lutador_id: int):
    return {**lutador_publico(lutador_id), "ordemCombate": lutadores[lutador_id]["ordemCombate"]}


def equipe_publica(equipe_id: int):
    return {
        "id": equipe_id,
        "nome": equipes[equipe_id]["nome"],
        "lutadores": [lutador_publico(lutador_id) for lutador_id in ids_dos_lutadores(equipe_id)],
    }


def salvar_lutador(equipe_id: int, lutador: Lutador, lutador_id: int | None = None):
    lutador_id = lutador_id or next(ids_lutador)
    lutadores[lutador_id] = {"equipeId": equipe_id, **lutador.model_dump(mode="json")}
    return lutador_id


@app.post("/api/equipes", status_code=201)
def cadastrar_equipe(equipe: Equipe, chave: ChaveEquipe):
    if chave != equipe.teamKey:
        raise ErroArena(403, "Acesso negado", "A X-Team-Key do header precisa ser igual ao teamKey do corpo.")
    if any(existente["teamKey"] == equipe.teamKey for existente in equipes.values()):
        raise ErroArena(409, "Conflito", f"Já existe uma equipe com a teamKey '{equipe.teamKey}'.")
    equipe_id = next(ids_equipe)
    equipes[equipe_id] = {"nome": equipe.nome, "teamKey": equipe.teamKey}
    for lutador in equipe.lutadores:
        salvar_lutador(equipe_id, lutador)
    return equipe_publica(equipe_id)


@app.get("/api/equipes")
def listar_equipes():
    return [equipe_publica(equipe_id) for equipe_id in equipes]


@app.get("/api/equipes/{equipe_id}")
def consultar_equipe(equipe_id: int):
    buscar_equipe(equipe_id)
    return equipe_publica(equipe_id)


@app.get("/api/equipes/{equipe_id}/lutadores")
def listar_lutadores_da_equipe(equipe_id: int):
    buscar_equipe(equipe_id)
    return [lutador_publico(lutador_id) for lutador_id in ids_dos_lutadores(equipe_id)]


@app.get("/api/lutadores/{lutador_id}")
def consultar_lutador(lutador_id: int):
    buscar_lutador(lutador_id)
    return lutador_publico(lutador_id)


@app.put("/api/lutadores/{lutador_id}")
def atualizar_lutador(lutador_id: int, lutador: Lutador, chave: ChaveEquipe):
    equipe_id = buscar_lutador(lutador_id)["equipeId"]
    conferir_chave(equipe_id, chave)
    salvar_lutador(equipe_id, lutador, lutador_id)
    return lutador_completo(lutador_id)


@app.put("/api/lutadores/{lutador_id}/ordem-combate")
def atualizar_ordem_combate(lutador_id: int, ordem: list[Habilidade], chave: ChaveEquipe):
    lutador = buscar_lutador(lutador_id)
    conferir_chave(lutador["equipeId"], chave)
    if len(ordem) != 3 or len(set(ordem)) != 3:
        raise ErroArena(422, "Regra de negócio", "A ordem de combate precisa de 3 habilidades diferentes.")
    lutador["ordemCombate"] = [habilidade.value for habilidade in ordem]
    return lutador_completo(lutador_id)


@app.delete("/api/lutadores/{lutador_id}", status_code=204)
def remover_lutador(lutador_id: int, chave: ChaveEquipe):
    conferir_chave(buscar_lutador(lutador_id)["equipeId"], chave)
    del lutadores[lutador_id]


@app.post("/api/equipes/{equipe_id}/lutadores", status_code=201)
def repor_lutador(equipe_id: int, lutador: Lutador, chave: ChaveEquipe):
    conferir_chave(equipe_id, chave)
    if len(ids_dos_lutadores(equipe_id)) >= 3:
        raise ErroArena(422, "Regra de negócio", "A equipe já tem 3 lutadores. Remova um antes de repor.")
    return lutador_completo(salvar_lutador(equipe_id, lutador))


@app.delete("/api/equipes/{equipe_id}", status_code=204)
def remover_equipe(equipe_id: int, chave: ChaveEquipe):
    conferir_chave(equipe_id, chave)
    for lutador_id in ids_dos_lutadores(equipe_id):
        del lutadores[lutador_id]
    del equipes[equipe_id]
