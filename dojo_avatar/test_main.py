import copy

import pytest
from fastapi.testclient import TestClient

import main
from enviar_time import TIME

cliente = TestClient(main.app)
CHAVE = TIME["teamKey"]


@pytest.fixture(autouse=True)
def limpar_arena():
    main.equipes.clear()
    main.lutadores.clear()


def cabecalho(chave=CHAVE):
    return {"X-Team-Key": chave}


def cadastrar(time=TIME, chave=CHAVE):
    return cliente.post("/api/equipes", json=time, headers=cabecalho(chave))


def time_com(**alteracoes):
    time = copy.deepcopy(TIME)
    for campo, valor in alteracoes.items():
        time["lutadores"][0][campo] = valor
    return time


def test_time_da_equipe_respeita_as_regras():
    main.Equipe.model_validate(TIME)
    for lutador in TIME["lutadores"]:
        top3 = sorted(lutador["habilidades"], key=lutador["habilidades"].get, reverse=True)[:3]
        assert set(lutador["ordemCombate"]) == set(top3)


def test_cadastrar_equipe_valida():
    resposta = cadastrar()
    assert resposta.status_code == 201
    equipe = resposta.json()
    assert equipe["nome"] == TIME["nome"]
    assert len(equipe["lutadores"]) == 3
    assert all("id" in lutador and "ordemCombate" not in lutador for lutador in equipe["lutadores"])
    assert "teamKey" not in equipe


@pytest.mark.parametrize(
    "time",
    [
        {**TIME, "lutadores": TIME["lutadores"][:2]},
        {**TIME, "lutadores": TIME["lutadores"] + TIME["lutadores"][:1]},
        time_com(elemento="Metal"),
        time_com(elemento="ÁGUA"),
        time_com(elemento=""),
        time_com(habilidades={"FORCA": 100, "VELOCIDADE": 100, "STAMINA": 70, "INTELIGENCIA": 50, "DOMINIO_TECNICA": 45}),
        time_com(habilidades={"FORCA": 100, "VELOCIDADE": 85, "STAMINA": 70, "INTELIGENCIA": 60}),
        time_com(habilidades={"forca": 100, "VELOCIDADE": 85, "STAMINA": 70, "INTELIGENCIA": 60, "DOMINIO_TECNICA": 50}),
        time_com(ordemCombate=["FORCA", "FORCA", "STAMINA"]),
        time_com(ordemCombate=["FORCA", "VELOCIDADE"]),
        time_com(nome=""),
    ],
)
def test_ficha_fora_da_regra_retorna_400(time):
    resposta = cadastrar(time)
    assert resposta.status_code == 400
    assert resposta.json()["erro"] == "Erro de validação"
    assert resposta.json()["detalhes"]


def test_mensagem_de_erro_no_formato_da_arena():
    valores_repetidos = {"FORCA": 100, "VELOCIDADE": 100, "STAMINA": 70, "INTELIGENCIA": 50, "DOMINIO_TECNICA": 45}
    corpo = cadastrar(time_com(habilidades=valores_repetidos)).json()
    assert set(corpo) == {"timestamp", "status", "erro", "mensagem", "detalhes"}
    assert corpo["detalhes"] == ["lutadores[0].habilidades: Os valores devem ser exatamente 50, 60, 70, 85 e 100, sem repetição."]


def test_teamkey_curta_retorna_400():
    assert cadastrar({**TIME, "teamKey": "abc"}, chave="abc").status_code == 400


def test_header_ausente_retorna_400():
    assert cliente.post("/api/equipes", json=TIME).status_code == 400


def test_header_diferente_do_corpo_retorna_403():
    assert cadastrar(chave="outra-chave").status_code == 403


def test_teamkey_repetida_retorna_409():
    cadastrar()
    assert cadastrar().status_code == 409


def test_consultas_nao_mostram_ordem_de_combate():
    equipe_id = cadastrar().json()["id"]
    lutador_id = cliente.get(f"/api/equipes/{equipe_id}/lutadores").json()[0]["id"]
    assert cliente.get("/api/equipes").json()[0]["id"] == equipe_id
    assert "ordemCombate" not in cliente.get(f"/api/lutadores/{lutador_id}").json()
    assert cliente.get("/api/lutadores/999").status_code == 404
    assert cliente.get("/api/equipes/999").status_code == 404


def test_atualizar_lutador_exige_a_chave_da_equipe():
    lutador_id = cadastrar().json()["lutadores"][0]["id"]
    nova_ficha = {**TIME["lutadores"][0], "elemento": "AR"}
    assert cliente.put(f"/api/lutadores/{lutador_id}", json=nova_ficha, headers=cabecalho("chave-errada")).status_code == 403
    resposta = cliente.put(f"/api/lutadores/{lutador_id}", json=nova_ficha, headers=cabecalho())
    assert resposta.status_code == 200
    assert resposta.json()["elemento"] == "AR"


def test_trocar_so_a_ordem_de_combate():
    lutador_id = cadastrar().json()["lutadores"][0]["id"]
    url = f"/api/lutadores/{lutador_id}/ordem-combate"
    assert cliente.put(url, json=["FORCA", "FORCA", "STAMINA"], headers=cabecalho()).status_code == 422
    assert cliente.put(url, json=["forca", "VELOCIDADE", "STAMINA"], headers=cabecalho()).status_code == 400
    resposta = cliente.put(url, json=["INTELIGENCIA", "FORCA", "VELOCIDADE"], headers=cabecalho())
    assert resposta.status_code == 200
    assert resposta.json()["ordemCombate"] == ["INTELIGENCIA", "FORCA", "VELOCIDADE"]


def test_remover_e_repor_lutador():
    equipe = cadastrar().json()
    lutador_id = equipe["lutadores"][0]["id"]
    url_repor = f"/api/equipes/{equipe['id']}/lutadores"

    assert cliente.post(url_repor, json=TIME["lutadores"][0], headers=cabecalho()).status_code == 422
    assert cliente.delete(f"/api/lutadores/{lutador_id}", headers=cabecalho("chave-errada")).status_code == 403
    assert cliente.delete(f"/api/lutadores/{lutador_id}", headers=cabecalho()).status_code == 204
    assert len(cliente.get(f"/api/equipes/{equipe['id']}/lutadores").json()) == 2
    assert cliente.post(url_repor, json=TIME["lutadores"][0], headers=cabecalho()).status_code == 201
    assert len(cliente.get(f"/api/equipes/{equipe['id']}/lutadores").json()) == 3


def test_remover_equipe():
    equipe_id = cadastrar().json()["id"]
    assert cliente.delete(f"/api/equipes/{equipe_id}", headers=cabecalho()).status_code == 204
    assert cliente.get(f"/api/equipes/{equipe_id}").status_code == 404
    assert main.lutadores == {}
