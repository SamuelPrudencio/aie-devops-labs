"""API do agente — é o que vai para o Azure Web Apps (Aula 6).

uvicorn app:app --reload            (de dentro de agente/)
GET  /front                         formulário (com login)
POST /chamado {"texto": "..."}      (com login)

O login (HTTP Basic) vem de APP_USUARIO e APP_SENHA. Sem APP_SENHA o acesso é livre na máquina local;
no Azure App Service, as rotas protegidas ficam fechadas até a senha ser configurada.
"""

import os
import secrets

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field

import atendimento
import llm
from pagina import PAGINA

app = FastAPI(title="Atendimento Quantum Commerce")
basico = HTTPBasic(auto_error=False)


def exigir_login(dados: HTTPBasicCredentials | None = Depends(basico)) -> None:
    senha = os.environ.get("APP_SENHA", "")
    if not senha:
        if os.environ.get("WEBSITE_SITE_NAME"):  # definida pelo App Service
            raise HTTPException(503, "login não configurado: defina APP_SENHA no Web App")
        return
    usuario = os.environ.get("APP_USUARIO", "professor")
    if dados is not None:
        usuario_ok = secrets.compare_digest(dados.username.encode(), usuario.encode())
        senha_ok = secrets.compare_digest(dados.password.encode(), senha.encode())
        if usuario_ok and senha_ok:
            return
    raise HTTPException(401, "usuário ou senha inválidos", headers={"WWW-Authenticate": "Basic"})


class Chamado(BaseModel):
    texto: str = Field(max_length=6000)


@app.get("/")
def saude() -> dict:
    modelo = f"{llm.PROVEDOR}:{llm.MODELO}"
    return {"status": "ok", "prompt_versao": atendimento.PROMPT_VERSAO, "modelo": modelo}


@app.get("/front", response_class=HTMLResponse, dependencies=[Depends(exigir_login)])
def front() -> str:
    return PAGINA


@app.post("/chamado", dependencies=[Depends(exigir_login)])
def chamado(dados: Chamado) -> dict:
    return atendimento.atender(dados.texto)
