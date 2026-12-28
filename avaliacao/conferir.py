"""Regras de correção das respostas do chatbot (sem depender de LLM)."""

from __future__ import annotations

import re

_NUMERO = re.compile(r"-?\d[\d.,]*\d|-?\d")


def _candidatos(token: str) -> set[float]:
    """Interpretações possíveis de um número escrito em pt-BR ou en-US."""
    token = token.strip(".,")
    leituras = set()
    for decimal, milhar in ((",", "."), (".", ",")):
        if token.count(decimal) > 1:
            continue
        texto = token.replace(milhar, "").replace(decimal, ".")
        try:
            leituras.add(float(texto))
        except ValueError:
            pass
    return leituras


def numeros(texto: str) -> list[float]:
    """Todos os números que aparecem no texto, em todas as leituras plausíveis."""
    valores: list[float] = []
    for token in _NUMERO.findall(texto):
        valores.extend(_candidatos(token))
    return valores


def contem_numero(texto: str, esperado: float, tolerancia: float) -> bool:
    return any(abs(valor - esperado) <= tolerancia for valor in numeros(texto))


def contem_palavras(texto: str, grupos: list[list[str]]) -> bool:
    """Cada grupo precisa ter ao menos uma das palavras (sem diferenciar maiúsculas)."""
    minusculo = texto.lower()
    return all(any(p.lower() in minusculo for p in grupo) for grupo in grupos)


def resposta_correta(item: dict, resposta: str) -> bool:
    if item["tipo"] == "numero":
        return contem_numero(resposta, item["numero"], item["tolerancia"])
    return contem_palavras(resposta, item["palavras"])


def recuperacao_correta(item: dict, ids_recuperados: list[str]) -> bool | None:
    """None quando a pergunta não depende de um documento específico."""
    if not item["docs_esperados"]:
        return None
    return any(doc in ids_recuperados for doc in item["docs_esperados"])
