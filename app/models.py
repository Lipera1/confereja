from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def agora() -> datetime:
    return datetime.now(timezone.utc)


class Usuario(Base):
    __tablename__ = "usuario"
    __table_args__ = (
        CheckConstraint(
            "perfil in ('conferente','supervisor','gestor','admin')", name="ck_perfil"
        ),
    )

    id_usuario: Mapped[int] = mapped_column(Integer, primary_key=True)
    matricula: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    perfil: Mapped[str] = mapped_column(String(20), nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    tentativas_falhas: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class Documento(Base):
    __tablename__ = "documento"
    __table_args__ = (
        UniqueConstraint("tipo", "numero_origem", name="uq_documento_origem"),
        CheckConstraint("tipo in ('entrada','saida')", name="ck_tipo"),
        CheckConstraint(
            "etapa in ('recebimento','separacao','expedicao')", name="ck_etapa"
        ),
    )

    id_documento: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    numero_origem: Mapped[str] = mapped_column(String(40), nullable=False)
    etapa: Mapped[str] = mapped_column(String(20), nullable=False)
    importado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    itens: Mapped[list["ItemEsperado"]] = relationship(
        back_populates="documento", cascade="all, delete-orphan"
    )


class ItemEsperado(Base):
    __tablename__ = "item_esperado"
    __table_args__ = (
        UniqueConstraint("id_documento", "codigo_barras", name="uq_item_codigo"),
        CheckConstraint("quantidade_esperada > 0", name="ck_qtd_positiva"),
    )

    id_item: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_documento: Mapped[int] = mapped_column(ForeignKey("documento.id_documento"))
    codigo_barras: Mapped[str] = mapped_column(String(20), nullable=False)
    codigo_produto: Mapped[str | None] = mapped_column(String(30))
    descricao: Mapped[str | None] = mapped_column(String(200))
    quantidade_esperada: Mapped[int] = mapped_column(Integer, nullable=False)

    documento: Mapped[Documento] = relationship(back_populates="itens")


class Conferencia(Base):
    __tablename__ = "conferencia"
    __table_args__ = (
        CheckConstraint(
            "status in ('em_andamento','aguardando_aprovacao','concluida')",
            name="ck_status",
        ),
    )

    id_conferencia: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_documento: Mapped[int] = mapped_column(ForeignKey("documento.id_documento"))
    id_conferente: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"))
    status: Mapped[str] = mapped_column(String(25), default="em_andamento")
    iniciada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    concluida_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    documento: Mapped[Documento] = relationship()
    leituras: Mapped[list["Leitura"]] = relationship(back_populates="conferencia")
    excecoes: Mapped[list["Excecao"]] = relationship(back_populates="conferencia")


class Leitura(Base):
    __tablename__ = "leitura"

    id_leitura: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_conferencia: Mapped[int] = mapped_column(ForeignKey("conferencia.id_conferencia"))
    codigo_barras: Mapped[str] = mapped_column(String(20), nullable=False)
    resultado: Mapped[str] = mapped_column(String(20), nullable=False)
    lida_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    conferencia: Mapped[Conferencia] = relationship(back_populates="leituras")


class Excecao(Base):
    __tablename__ = "excecao"
    __table_args__ = (
        CheckConstraint(
            "status in ('pendente','aprovada','recusada')", name="ck_status_excecao"
        ),
    )

    id_excecao: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_conferencia: Mapped[int] = mapped_column(ForeignKey("conferencia.id_conferencia"))
    codigo_barras: Mapped[str] = mapped_column(String(20), nullable=False)
    motivo: Mapped[str] = mapped_column(String(60), nullable=False)
    justificativa: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="pendente")
    id_supervisor: Mapped[int | None] = mapped_column(ForeignKey("usuario.id_usuario"))
    decidida_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    conferencia: Mapped[Conferencia] = relationship(back_populates="excecoes")


class EventoAuditoria(Base):
    __tablename__ = "evento_auditoria"

    id_evento: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"))
    id_conferencia: Mapped[int | None] = mapped_column(
        ForeignKey("conferencia.id_conferencia")
    )
    tipo: Mapped[str] = mapped_column(String(40), nullable=False)
    detalhe: Mapped[str | None] = mapped_column(Text)
    registrado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
