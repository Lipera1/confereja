from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LoginEntrada(BaseModel):
    matricula: str
    senha: str


class TokenSaida(BaseModel):
    access_token: str
    token_type: str = "bearer"
    perfil: str
    nome: str


class ItemEntrada(BaseModel):
    codigo_barras: str = Field(min_length=1, max_length=20)
    codigo_produto: str | None = None
    descricao: str | None = None
    quantidade_esperada: int = Field(gt=0)


class DocumentoEntrada(BaseModel):
    tipo: Literal["entrada", "saida"]
    numero_origem: str = Field(min_length=1, max_length=40)
    etapa: Literal["recebimento", "separacao", "expedicao"]
    itens: list[ItemEntrada] = Field(min_length=1)


class DocumentoSaida(BaseModel):
    id_documento: int
    tipo: str
    numero_origem: str
    etapa: str
    total_itens: int


class LeituraEntrada(BaseModel):
    codigo_barras: str = Field(min_length=1, max_length=20)


class LeituraSaida(BaseModel):
    id_leitura: int
    codigo_barras: str
    resultado: str
    alerta: bool


class ItemProgresso(BaseModel):
    codigo_barras: str
    descricao: str | None
    esperado: int
    lido: int
    excecao_aprovada: bool


class ConferenciaSaida(BaseModel):
    id_conferencia: int
    id_documento: int
    numero_origem: str
    status: str
    itens: list[ItemProgresso]
    concluida_em: datetime | None = None


class ExcecaoEntrada(BaseModel):
    codigo_barras: str
    motivo: Literal["etiqueta_danificada", "sem_codigo", "produto_avariado", "outro"]
    justificativa: str = Field(min_length=10, max_length=500)


class DecisaoExcecao(BaseModel):
    aprovar: bool


class ExcecaoSaida(BaseModel):
    id_excecao: int
    id_conferencia: int
    codigo_barras: str
    motivo: str
    status: str
