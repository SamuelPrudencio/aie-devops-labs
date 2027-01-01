"""Contratos de dados: o modelo propõe, o Pydantic valida."""

from typing import Literal

from pydantic import BaseModel, Field

Area = Literal[
    "entrega",
    "divergente_defeito",
    "fraude_vendedor",
    "falsificado",
    "artigo_proibido",
    "devolucao_ressarcimento",
]


class EncaminharChamado(BaseModel):
    """Encaminha o chamado para o especialista de uma área, que consultará as políticas."""

    area: Area = Field(description="Área responsável pelo problema principal do cliente.")
    resumo_do_caso: str = Field(description="Resumo fiel e neutro, só com o que o cliente relatou.")
    pedido_do_cliente: str = Field(description="O que o cliente quer. Se não disse, 'não informado'.")
    justificativa: str = Field(description="Por que esta área, considerando a classe do classificador.")


class EncaminharRevisaoHumana(BaseModel):
    """Envia o chamado a um atendente quando nenhuma área é responsável pelo problema."""

    motivo: str = Field(
        description="Explicação simples, dirigida ao cliente, de por que precisa de atendente."
    )


class BuscarPoliticas(BaseModel):
    """Busca trechos das políticas vigentes da Quantum Commerce."""

    consulta: str = Field(description="Tema e condições do caso em poucas palavras, sem dados pessoais.")


class Fundamento(BaseModel):
    afirmacao: str = Field(
        description="Regra, prazo, valor ou condição usada na resposta, como está no trecho."
    )
    trechos: list[str] = Field(description="IDs dos trechos recuperados que sustentam a afirmação.")


class Parecer(BaseModel):
    status: Literal["resolvido", "sem_politica_aplicavel", "revisao_humana"]
    resposta_cliente: str = Field(
        description="Mensagem ao cliente com o que a política determina. Copie prazos, valores e condições "
        "exatamente como estão no trecho. Sem IDs."
    )
    fundamentos: list[Fundamento] = Field(
        description="Cada regra citada, ligada aos trechos que a sustentam."
    )
