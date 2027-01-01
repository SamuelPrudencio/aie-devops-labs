"""Ponto único das chamadas com function calling e saída estruturada (LangChain).

Usa as mesmas variáveis de llm.py (LLM_PROVEDOR, LLM_MODELO, LLM_BASE_URL, LLM_API_KEY).
Com o provedor "simulado" não há rede: cada chamador informa a própria saída determinística.
"""

import os
from collections.abc import Callable
from functools import cache

import llm


@cache
def _criar():
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=llm.MODELO,
        base_url=os.environ.get("LLM_BASE_URL") or "http://localhost:11434/v1",
        api_key=os.environ.get("LLM_API_KEY") or "ollama",
        temperature=0,
        timeout=90,
        max_retries=6,  # cotas gratuitas devolvem 429; o cliente espera e repete
    )


def _real():
    if llm.PROVEDOR != "openai":
        raise ValueError(f"o multiagente aceita LLM_PROVEDOR 'openai' ou 'simulado', não {llm.PROVEDOR!r}")
    return _criar()


def chamar_ferramenta(mensagens: list, ferramentas: list, simulado: Callable[[], dict]) -> dict:
    """Obriga o modelo a chamar uma função. Devolve {"name": ..., "args": {...}}."""
    if llm.PROVEDOR == "simulado":
        return simulado()
    resposta = _real().bind_tools(ferramentas, tool_choice="any").invoke(mensagens)
    if not resposta.tool_calls:
        raise ValueError("o modelo não chamou nenhuma função")
    return resposta.tool_calls[0]  # o contrato é uma função por decisão


def saida_estruturada(mensagens: list, schema, simulado: Callable):
    if llm.PROVEDOR == "simulado":
        return simulado()
    return _real().with_structured_output(schema, method="function_calling").invoke(mensagens)
