from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlmodel import Field, Session, SQLModel, create_engine, select

CASAS_INICIAIS = [
    ("Stark", "O inverno está chegando", "Norte"),
    ("Lannister", "Ouça-me rugir", "Terras Ocidentais"),
    ("Targaryen", "Fogo e sangue", "Pedra do Dragão"),
    ("Baratheon", "Nossa é a fúria", "Terras da Tempestade"),
    ("Greyjoy", "Nós não semeamos", "Ilhas de Ferro"),
    ("Tyrell", "Crescendo fortes", "Campina"),
    ("Martell", "Insubmissos, não curvados, não quebrados", "Dorne"),
    ("Arryn", "Tão alto quanto a honra", "Vale"),
    ("Tully", "Família, dever, honra", "Terras Fluviais"),
]


class CasaBase(SQLModel):
    nome: str = Field(primary_key=True, min_length=1)
    lema: str = Field(min_length=1)
    regiao: str = Field(min_length=1)


class Casa(CasaBase, table=True):
    pass


class PersonagemBase(SQLModel):
    nome: str = Field(min_length=1)
    casa: str = Field(min_length=1, foreign_key="casa.nome")
    titulo: str | None = None
    idade: int | None = Field(default=None, ge=0)
    vivo: bool = True


class Personagem(PersonagemBase, table=True):
    id: int | None = Field(default=None, primary_key=True)


class PersonagemPublico(PersonagemBase):
    id: int


class CasaComPersonagens(CasaBase):
    personagens: list[PersonagemPublico] = []


engine = create_engine(
    f"sqlite:///{Path(__file__).with_name('westeros.db')}",
    connect_args={"check_same_thread": False},
)


def criar_banco(engine_alvo):
    SQLModel.metadata.create_all(engine_alvo)
    with Session(engine_alvo) as session:
        for nome, lema, regiao in CASAS_INICIAIS:
            if not session.get(Casa, nome):
                session.add(Casa(nome=nome, lema=lema, regiao=regiao))
        session.commit()


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    criar_banco(engine)
    yield


app = FastAPI(title="Cidadela de Westeros 🐉", lifespan=lifespan)


def buscar_personagem(session: Session, personagem_id: int):
    personagem = session.get(Personagem, personagem_id)
    if not personagem:
        raise HTTPException(status_code=404, detail=f"Personagem com id {personagem_id} não encontrado.")
    return personagem


def validar_casa(session: Session, nome: str):
    if not session.get(Casa, nome):
        raise HTTPException(status_code=404, detail=f"Casa '{nome}' não encontrada. Cadastre-a em POST /casas.")


@app.get("/")
def inicio():
    return {"mensagem": "Bem-vindo à Cidadela de Westeros! Acesse /docs"}


@app.post("/personagens", status_code=201, response_model=PersonagemPublico)
def cadastrar_personagem(dados: PersonagemBase, session: SessionDep):
    validar_casa(session, dados.casa)
    personagem = Personagem.model_validate(dados)
    session.add(personagem)
    session.commit()
    session.refresh(personagem)
    return personagem


@app.get("/personagens", response_model=list[PersonagemPublico])
def listar_personagens(
    session: SessionDep,
    casa: str | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
):
    consulta = select(Personagem)
    if casa:
        consulta = consulta.where(Personagem.casa == casa)
    return session.exec(consulta.offset(offset).limit(limit)).all()


@app.get("/personagens/{personagem_id}", response_model=PersonagemPublico)
def buscar(personagem_id: int, session: SessionDep):
    return buscar_personagem(session, personagem_id)


@app.put("/personagens/{personagem_id}", response_model=PersonagemPublico)
def atualizar_personagem(personagem_id: int, dados: PersonagemBase, session: SessionDep):
    personagem = buscar_personagem(session, personagem_id)
    validar_casa(session, dados.casa)
    personagem.sqlmodel_update(dados.model_dump())
    session.add(personagem)
    session.commit()
    session.refresh(personagem)
    return personagem


@app.delete("/personagens/{personagem_id}", status_code=204)
def remover_personagem(personagem_id: int, session: SessionDep):
    session.delete(buscar_personagem(session, personagem_id))
    session.commit()


@app.post("/casas", status_code=201, response_model=CasaBase)
def cadastrar_casa(dados: CasaBase, session: SessionDep):
    if session.get(Casa, dados.nome):
        raise HTTPException(status_code=409, detail=f"A casa '{dados.nome}' já está cadastrada.")
    casa = Casa.model_validate(dados)
    session.add(casa)
    session.commit()
    session.refresh(casa)
    return casa


@app.get("/casas", response_model=list[CasaBase])
def listar_casas(session: SessionDep):
    return session.exec(select(Casa)).all()


@app.get("/casas/{nome}", response_model=CasaComPersonagens)
def buscar_casa(nome: str, session: SessionDep):
    casa = session.get(Casa, nome)
    if not casa:
        raise HTTPException(status_code=404, detail=f"Casa '{nome}' não encontrada.")
    personagens = session.exec(select(Personagem).where(Personagem.casa == nome)).all()
    return CasaComPersonagens(**casa.model_dump(), personagens=personagens)
