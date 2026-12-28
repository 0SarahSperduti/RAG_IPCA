"""Recuperação e montagem do contexto, sem rede e sem Ollama."""

import chromadb
import pytest

import contexto
import ingest
import ipca_fontes as fontes
from panorama import panorama_atual


@pytest.fixture
def colecao(serie, projecoes, embedding, monkeypatch):
    cliente = chromadb.EphemeralClient()
    nome = "teste_ipca"
    if nome in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(nome)
    colecao = cliente.create_collection(
        nome, embedding_function=embedding, metadata={"hnsw:space": "cosine"}
    )
    combinada = fontes.serie_combinada(serie, projecoes)
    documentos = ingest.documentos_da_serie(serie) + ingest.documentos_das_projecoes(projecoes, combinada)
    colecao.add(
        ids=[d["id"] for d in documentos],
        documents=[d["texto"] for d in documentos],
        metadatas=[{"fonte": d["fonte"], "url": d["url"], "tipo": d["tipo"]} for d in documentos],
    )
    monkeypatch.setattr(contexto, "carregar_colecao", lambda: colecao)
    return colecao


def test_recupera_o_mes_pedido(colecao):
    trechos = contexto.recuperar("IPCA de dezembro 2024 variação acumulada no ano")
    assert len(trechos) == contexto.TRECHOS_RECUPERADOS
    assert "dezembro 2024" in trechos[0]["texto"]
    assert trechos[0]["fonte"].startswith("IBGE")
    assert 0 <= trechos[0]["distancia"] < trechos[-1]["distancia"] + 1e-9


def test_recupera_a_projecao_focus(colecao):
    trechos = contexto.recuperar("projeção oficial do IPCA por ano Focus Banco Central")
    assert any("Focus" in t["fonte"] for t in trechos[:2])


def test_contexto_tem_panorama_e_trechos_numerados(colecao, serie, projecoes):
    combinada = fontes.serie_combinada(serie, projecoes)
    trechos = contexto.recuperar("reajuste de aluguel")
    texto = contexto.montar_contexto(trechos, serie, projecoes, combinada)
    assert texto.startswith("DATA DA CONSULTA")
    assert "Mês de referência mais recente divulgado: dezembro 2024." in texto
    assert "Acumulado em 12 meses: 4.83%" in texto
    assert "[1] Fonte:" in texto and f"[{len(trechos)}] Fonte:" in texto


def test_panorama_traz_reajustes_estimados(serie, projecoes):
    combinada = fontes.serie_combinada(serie, projecoes)
    texto = panorama_atual(serie, projecoes, combinada)
    assert "pesquisa de 2024-12-27" in texto
    assert "IPCA projetado por ano: 2024: 4.89%; 2025: 4.96%" in texto


def test_responder_manda_regras_e_contexto_ao_modelo(monkeypatch):
    chamadas = {}

    def chat_falso(model, messages):
        chamadas["model"] = model
        chamadas["messages"] = messages
        return {"message": {"content": "resposta do modelo"}}

    monkeypatch.setattr(contexto.ollama, "chat", chat_falso)
    resposta = contexto.responder("llama3.2", "Qual o IPCA?", "CONTEXTO DE TESTE")

    assert resposta == "resposta do modelo"
    assert chamadas["model"] == "llama3.2"
    sistema, usuario = chamadas["messages"]
    assert sistema["role"] == "system" and "Nunca invente números" in sistema["content"]
    assert usuario["content"] == "CONTEXTO:\nCONTEXTO DE TESTE\n\nPERGUNTA: Qual o IPCA?"


def test_sem_ollama_nao_ha_modelos(monkeypatch):
    def falha():
        raise ConnectionError("ollama parado")

    monkeypatch.setattr(contexto.ollama, "list", falha)
    assert contexto.modelos_disponiveis() == []
