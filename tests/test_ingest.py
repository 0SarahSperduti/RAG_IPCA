import ingest


def test_chunks_tem_tamanho_e_sobreposicao():
    texto = "".join(str(i % 10) for i in range(2500))
    pedacos = ingest.dividir_em_chunks(texto, tamanho=1000, sobreposicao=200)
    assert [len(p) for p in pedacos[:2]] == [1000, 1000]
    assert pedacos[0][800:] == pedacos[1][:200]
    assert texto.endswith(pedacos[-1])


def test_chunks_curtos_sao_descartados():
    assert ingest.dividir_em_chunks("curto demais") == []


def test_documentos_da_serie(serie):
    documentos = ingest.documentos_da_serie(serie)
    por_id = {d["id"]: d for d in documentos}

    assert len(documentos) == len(serie) + 2
    dezembro = por_id["sidra-202412"]["texto"]
    assert "dezembro 2024" in dezembro
    assert "Variação mensal: 0.52%" in dezembro
    assert "Variação acumulada no ano: 4.83%" in dezembro

    resumo = por_id["sidra-resumo-reajuste"]["texto"]
    assert "R$ 1.000,00 passaria a R$ 1048.31" in resumo
    assert "nunca se somam" in resumo
    assert all(d["fonte"].startswith("IBGE") for d in documentos)


def test_mes_sem_acumulado_de_12_meses_nao_quebra(serie):
    documentos = ingest.documentos_da_serie(serie)
    janeiro_2023 = next(d for d in documentos if d["id"] == "sidra-202301")["texto"]
    assert "12 meses" not in janeiro_2023


def test_documentos_das_projecoes(serie, projecoes):
    combinada = ingest.fontes.serie_combinada(serie, projecoes)
    documentos = ingest.documentos_das_projecoes(projecoes, combinada)
    ids = [d["id"] for d in documentos]
    assert ids[:2] == ["focus-anuais", "focus-mensais"]
    assert "2025: 4.96%" in documentos[0]["texto"]
    assert {"focus-reajuste-202501", "focus-reajuste-202502", "focus-reajuste-202503"} <= set(ids)


def test_documentos_das_paginas():
    paginas = [{"titulo": "IBGE — IPCA", "url": "https://ibge", "texto": "palavra " * 400}]
    documentos = ingest.documentos_das_paginas(paginas)
    assert len(documentos) >= 3
    assert all(d["tipo"] == "pagina_oficial" and d["fonte"] == "IBGE — IPCA" for d in documentos)
