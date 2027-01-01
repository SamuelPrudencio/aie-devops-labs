"""Smoke test da API que vai para o Azure Web Apps."""

from fastapi.testclient import TestClient

import app
import llm


def test_saude():
    assert TestClient(app.app).get("/").json()["status"] == "ok"


def test_chamado(monkeypatch):
    monkeypatch.setattr(llm, "PROVEDOR", "simulado")
    resposta = TestClient(app.app).post("/chamado", json={"texto": "meu pedido está atrasado"})
    assert resposta.status_code == 200
    assert resposta.json()["categoria"] == "entrega"


def test_login_protege_front_e_chamado(monkeypatch):
    monkeypatch.setattr(llm, "PROVEDOR", "simulado")
    monkeypatch.setenv("APP_SENHA", "senha-de-teste")
    cliente = TestClient(app.app)
    corpo = {"texto": "meu pedido está atrasado"}
    assert cliente.get("/").status_code == 200
    assert cliente.get("/front").status_code == 401
    assert cliente.post("/chamado", json=corpo).status_code == 401
    assert cliente.post("/chamado", json=corpo, auth=("professor", "errada")).status_code == 401
    assert cliente.get("/front", auth=("professor", "senha-de-teste")).status_code == 200
    assert cliente.post("/chamado", json=corpo, auth=("professor", "senha-de-teste")).status_code == 200


def test_no_azure_sem_senha_fica_fechado(monkeypatch):
    monkeypatch.delenv("APP_SENHA", raising=False)
    monkeypatch.setenv("WEBSITE_SITE_NAME", "app-de-teste")
    assert TestClient(app.app).get("/front").status_code == 503
