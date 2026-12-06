"""Testes de integração da API (FastAPI TestClient + SQLite em memória)."""
from tests.conftest import token


def _iniciar(client, h):
    docs = client.get("/api/documentos", headers=h).json()
    r = client.post(f"/api/documentos/{docs[0]['id_documento']}/conferencias", headers=h)
    assert r.status_code == 200
    return r.json()["id_conferencia"]


def _bipar(client, h, conf, codigo):
    return client.post(f"/api/conferencias/{conf}/leituras", json={"codigo_barras": codigo}, headers=h)


def test_login_invalido_retorna_mensagem_generica(client):
    r = client.post("/api/auth/login", json={"matricula": "1001", "senha": "errada"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Matrícula ou senha inválidas"


def test_bloqueio_apos_cinco_tentativas(client):
    for _ in range(5):
        client.post("/api/auth/login", json={"matricula": "1001", "senha": "errada"})
    r = client.post("/api/auth/login", json={"matricula": "1001", "senha": "senha-forte"})
    assert r.status_code == 423


def test_rota_protegida_exige_token(client):
    assert client.get("/api/documentos").status_code == 401


def test_leitura_fora_do_pedido_gera_alerta(client):
    h = token(client)
    conf = _iniciar(client, h)
    r = _bipar(client, h, conf, "999")
    assert r.json()["resultado"] == "fora_do_pedido"
    assert r.json()["alerta"] is True


def test_conclusao_recusada_com_item_faltando(client):
    h = token(client)
    conf = _iniciar(client, h)
    _bipar(client, h, conf, "111")
    _bipar(client, h, conf, "111")
    r = client.post(f"/api/conferencias/{conf}/concluir", headers=h)
    assert r.status_code == 409
    assert "222" in r.json()["detail"]["pendentes"]


def test_conclusao_com_tudo_bipado(client):
    h = token(client)
    conf = _iniciar(client, h)
    for codigo in ["111", "111", "222"]:
        assert _bipar(client, h, conf, codigo).json()["resultado"] == "ok"
    r = client.post(f"/api/conferencias/{conf}/concluir", headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "concluida"


def test_conferente_nao_aprova_excecao(client):
    h = token(client)
    conf = _iniciar(client, h)
    exc = client.post(
        f"/api/conferencias/{conf}/excecoes",
        json={"codigo_barras": "222", "motivo": "etiqueta_danificada",
              "justificativa": "Etiqueta rasgada, código ilegível"},
        headers=h,
    ).json()
    r = client.post(f"/api/excecoes/{exc['id_excecao']}/decisao", json={"aprovar": True}, headers=h)
    assert r.status_code == 403


def test_excecao_aprovada_pelo_supervisor_permite_concluir(client):
    h = token(client)
    hs = token(client, "2001")
    conf = _iniciar(client, h)
    _bipar(client, h, conf, "111")
    _bipar(client, h, conf, "111")
    exc = client.post(
        f"/api/conferencias/{conf}/excecoes",
        json={"codigo_barras": "222", "motivo": "etiqueta_danificada",
              "justificativa": "Etiqueta rasgada, código ilegível"},
        headers=h,
    ).json()
    assert client.post(f"/api/conferencias/{conf}/concluir", headers=h).status_code == 409
    r = client.post(f"/api/excecoes/{exc['id_excecao']}/decisao", json={"aprovar": True}, headers=hs)
    assert r.json()["status"] == "aprovada"
    assert client.post(f"/api/conferencias/{conf}/concluir", headers=h).json()["status"] == "concluida"


def test_importacao_soma_codigos_repetidos_e_bloqueia_duplicado(client):
    hs = token(client, "2001")
    doc = {
        "tipo": "entrada", "numero_origem": "NF-10", "etapa": "recebimento",
        "itens": [
            {"codigo_barras": "333", "quantidade_esperada": 2},
            {"codigo_barras": "333", "quantidade_esperada": 3},
        ],
    }
    r = client.post("/api/documentos", json=doc, headers=hs)
    assert r.status_code == 201 and r.json()["total_itens"] == 1
    assert client.post("/api/documentos", json=doc, headers=hs).status_code == 409
