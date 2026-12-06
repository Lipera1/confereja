import pytest

# Os testes de API dependem do FastAPI/SQLAlchemy; os testes de regras rodam sem eles.
fastapi = pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Documento, ItemEsperado, Usuario  # noqa: E402
from app.security import gerar_hash  # noqa: E402


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with TestingSession() as db:
        db.add_all(
            [
                Usuario(matricula="1001", nome="Carlos", perfil="conferente",
                        senha_hash=gerar_hash("senha-forte")),
                Usuario(matricula="2001", nome="Ana", perfil="supervisor",
                        senha_hash=gerar_hash("senha-forte")),
            ]
        )
        db.add(
            Documento(
                tipo="saida", numero_origem="PED-TESTE", etapa="expedicao",
                itens=[
                    ItemEsperado(codigo_barras="111", descricao="Tinta", quantidade_esperada=2),
                    ItemEsperado(codigo_barras="222", descricao="Massa", quantidade_esperada=1),
                ],
            )
        )
        db.commit()

    def _get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def token(client, matricula="1001", senha="senha-forte") -> dict:
    r = client.post("/api/auth/login", json={"matricula": matricula, "senha": senha})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
