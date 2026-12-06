"""Regras de negócio puras da conferência obrigatória (sem dependência de banco).

Mantidas isoladas para facilitar os testes unitários (pytest) e deixar
explícito o diferencial do MVP: não existe confirmação manual livre.
"""
from dataclasses import dataclass

RESULTADO_OK = "ok"
RESULTADO_FORA_DO_PEDIDO = "fora_do_pedido"
RESULTADO_EXCEDENTE = "excedente"


def classificar_leitura(
    codigo_barras: str,
    esperados: dict[str, int],
    lidos_ok: dict[str, int],
) -> str:
    """Classifica uma bipagem comparando com os itens esperados do documento.

    esperados: codigo_barras -> quantidade esperada
    lidos_ok: codigo_barras -> quantidade já lida com resultado "ok"
    """
    codigo = codigo_barras.strip()
    if codigo not in esperados:
        return RESULTADO_FORA_DO_PEDIDO
    if lidos_ok.get(codigo, 0) >= esperados[codigo]:
        return RESULTADO_EXCEDENTE
    return RESULTADO_OK


@dataclass
class ItemPendente:
    codigo_barras: str
    esperado: int
    lido: int

    @property
    def faltante(self) -> int:
        return self.esperado - self.lido


def itens_pendentes(
    esperados: dict[str, int],
    lidos_ok: dict[str, int],
    excecoes_aprovadas: set[str],
) -> list[ItemPendente]:
    """Lista os itens que ainda impedem a conclusão da conferência.

    Um item deixa de ser pendente quando todas as unidades foram bipadas
    ou quando existe exceção aprovada por um supervisor para ele.
    """
    pendentes = []
    for codigo, qtd in sorted(esperados.items()):
        if codigo in excecoes_aprovadas:
            continue
        lido = lidos_ok.get(codigo, 0)
        if lido < qtd:
            pendentes.append(ItemPendente(codigo, qtd, lido))
    return pendentes


def pode_concluir(
    esperados: dict[str, int],
    lidos_ok: dict[str, int],
    excecoes_aprovadas: set[str],
) -> bool:
    return not itens_pendentes(esperados, lidos_ok, excecoes_aprovadas)
