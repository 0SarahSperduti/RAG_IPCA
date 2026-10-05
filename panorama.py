from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

import ipca_fontes as fontes


@st.cache_data(ttl=21600, show_spinner=False)
def carregar_serie() -> list[dict]:
    """Série oficial do IPCA direto da API do SIDRA/IBGE (cache de 6 horas)."""
    return fontes.coletar_serie_ipca()


@st.cache_data(ttl=21600, show_spinner=False)
def carregar_projecoes() -> dict:
    """Projeção oficial: mediana da pesquisa Focus do Banco Central."""
    return fontes.coletar_projecoes_focus()


def para_data(codigo: str) -> pd.Timestamp:
    """'202608' -> Timestamp do primeiro dia do mês, para o eixo x dos gráficos."""
    return pd.Timestamp(int(codigo[:4]), int(codigo[4:]), 1)


def quadro(combinada: list[dict], tipo: str, limite: int) -> pd.DataFrame:
    pontos = [p for p in combinada if p["tipo"] == tipo]
    pontos = pontos[-limite:] if tipo == "realizado" else pontos[:limite]
    quadro_dados = pd.DataFrame(
        {
            "Variação mensal (%)": [p["variacao"] for p in pontos],
            "Acumulado 12 meses (%)": [p["acumulado_12m"] for p in pontos],
        },
        index=pd.DatetimeIndex([para_data(p["codigo"]) for p in pontos], name="Mês"),
    )
    return quadro_dados


def panorama_atual(serie: list[dict], projecoes: dict, combinada: list[dict]) -> str:
    """
    Bloco factual montado direto das APIs e sempre incluído no contexto.
    A busca vetorial não distingue bem um mês do outro, então os números do
    momento entram de forma determinística para o modelo nunca errar o "hoje".
    """
    ultimo = serie[-1]
    linhas = [
        f"DATA DA CONSULTA: {date.today().strftime('%d/%m/%Y')}.",
        "CENÁRIO ATUAL (IBGE/SIDRA tabela 1737, dado oficial já divulgado):",
        f"- Mês de referência mais recente divulgado: {ultimo['mes']}.",
        f"- Variação mensal: {ultimo['mensal']:.2f}%.",
        f"- Acumulado no ano: {ultimo['no_ano']:.2f}%.",
        f"- Acumulado em 12 meses: {ultimo['em_12_meses']:.2f}%"
        " (índice usado no reajuste anual de contratos indexados ao IPCA).",
    ]
    for janela in (6, 24, 36):
        calculo = fontes.calcular_reajuste(1000.0, janela, serie)
        linhas.append(
            f"- Acumulado em {calculo['meses_considerados']} meses "
            f"({calculo['periodo_inicio']} a {calculo['periodo_fim']}): {calculo['percentual']:.2f}%."
        )

    anuais = "; ".join(f"{a['ano']}: {a['mediana']:.2f}%" for a in projecoes["anuais"][:4])
    proximos = "; ".join(
        f"{m['mes']}: {m['mediana']:.2f}%" for m in projecoes["mensais"][:6]
    )
    # Cada mês futuro aqui é o reajuste estimado de um contrato que faz aniversário nele.
    reajustes = "; ".join(
        f"{p['mes']}: {p['acumulado_12m']:.2f}%"
        for p in combinada
        if p["tipo"] == "projetado" and p["acumulado_12m"] is not None
    )
    linhas += [
        "",
        f"CENÁRIO PROJETADO (mediana Focus/Banco Central, pesquisa de {projecoes['data_pesquisa']}):",
        f"- IPCA projetado por ano: {anuais}.",
        f"- Próximos meses projetados: {proximos}.",
        f"- Reajuste estimado por mês de aniversário do contrato (acumulado 12 meses): {reajustes}.",
        "- Projeção é estimativa de mercado, não é índice oficial fechado.",
    ]
    return "\n".join(linhas)
