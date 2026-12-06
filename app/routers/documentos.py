from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import exigir_perfil, usuario_atual
from app.models import Documento, ItemEsperado, Usuario
from app.schemas import DocumentoEntrada, DocumentoSaida
from app.services.conferencia_service import registrar_evento

router = APIRouter(prefix="/documentos", tags=["documentos"])


def _saida(doc: Documento) -> DocumentoSaida:
    return DocumentoSaida(
        id_documento=doc.id_documento,
        tipo=doc.tipo,
        numero_origem=doc.numero_origem,
        etapa=doc.etapa,
        total_itens=len(doc.itens),
    )


@router.post("", response_model=DocumentoSaida, status_code=201)
def importar_documento(
    dados: DocumentoEntrada,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(exigir_perfil("supervisor", "admin")),
):
    """Importa uma nota de entrada ou pedido de saída (RF05)."""
    existe = db.scalar(
        select(Documento).where(
            Documento.tipo == dados.tipo, Documento.numero_origem == dados.numero_origem
        )
    )
    if existe:
        raise HTTPException(status.HTTP_409_CONFLICT, "Documento já importado")
    # Códigos repetidos na planilha têm as quantidades somadas.
    somados: dict[str, ItemEsperado] = {}
    for item in dados.itens:
        codigo = item.codigo_barras.strip()
        if codigo in somados:
            somados[codigo].quantidade_esperada += item.quantidade_esperada
        else:
            somados[codigo] = ItemEsperado(
                codigo_barras=codigo,
                codigo_produto=item.codigo_produto,
                descricao=item.descricao,
                quantidade_esperada=item.quantidade_esperada,
            )
    doc = Documento(
        tipo=dados.tipo,
        numero_origem=dados.numero_origem,
        etapa=dados.etapa,
        itens=list(somados.values()),
    )
    db.add(doc)
    db.flush()
    registrar_evento(db, usuario, "importacao", detalhe=f"{doc.tipo} {doc.numero_origem}")
    db.commit()
    db.refresh(doc)
    return _saida(doc)


@router.get("", response_model=list[DocumentoSaida])
def listar_documentos(db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    docs = db.scalars(select(Documento).order_by(Documento.importado_em.desc())).all()
    return [_saida(d) for d in docs]
