"""Serviço da conferência: orquestra regras puras, persistência e auditoria."""
from collections import Counter

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Conferencia,
    Documento,
    EventoAuditoria,
    Excecao,
    Leitura,
    Usuario,
    agora,
)
from app.services import regras


def registrar_evento(db: Session, usuario: Usuario, tipo: str, conferencia=None, detalhe=None):
    db.add(
        EventoAuditoria(
            id_usuario=usuario.id_usuario,
            id_conferencia=conferencia.id_conferencia if conferencia else None,
            tipo=tipo,
            detalhe=detalhe,
        )
    )


def _esperados(conf: Conferencia) -> dict[str, int]:
    return {i.codigo_barras: i.quantidade_esperada for i in conf.documento.itens}


def _lidos_ok(conf: Conferencia) -> dict[str, int]:
    return dict(
        Counter(l.codigo_barras for l in conf.leituras if l.resultado == regras.RESULTADO_OK)
    )


def _excecoes_aprovadas(conf: Conferencia) -> set[str]:
    return {e.codigo_barras for e in conf.excecoes if e.status == "aprovada"}


def obter_conferencia(db: Session, id_conferencia: int) -> Conferencia:
    conf = db.get(Conferencia, id_conferencia)
    if conf is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conferência não encontrada")
    return conf


def iniciar(db: Session, usuario: Usuario, id_documento: int) -> Conferencia:
    doc = db.get(Documento, id_documento)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Documento não encontrado")
    aberta = db.scalar(
        select(Conferencia).where(
            Conferencia.id_documento == id_documento,
            Conferencia.status != "concluida",
        )
    )
    if aberta:
        return aberta
    conf = Conferencia(id_documento=id_documento, id_conferente=usuario.id_usuario)
    db.add(conf)
    db.flush()
    registrar_evento(db, usuario, "inicio", conf)
    db.commit()
    db.refresh(conf)
    return conf


def registrar_leitura(db: Session, usuario: Usuario, conf: Conferencia, codigo: str) -> Leitura:
    if conf.status == "concluida":
        raise HTTPException(status.HTTP_409_CONFLICT, "Conferência já concluída")
    codigo = codigo.strip()
    resultado = regras.classificar_leitura(codigo, _esperados(conf), _lidos_ok(conf))
    leitura = Leitura(id_conferencia=conf.id_conferencia, codigo_barras=codigo, resultado=resultado)
    db.add(leitura)
    if resultado != regras.RESULTADO_OK:
        registrar_evento(db, usuario, f"divergencia_{resultado}", conf, codigo)
    db.commit()
    db.refresh(leitura)
    return leitura


def progresso(conf: Conferencia) -> list[dict]:
    lidos = _lidos_ok(conf)
    aprovadas = _excecoes_aprovadas(conf)
    return [
        {
            "codigo_barras": i.codigo_barras,
            "descricao": i.descricao,
            "esperado": i.quantidade_esperada,
            "lido": lidos.get(i.codigo_barras, 0),
            "excecao_aprovada": i.codigo_barras in aprovadas,
        }
        for i in conf.documento.itens
    ]


def concluir(db: Session, usuario: Usuario, conf: Conferencia) -> Conferencia:
    if conf.status == "concluida":
        return conf
    if any(e.status == "pendente" for e in conf.excecoes):
        registrar_evento(db, usuario, "conclusao_recusada", conf, "exceção pendente")
        db.commit()
        raise HTTPException(status.HTTP_409_CONFLICT, "Há exceção aguardando aprovação")
    pendentes = regras.itens_pendentes(_esperados(conf), _lidos_ok(conf), _excecoes_aprovadas(conf))
    if pendentes:
        detalhe = ", ".join(f"{p.codigo_barras} (faltam {p.faltante})" for p in pendentes)
        registrar_evento(db, usuario, "conclusao_recusada", conf, detalhe)
        db.commit()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            {"mensagem": "Conferência incompleta", "pendentes": detalhe},
        )
    # Conclusão e evento de auditoria na mesma transação.
    conf.status = "concluida"
    conf.concluida_em = agora()
    registrar_evento(db, usuario, "conclusao", conf)
    db.commit()
    db.refresh(conf)
    return conf


def abrir_excecao(db, usuario, conf, codigo, motivo, justificativa) -> Excecao:
    if codigo not in _esperados(conf):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Item não pertence ao documento")
    exc = Excecao(
        id_conferencia=conf.id_conferencia,
        codigo_barras=codigo,
        motivo=motivo,
        justificativa=justificativa,
    )
    db.add(exc)
    conf.status = "aguardando_aprovacao"
    registrar_evento(db, usuario, "excecao_aberta", conf, f"{codigo}: {motivo}")
    db.commit()
    db.refresh(exc)
    return exc


def decidir_excecao(db, supervisor, id_excecao: int, aprovar: bool) -> Excecao:
    exc = db.get(Excecao, id_excecao)
    if exc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Exceção não encontrada")
    if exc.status != "pendente":
        raise HTTPException(status.HTTP_409_CONFLICT, "Exceção já decidida")
    exc.status = "aprovada" if aprovar else "recusada"
    exc.id_supervisor = supervisor.id_usuario
    exc.decidida_em = agora()
    conf = exc.conferencia
    if not any(e.status == "pendente" for e in conf.excecoes):
        conf.status = "em_andamento"
    registrar_evento(db, supervisor, f"excecao_{exc.status}", conf, exc.codigo_barras)
    db.commit()
    db.refresh(exc)
    return exc
