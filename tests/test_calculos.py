import pytest

import ipca_fontes as fontes


def test_acumulado_composto_bate_com_ipca_oficial_de_2024(serie):
    meses_2024 = [m["mensal"] for m in serie if m["codigo"].startswith("2024")]
    assert fontes.ipca_acumulado(meses_2024) == pytest.approx(4.83, abs=0.005)


def test_acumulado_composto_bate_com_ipca_oficial_de_2023(serie):
    meses_2023 = [m["mensal"] for m in serie if m["codigo"].startswith("2023")]
    assert fontes.ipca_acumulado(meses_2023) == pytest.approx(4.62, abs=0.005)


def test_acumulado_composto_e_maior_que_a_soma():
    variacoes = [1.0, 1.0, 1.0]
    assert fontes.ipca_acumulado(variacoes) == pytest.approx(3.0301)
    assert fontes.ipca_acumulado(variacoes) > sum(variacoes)


def test_acumulado_sem_meses_e_zero():
    assert fontes.ipca_acumulado([]) == 0


def test_reajuste_de_aluguel_em_12_meses(serie):
    calculo = fontes.calcular_reajuste(1000.0, 12, serie)
    assert calculo["meses_considerados"] == 12
    assert calculo["periodo_inicio"] == "janeiro 2024"
    assert calculo["periodo_fim"] == "dezembro 2024"
    assert calculo["percentual"] == pytest.approx(4.8313, abs=0.001)
    assert calculo["valor_reajustado"] == pytest.approx(1048.31, abs=0.01)
    assert calculo["diferenca"] == pytest.approx(48.31, abs=0.01)


def test_reajuste_com_periodo_maior_que_a_serie_usa_tudo(serie):
    calculo = fontes.calcular_reajuste(2500.0, 120, serie)
    assert calculo["meses_considerados"] == len(serie)
    assert calculo["periodo_inicio"] == "janeiro 2023"


def test_reajuste_ignora_meses_sem_variacao(serie):
    serie[-1]["mensal"] = None
    calculo = fontes.calcular_reajuste(1000.0, 1, serie)
    assert calculo["periodo_fim"] == "novembro 2024"


def test_reajuste_sem_dados_da_erro():
    with pytest.raises(ValueError):
        fontes.calcular_reajuste(1000.0, 12, [{"mes": "x", "mensal": None}])


def test_serie_combinada_junta_realizado_e_projetado(serie, projecoes):
    combinada = fontes.serie_combinada(serie, projecoes)
    tipos = [p["tipo"] for p in combinada]
    assert tipos.count("realizado") == len(serie)
    # a projeção de 11/2024 já foi divulgada pelo IBGE, então fica de fora
    assert [p["codigo"] for p in combinada if p["tipo"] == "projetado"] == ["202501", "202502", "202503"]
    assert all(p["acumulado_12m"] is None for p in combinada[:11])
    assert combinada[23]["acumulado_12m"] == pytest.approx(4.83, abs=0.005)
    esperado = fontes.ipca_acumulado([p["variacao"] for p in combinada[-12:]])
    assert combinada[-1]["acumulado_12m"] == pytest.approx(esperado)
