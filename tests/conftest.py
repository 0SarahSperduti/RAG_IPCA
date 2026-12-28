"""
Dados de teste offline: IPCA mensal de 2023 e 2024 como divulgado pelo IBGE
(tabela SIDRA 1737). Os acumulados são recalculados aqui e batem com os valores
oficiais do ano: 4,62% em 2023 e 4,83% em 2024.
"""

from __future__ import annotations

import hashlib
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

IPCA_MENSAL = {
    2023: [0.53, 0.84, 0.71, 0.61, 0.23, -0.08, 0.12, 0.23, 0.26, 0.24, 0.28, 0.56],
    2024: [0.42, 0.83, 0.16, 0.38, 0.46, 0.21, 0.38, -0.02, 0.44, 0.56, 0.39, 0.52],
}


def _acumulado(variacoes):
    return (math.prod(1 + v / 100 for v in variacoes) - 1) * 100


def montar_serie() -> list[dict]:
    serie = []
    todas = []
    for ano, variacoes in IPCA_MENSAL.items():
        for indice, variacao in enumerate(variacoes):
            todas.append(variacao)
            serie.append(
                {
                    "codigo": f"{ano}{indice + 1:02d}",
                    "mes": f"{MESES[indice]} {ano}",
                    "mensal": variacao,
                    "no_ano": round(_acumulado(variacoes[: indice + 1]), 2),
                    "em_12_meses": round(_acumulado(todas[-12:]), 2) if len(todas) >= 12 else None,
                }
            )
    return serie


@pytest.fixture
def serie() -> list[dict]:
    return montar_serie()


@pytest.fixture
def projecoes() -> dict:
    return {
        "data_pesquisa": "2024-12-27",
        "mensais": [
            {"codigo": "202411", "mes": "11/2024", "mediana": 0.30, "respondentes": 50},
            {"codigo": "202501", "mes": "01/2025", "mediana": 0.15, "respondentes": 50},
            {"codigo": "202502", "mes": "02/2025", "mediana": 1.30, "respondentes": 50},
            {"codigo": "202503", "mes": "03/2025", "mediana": 0.50, "respondentes": 50},
        ],
        "anuais": [
            {"ano": "2024", "mediana": 4.89},
            {"ano": "2025", "mediana": 4.96},
            {"ano": "2026", "mediana": 4.01},
        ],
    }


class EmbeddingDeTeste:
    """Embedding determinístico (saco de palavras com hash) para testar o RAG sem rede."""

    DIMENSOES = 256

    def __call__(self, input):  # noqa: A002 (nome exigido pelo ChromaDB)
        vetores = []
        for texto in input:
            vetor = [0.0] * self.DIMENSOES
            for palavra in texto.lower().replace(",", " ").replace(".", " ").split():
                posicao = int(hashlib.md5(palavra.encode()).hexdigest(), 16) % self.DIMENSOES
                vetor[posicao] += 1.0
            norma = math.sqrt(sum(v * v for v in vetor)) or 1.0
            vetores.append([v / norma for v in vetor])
        return vetores

    @staticmethod
    def name() -> str:
        return "embedding-de-teste"

    def embed_query(self, input):  # noqa: A002
        return self(input)

    def embed_documents(self, input):  # noqa: A002
        return self(input)

    @staticmethod
    def supported_spaces() -> list[str]:
        return ["cosine", "l2", "ip"]

    def is_legacy(self) -> bool:
        return False

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config):
        return EmbeddingDeTeste()


@pytest.fixture
def embedding():
    return EmbeddingDeTeste()
