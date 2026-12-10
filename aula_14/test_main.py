from fastapi.testclient import TestClient

from main import app

cliente = TestClient(app)


def test_api_casa_de_sucos():
    # GET /frutas/{nome}: só nome, calorias e açúcar
    banana = cliente.get("/frutas/banana")
    assert banana.status_code == 200
    assert set(banana.json()) == {"nome", "calorias", "acucar"}

    # Fruta inexistente: 404 com mensagem amigável
    erro = cliente.get("/frutas/abacaxi-voador")
    assert erro.status_code == 404
    assert "não foi encontrada" in erro.json()["detail"]

    # POST /sucos: soma 100 g de cada fruta
    morango = cliente.get("/frutas/strawberry").json()
    suco = cliente.post("/sucos", json={"nome": "Vitamina Tropical", "frutas": ["banana", "strawberry"], "tem_gosto_de": "Tamarindo"})
    assert suco.status_code == 201
    assert suco.json()["total_calorias"] == banana.json()["calorias"] + morango["calorias"]
    assert suco.json()["total_acucar"] == round(banana.json()["acucar"] + morango["acucar"], 2)

    # POST com fruta inexistente não cadastra nada
    assert cliente.post("/sucos", json={"nome": "X", "frutas": ["banana", "xyz"], "tem_gosto_de": "Nada"}).status_code == 404

    # GET /sucos: lista o suco cadastrado
    assert cliente.get("/sucos").json() == [suco.json()]

    # PUT /sucos/{id}: troca as frutas e recalcula
    novo = cliente.put(f"/sucos/{suco.json()['id']}", json={"frutas": ["banana"]})
    assert novo.status_code == 200
    assert novo.json()["total_calorias"] == banana.json()["calorias"]
    assert cliente.put("/sucos/999", json={"frutas": ["banana"]}).status_code == 404


if __name__ == "__main__":
    test_api_casa_de_sucos()
    print("Todos os testes passaram!")
