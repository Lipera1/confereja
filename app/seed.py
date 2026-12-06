"""Cria as tabelas e usuários/documento de demonstração (dados fictícios)."""
from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Documento, ItemEsperado, Usuario
from app.security import gerar_hash


def main():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(Usuario).limit(1)):
            print("Banco já populado.")
            return
        db.add_all(
            [
                Usuario(matricula="1001", nome="Carlos (conferente)", perfil="conferente",
                        senha_hash=gerar_hash("demo1234")),
                Usuario(matricula="2001", nome="Ana (supervisora)", perfil="supervisor",
                        senha_hash=gerar_hash("demo1234")),
            ]
        )
        db.add(
            Documento(
                tipo="saida", numero_origem="PED-0001", etapa="expedicao",
                itens=[
                    ItemEsperado(codigo_barras="7891234500011", descricao="Tinta Acrílica Branco 18L", quantidade_esperada=2),
                    ItemEsperado(codigo_barras="7891234500028", descricao="Massa Corrida 25kg", quantidade_esperada=1),
                    ItemEsperado(codigo_barras="7891234500035", descricao="Rolo de Lã 23cm", quantidade_esperada=3),
                ],
            )
        )
        db.commit()
        print("Usuários de demonstração: 1001 (conferente) e 2001 (supervisor), senha demo1234")


if __name__ == "__main__":
    main()
