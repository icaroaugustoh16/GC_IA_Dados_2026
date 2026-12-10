import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, create_engine
from sqlmodel.pool import StaticPool

from main import app, criar_banco, get_session

ARYA = {"nome": "Arya Stark", "casa": "Stark", "titulo": "Ninguém", "idade": 18, "vivo": True}


@pytest.fixture
def cliente():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    criar_banco(engine)

    def get_session_teste():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_session_teste
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_cadastrar_personagem(cliente):
    resposta = cliente.post("/personagens", json=ARYA)
    assert resposta.status_code == 201
    assert resposta.json() == {**ARYA, "id": 1}


def test_vivo_padrao_true_e_opcionais(cliente):
    resposta = cliente.post("/personagens", json={"nome": "Jon Snow", "casa": "Stark"})
    assert resposta.status_code == 201
    assert resposta.json()["vivo"] is True
    assert resposta.json()["titulo"] is None
    assert resposta.json()["idade"] is None


@pytest.mark.parametrize(
    "dados",
    [
        {"casa": "Stark"},
        {"nome": "Arya Stark"},
        {"nome": "", "casa": "Stark"},
        {"nome": "Arya Stark", "casa": ""},
        {"nome": "Arya Stark", "casa": "Stark", "idade": -1},
    ],
)
def test_dados_invalidos_retornam_422(cliente, dados):
    assert cliente.post("/personagens", json=dados).status_code == 422


def test_listar_com_filtro_e_paginacao(cliente):
    cliente.post("/personagens", json=ARYA)
    cliente.post("/personagens", json={"nome": "Sansa Stark", "casa": "Stark"})
    cliente.post("/personagens", json={"nome": "Tyrion Lannister", "casa": "Lannister"})

    assert len(cliente.get("/personagens").json()) == 3
    assert [p["nome"] for p in cliente.get("/personagens", params={"casa": "Stark"}).json()] == ["Arya Stark", "Sansa Stark"]
    assert [p["nome"] for p in cliente.get("/personagens", params={"offset": 1, "limit": 1}).json()] == ["Sansa Stark"]


def test_buscar_atualizar_e_remover(cliente):
    personagem_id = cliente.post("/personagens", json=ARYA).json()["id"]

    assert cliente.get(f"/personagens/{personagem_id}").json()["nome"] == "Arya Stark"

    atualizado = cliente.put(f"/personagens/{personagem_id}", json={**ARYA, "titulo": "Sem rosto", "idade": 19})
    assert atualizado.status_code == 200
    assert atualizado.json()["titulo"] == "Sem rosto"
    assert atualizado.json()["idade"] == 19

    assert cliente.delete(f"/personagens/{personagem_id}").status_code == 204
    assert cliente.get(f"/personagens/{personagem_id}").status_code == 404


def test_personagem_inexistente_retorna_404(cliente):
    assert cliente.get("/personagens/99").status_code == 404
    assert cliente.put("/personagens/99", json=ARYA).status_code == 404
    assert cliente.delete("/personagens/99").status_code == 404


def test_casa_inexistente_retorna_404(cliente):
    assert cliente.post("/personagens", json={**ARYA, "casa": "Bolton"}).status_code == 404
    personagem_id = cliente.post("/personagens", json=ARYA).json()["id"]
    assert cliente.put(f"/personagens/{personagem_id}", json={**ARYA, "casa": "Bolton"}).status_code == 404


def test_casas(cliente):
    assert "Stark" in [c["nome"] for c in cliente.get("/casas").json()]

    bolton = {"nome": "Bolton", "lema": "Nossas lâminas são afiadas", "regiao": "Norte"}
    assert cliente.post("/casas", json=bolton).status_code == 201
    assert cliente.post("/casas", json=bolton).status_code == 409
    assert cliente.post("/personagens", json={"nome": "Ramsay Bolton", "casa": "Bolton"}).status_code == 201

    casa = cliente.get("/casas/Bolton").json()
    assert casa["lema"] == bolton["lema"]
    assert [p["nome"] for p in casa["personagens"]] == ["Ramsay Bolton"]
    assert cliente.get("/casas/Mormont").status_code == 404
