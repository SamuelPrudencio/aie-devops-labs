"""Grafo do atendimento (LangGraph).

    classificar -> orquestrar -+-> especialista_<área> (busca obrigatória no RAG + parecer) -+-> fim
                               +-> revisão humana -------------------------------------------+

O classificador é atendimento.classificar(). Quem decide a aresta depois do orquestrador é a função
chamada pelo modelo, validada pela aplicação. Cada especialista só cita o que recuperou.
"""

from typing import TypedDict, get_args

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.utils.function_calling import convert_to_openai_tool
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from . import modelo
from .schemas import Area, BuscarPoliticas, EncaminharChamado, EncaminharRevisaoHumana, Fundamento, Parecer

AREAS = get_args(Area)
TRECHOS_POR_BUSCA = 3


class Estado(TypedDict, total=False):
    chamado: str
    categoria: str
    decisao: dict
    documento: str
    resposta: str


def _ferramenta(nome: str, schema) -> dict:
    ferramenta = convert_to_openai_tool(schema)
    ferramenta["function"]["name"] = nome
    return ferramenta


def construir(classificar, buscar, prompt, preencher, completar_simulado):
    """Monta o grafo com as funções de atendimento.py (classificador, RAG e prompts versionados)."""

    def no_classificar(estado: Estado) -> dict:
        return {"categoria": classificar(estado["chamado"])}

    def no_orquestrar(estado: Estado) -> dict:
        categoria = estado["categoria"]
        ferramentas = [
            _ferramenta("encaminhar_chamado", EncaminharChamado),
            _ferramenta("encaminhar_revisao_humana", EncaminharRevisaoHumana),
        ]

        def simulado() -> dict:
            if categoria not in AREAS:
                return {"name": "encaminhar_revisao_humana", "args": {"motivo": "Caso fora das áreas."}}
            args = {"area": categoria, "resumo_do_caso": estado["chamado"]}
            args |= {"pedido_do_cliente": "não informado", "justificativa": "classe recebida"}
            return {"name": "encaminhar_chamado", "args": args}

        chamada = modelo.chamar_ferramenta(
            [
                SystemMessage(prompt("orquestrador")),
                HumanMessage(
                    f'Classe do classificador: {categoria}\nTexto do cliente:\n"""\n{estado["chamado"]}\n"""'
                ),
            ],
            ferramentas,
            simulado,
        )
        # A aplicação valida antes de executar a rota. Proposta inválida vai para um humano.
        try:
            if chamada["name"] == "encaminhar_chamado":
                dados = EncaminharChamado(**chamada["args"]).model_dump()
                return {"decisao": dados, "categoria": dados["area"]}
            return {"decisao": EncaminharRevisaoHumana(**chamada["args"]).model_dump()}
        except ValidationError:
            return {"decisao": {"motivo": "Não foi possível encaminhar o seu chamado automaticamente."}}

    def no_especialista(estado: Estado) -> dict:
        area, chamado, decisao = estado["categoria"], estado["chamado"], estado["decisao"]
        caso = (
            f"Resumo do orquestrador: {decisao['resumo_do_caso']}\n"
            f"Pedido do cliente: {decisao['pedido_do_cliente']}\n"
            f'Texto original:\n"""\n{chamado}\n"""'
        )
        busca = modelo.chamar_ferramenta(
            [
                SystemMessage(
                    f'Você é o especialista de "{area}". Chame buscar_politicas com a consulta '
                    "que recupera as regras aplicáveis ao caso."
                ),
                HumanMessage(caso),
            ],
            [_ferramenta("buscar_politicas", BuscarPoliticas)],
            lambda: {"name": "buscar_politicas", "args": {"consulta": chamado}},
        )
        consulta = str(busca["args"].get("consulta") or chamado)
        trechos = buscar(consulta, chamado, area)[:TRECHOS_POR_BUSCA]
        contexto = "\n\n".join(f"[{t['documento']}]\n{t['texto']}" for t in trechos)
        pedido = preencher(
            prompt("especialista"),
            categoria=area,
            documento=", ".join(t["documento"] for t in trechos),
            contexto=contexto,
            chamado=chamado,
        )

        def simulado() -> Parecer:
            primeiro = trechos[0]
            texto = completar_simulado(
                preencher(
                    prompt("especialista"),
                    categoria=area,
                    documento=primeiro["documento"],
                    contexto=primeiro["texto"],
                    chamado=chamado,
                )
            )
            fundamento = Fundamento(afirmacao=texto, trechos=[primeiro["documento"]])
            return Parecer(status="resolvido", resposta_cliente=texto, fundamentos=[fundamento])

        parecer = modelo.saida_estruturada([HumanMessage(pedido)], Parecer, simulado)

        # Só vale citação de trecho recuperado nesta execução. Sem fonte, o texto não vai ao cliente.
        recuperados = [t["documento"] for t in trechos]
        citados = [c.strip("[] ") for f in parecer.fundamentos for c in f.trechos]
        fontes = [c for c in citados if c in recuperados]
        if not fontes:
            return {
                "documento": "",
                "resposta": "Não encontrei uma regra nas políticas para orientar com "
                "segurança. Vou encaminhar seu chamado para um atendente humano.",
            }
        proprio = f"{area}.md"
        return {
            "documento": proprio if proprio in fontes else fontes[0],
            "resposta": parecer.resposta_cliente,
        }

    def no_revisao_humana(estado: Estado) -> dict:
        motivo = estado["decisao"]["motivo"]
        return {"documento": "", "resposta": f"{motivo} Vou encaminhar seu chamado para um atendente humano."}

    def rota(estado: Estado) -> str:
        area = estado["decisao"].get("area")
        return f"especialista_{area}" if area else "revisao_humana"

    grafo = StateGraph(Estado)
    grafo.add_node("classificar", no_classificar)
    grafo.add_node("orquestrar", no_orquestrar)
    grafo.add_node("revisao_humana", no_revisao_humana)
    for area in AREAS:
        grafo.add_node(f"especialista_{area}", no_especialista)
        grafo.add_edge(f"especialista_{area}", END)
    grafo.add_edge(START, "classificar")
    grafo.add_edge("classificar", "orquestrar")
    grafo.add_conditional_edges("orquestrar", rota, [f"especialista_{a}" for a in AREAS] + ["revisao_humana"])
    grafo.add_edge("revisao_humana", END)
    return grafo.compile()
