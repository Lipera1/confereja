"""Mede o tempo de resposta da bipagem (meta do RNF03: menos de 1 segundo por leitura).

Uso (com a API rodando e os dados de demonstração do seed):
    python scripts/medir_latencia.py [URL_BASE] [QUANTIDADE]
"""
import json
import statistics
import sys
import time
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000/api"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 30


def chamar(metodo, caminho, corpo=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(BASE + caminho, data=dados, headers=headers, method=metodo)
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def login(matricula):
    # Credenciais fictícias criadas pelo app/seed.py (ambiente de demonstração)
    return chamar("POST", "/auth/login", {"matricula": matricula, "senha": "demo1234"})["access_token"]


def main():
    supervisor = login("2001")
    conferente = login("1001")
    numero = f"MED-{int(time.time())}"
    doc = chamar(
        "POST",
        "/documentos",
        {
            "tipo": "saida",
            "numero_origem": numero,
            "etapa": "expedicao",
            "itens": [{"codigo_barras": "7891234599990", "descricao": "Item de medição", "quantidade_esperada": N}],
        },
        supervisor,
    )
    conf = chamar("POST", f"/documentos/{doc['id_documento']}/conferencias", token=conferente)

    tempos = []
    for _ in range(N):
        inicio = time.perf_counter()
        chamar(
            "POST",
            f"/conferencias/{conf['id_conferencia']}/leituras",
            {"codigo_barras": "7891234599990"},
            conferente,
        )
        tempos.append((time.perf_counter() - inicio) * 1000)

    final = chamar("POST", f"/conferencias/{conf['id_conferencia']}/concluir", token=conferente)
    tempos.sort()
    p95 = tempos[max(0, int(len(tempos) * 0.95) - 1)]
    print(f"Documento {numero}: {N} leituras, status final = {final['status']}")
    print(f"Média: {statistics.mean(tempos):.1f} ms | Mediana: {statistics.median(tempos):.1f} ms")
    print(f"P95: {p95:.1f} ms | Máximo: {tempos[-1]:.1f} ms | Meta: < 1000 ms")
    print("Resultado:", "ALCANÇADO" if tempos[-1] < 1000 else "NÃO ALCANÇADO")


if __name__ == "__main__":
    main()
