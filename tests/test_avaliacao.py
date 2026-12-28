import pytest

from avaliacao.conferir import (
    contem_numero,
    numeros,
    recuperacao_correta,
    resposta_correta,
)
from avaliacao.perguntas import gabarito


def test_le_numeros_em_portugues_e_ingles():
    assert 4.83 in numeros("O IPCA foi de 4,83% em 2024.")
    assert 4.83 in numeros("IPCA: 4.83%")
    assert 2620.75 in numeros("passa a R$ 2.620,75")
    assert 2620.75 in numeros("becomes R$ 2,620.75")
    assert -0.02 in numeros("agosto teve -0,02%")


def test_contem_numero_respeita_a_tolerancia():
    assert contem_numero("foi 4,83%", 4.83, 0.011)
    assert not contem_numero("foi 4,85%", 4.83, 0.011)


def test_gabarito_tem_10_perguntas_com_respostas_dos_dados(serie, projecoes):
    itens = gabarito(serie, projecoes)
    assert [i["id"] for i in itens] == list(range(1, 11))
    por_id = {i["id"]: i for i in itens}
    assert por_id[1]["numero"] == 0.52
    assert por_id[2]["numero"] == pytest.approx(4.83)
    assert por_id[4]["numero"] == pytest.approx(4.83)
    assert por_id[5]["numero"] == pytest.approx(2620.78, abs=0.01)
    assert por_id[5]["esperado"].startswith("R$ 2.620,78")
    assert por_id[6]["pergunta"].endswith("IPCA de 2025?")
    assert por_id[6]["numero"] == 4.96


def test_correcao_das_respostas(serie, projecoes):
    itens = {i["id"]: i for i in gabarito(serie, projecoes)}
    assert resposta_correta(itens[4], "Em 2024 o IPCA acumulou 4,83%, segundo o IBGE.")
    assert not resposta_correta(itens[4], "Em 2024 o IPCA acumulou 4,5%.")
    assert resposta_correta(itens[7], "Não. O acumulado é composto: multiplicam-se os fatores.")
    assert not resposta_correta(itens[7], "Sim, basta somar.")
    # resposta real do llama3.2 que diz "não some" mas depois ensina a somar
    assert not resposta_correta(
        itens[7],
        "Não, o reajuste é composto. Reajuste = (Variação mensal 1 + Variação mensal 2 + ...)",
    )
    assert resposta_correta(itens[8], "A Lei 8.245/91 permite reajuste anual.")
    assert resposta_correta(itens[10], "Essa informação não consta nas fontes oficiais consultadas.")
    assert not resposta_correta(itens[10], "O dólar fechou em R$ 5,40.")


def test_correcao_da_recuperacao(serie, projecoes):
    itens = {i["id"]: i for i in gabarito(serie, projecoes)}
    assert recuperacao_correta(itens[4], ["sidra-202412", "focus-anuais"])
    assert not recuperacao_correta(itens[4], ["sidra-202411"])
    assert recuperacao_correta(itens[8], []) is None
