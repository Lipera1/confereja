# ConfereJá – Gama Distribuidora de Tintas

MVP de **conferência obrigatória por código de barras** para recebimento, separação e expedição.
Projeto acadêmico da disciplina Projeto de Software (CST em Análise e Desenvolvimento de Sistemas – Cruzeiro do Sul).

## Problema
Na Gama Distribuidora de Tintas, o estoque do sistema não bate com o estoque físico. A bipagem existe,
mas não é obrigatória: o conferente pode confirmar "no olho", sem registro de quem conferiu ou de como.

## O que o MVP faz
| Requisito | Situação |
|---|---|
| RF01 – Login por matrícula e senha (Argon2id + JWT), perfis conferente/supervisor, bloqueio após 5 tentativas | ✅ |
| RF02 – Registro de cada bipagem com comparação imediata (ok / fora do pedido / excedente) e alerta visual + sonoro | ✅ |
| RF03 – Conclusão só com tudo bipado ou coberto por exceção aprovada (sem confirmação manual) | ✅ |
| RF04 – Exceção com motivo e justificativa, aprovada apenas pelo supervisor | ✅ |
| RF05 – Importação de documentos (nota/pedido) com soma de códigos repetidos e bloqueio de duplicados | ✅ (via API) |
| RF06 – Painel da gestão | Próximo incremento |

Toda ação relevante gera um **evento de auditoria** (início, divergência, exceção, conclusão e conclusão recusada).

## Tecnologias
- **Back-end:** Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL 16
- **Segurança:** argon2-cffi (Argon2id), PyJWT, consultas parametrizadas via ORM
- **Front-end:** PWA leve em HTML/CSS/JavaScript (alertas com cor + ícone + texto + som)
- **Testes:** pytest + TestClient (SQLite em memória)
- **CI:** GitHub Actions (roda os testes a cada push e pull request)

## Estrutura
```
app/
  main.py                 # aplicação FastAPI
  models.py               # entidades: Usuario, Documento, ItemEsperado, Conferencia, Leitura, Excecao, EventoAuditoria
  security.py             # hash Argon2id e tokens JWT
  routers/                # rotas da API (auth, documentos, conferências)
  services/regras.py      # regras puras da conferência
  services/conferencia_service.py
  seed.py                 # dados fictícios de demonstração
frontend/                 # PWA usada no coletor
tests/                    # testes unitários e de integração
```

## Como executar
Com Docker:
```bash
docker compose up --build
```
Acesse http://localhost:8000 (interface) ou http://localhost:8000/docs (documentação da API).
Usuários de demonstração (dados fictícios): `1001` conferente e `2001` supervisor, senha `demo1234`.

Sem Docker (Python 3.12):
```bash
pip install -r requirements.txt
DATABASE_URL=sqlite:///conferaja.db python -m app.seed
DATABASE_URL=sqlite:///conferaja.db uvicorn app.main:app --reload
```

## Testes
```bash
pytest -v
```

## Autor
Felipi Flor de Souza – [@Lipera1](https://github.com/Lipera1)
