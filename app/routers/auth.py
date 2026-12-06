from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import MAX_TENTATIVAS_FALHAS
from app.database import get_db
from app.models import Usuario
from app.schemas import LoginEntrada, TokenSaida
from app.security import criar_token, verificar_senha

router = APIRouter(prefix="/auth", tags=["autenticação"])

MSG_GENERICA = "Matrícula ou senha inválidas"


@router.post("/login", response_model=TokenSaida)
def login(dados: LoginEntrada, db: Session = Depends(get_db)):
    usuario = db.scalar(select(Usuario).where(Usuario.matricula == dados.matricula))
    if usuario is None or not usuario.ativo:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, MSG_GENERICA)
    if usuario.tentativas_falhas >= MAX_TENTATIVAS_FALHAS:
        raise HTTPException(status.HTTP_423_LOCKED, "Usuário bloqueado; procure o supervisor")
    if not verificar_senha(dados.senha, usuario.senha_hash):
        usuario.tentativas_falhas += 1
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, MSG_GENERICA)
    usuario.tentativas_falhas = 0
    db.commit()
    return TokenSaida(
        access_token=criar_token(usuario.id_usuario, usuario.perfil),
        perfil=usuario.perfil,
        nome=usuario.nome,
    )
