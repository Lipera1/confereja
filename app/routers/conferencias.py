from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import exigir_perfil, usuario_atual
from app.models import Usuario
from app.schemas import (
    ConferenciaSaida,
    DecisaoExcecao,
    ExcecaoEntrada,
    ExcecaoSaida,
    LeituraEntrada,
    LeituraSaida,
)
from app.services import conferencia_service as svc
from app.services.regras import RESULTADO_OK

router = APIRouter(tags=["conferências"])


def _saida(conf) -> ConferenciaSaida:
    return ConferenciaSaida(
        id_conferencia=conf.id_conferencia,
        id_documento=conf.id_documento,
        numero_origem=conf.documento.numero_origem,
        status=conf.status,
        itens=svc.progresso(conf),
        concluida_em=conf.concluida_em,
    )


def _excecao_saida(e) -> ExcecaoSaida:
    return ExcecaoSaida(
        id_excecao=e.id_excecao,
        id_conferencia=e.id_conferencia,
        codigo_barras=e.codigo_barras,
        motivo=e.motivo,
        status=e.status,
    )


@router.post("/documentos/{id_documento}/conferencias", response_model=ConferenciaSaida)
def iniciar_conferencia(
    id_documento: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)
):
    return _saida(svc.iniciar(db, usuario, id_documento))


@router.get("/conferencias/{id_conferencia}", response_model=ConferenciaSaida)
def ver_conferencia(
    id_conferencia: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)
):
    return _saida(svc.obter_conferencia(db, id_conferencia))


@router.post("/conferencias/{id_conferencia}/leituras", response_model=LeituraSaida)
def registrar_leitura(
    id_conferencia: int,
    dados: LeituraEntrada,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    conf = svc.obter_conferencia(db, id_conferencia)
    leitura = svc.registrar_leitura(db, usuario, conf, dados.codigo_barras)
    return LeituraSaida(
        id_leitura=leitura.id_leitura,
        codigo_barras=leitura.codigo_barras,
        resultado=leitura.resultado,
        alerta=leitura.resultado != RESULTADO_OK,
    )


@router.post("/conferencias/{id_conferencia}/concluir", response_model=ConferenciaSaida)
def concluir_conferencia(
    id_conferencia: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)
):
    conf = svc.obter_conferencia(db, id_conferencia)
    return _saida(svc.concluir(db, usuario, conf))


@router.post(
    "/conferencias/{id_conferencia}/excecoes", response_model=ExcecaoSaida, status_code=201
)
def abrir_excecao(
    id_conferencia: int,
    dados: ExcecaoEntrada,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    conf = svc.obter_conferencia(db, id_conferencia)
    exc = svc.abrir_excecao(db, usuario, conf, dados.codigo_barras, dados.motivo, dados.justificativa)
    return _excecao_saida(exc)


@router.post("/excecoes/{id_excecao}/decisao", response_model=ExcecaoSaida)
def decidir_excecao(
    id_excecao: int,
    dados: DecisaoExcecao,
    db: Session = Depends(get_db),
    supervisor: Usuario = Depends(exigir_perfil("supervisor")),
):
    return _excecao_saida(svc.decidir_excecao(db, supervisor, id_excecao, dados.aprovar))
