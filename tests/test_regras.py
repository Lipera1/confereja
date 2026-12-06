"""Testes unitários das regras puras da conferência (critérios de aceite em Gherkin)."""
from app.services.regras import (
    RESULTADO_EXCEDENTE,
    RESULTADO_FORA_DO_PEDIDO,
    RESULTADO_OK,
    classificar_leitura,
    itens_pendentes,
    pode_concluir,
)

ESPERADOS = {"111": 2, "222": 1}


def test_codigo_do_pedido_dentro_da_quantidade_e_ok():
    # Dado um pedido com 2 unidades de 111, quando bipo a 1ª, então o resultado é ok
    assert classificar_leitura("111", ESPERADOS, {}) == RESULTADO_OK


def test_codigo_fora_do_pedido_gera_alerta():
    # Dado um pedido sem o código 999, quando 999 é bipado, então é fora_do_pedido
    assert classificar_leitura("999", ESPERADOS, {}) == RESULTADO_FORA_DO_PEDIDO


def test_bipar_alem_da_quantidade_e_excedente():
    assert classificar_leitura("222", ESPERADOS, {"222": 1}) == RESULTADO_EXCEDENTE


def test_espacos_do_leitor_sao_ignorados():
    assert classificar_leitura(" 111 ", ESPERADOS, {}) == RESULTADO_OK


def test_nao_conclui_com_item_faltando():
    # Dado 3 unidades esperadas e 2 bipadas, quando tento concluir, então é recusado
    pendentes = itens_pendentes(ESPERADOS, {"111": 2}, set())
    assert [p.codigo_barras for p in pendentes] == ["222"]
    assert pendentes[0].faltante == 1
    assert not pode_concluir(ESPERADOS, {"111": 2}, set())


def test_conclui_quando_tudo_foi_bipado():
    assert pode_concluir(ESPERADOS, {"111": 2, "222": 1}, set())


def test_excecao_aprovada_libera_item():
    assert pode_concluir(ESPERADOS, {"111": 2}, {"222"})
