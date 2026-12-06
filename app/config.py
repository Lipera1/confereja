import os

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://conferaja:conferaja@localhost:5432/conferaja"
)
JWT_SECRET = os.getenv("JWT_SECRET", "troque-esta-chave-em-producao")
JWT_ALGORITHM = "HS256"
JWT_EXPIRA_MINUTOS = int(os.getenv("JWT_EXPIRA_MINUTOS", "480"))
MAX_TENTATIVAS_FALHAS = 5
