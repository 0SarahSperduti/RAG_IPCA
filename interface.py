from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

import ipca_fontes as fontes
from contexto import modelos_disponiveis, montar_contexto, recuperar, responder
from panorama import quadro


def configurar_pagina() -> None:
    st.set_page_config(page_title="Consultor de IPCA ", layout="centered", page_icon="")
    st.title("Consultor de IPCA para Imóveis")
    st.caption(
        f"Consulta de {date.today().strftime('%d/%m/%Y')} · RAG com LLM local · "
        "IBGE (SIDRA + portal), FGV IBRE e Focus/Banco Central"
    )


def barra_lateral(serie: list[dict]) -> str | None:
    """Calculadora de reajuste e escolha do modelo. Devolve o modelo selecionado."""
    st.sidebar.header("Calculadora de reajuste")
    st.sidebar.caption("Aplica o IPCA acumulado do período que você escolher.")

    valor_atual = st.sidebar.number_input(
        "Valor atual do aluguel (R$)",
        min_value=0.01,
        value=2500.0,
        step=100.0,
    )
    meses = st.sidebar.slider(
        "Período do reajuste (meses)",
        min_value=1,
        max_value=len(serie),
        value=min(12, len(serie)),
        help="12 meses é o reajuste anual típico de contrato de locação.",
    )

    calculo = fontes.calcular_reajuste(valor_atual, meses, serie)

    st.sidebar.metric("IPCA acumulado no período", f"{calculo['percentual']:.2f}%")
    st.sidebar.metric(
        "Novo valor do aluguel",
        f"R$ {calculo['valor_reajustado']:,.2f}",
        delta=f"R$ {calculo['diferenca']:,.2f}",
    )
    st.sidebar.caption(
        f"Período: {calculo['periodo_inicio']} a {calculo['periodo_fim']} "
        f"({calculo['meses_considerados']} meses)."
    )

    with st.sidebar.expander("Ver variação mês a mês"):
        st.dataframe(
            pd.DataFrame(
                [{"Mês": m["mes"], "Variação (%)": m["mensal"]} for m in calculo["detalhe_mensal"]]
            ),
            hide_index=True,
            width="stretch",
        )

    st.sidebar.divider()
    modelos = modelos_disponiveis()
    if not modelos:
        st.sidebar.error("Nenhum modelo local encontrado no Ollama.")
        return None
    return st.sidebar.selectbox("Modelo local (Ollama)", modelos)


def abas_indicadores(serie: list[dict], projecoes: dict, combinada: list[dict]) -> None:
    ultimo = serie[-1]
    proximos_12 = [p for p in combinada if p["tipo"] == "projetado"][:12]
    acumulado_projetado = fontes.ipca_acumulado([p["variacao"] for p in proximos_12])

    aba_atual, aba_futuro = st.tabs(["📊 Cenário atual (hoje)", "🔮 Cenário projetado"])

    with aba_atual:
        col1, col2, col3 = st.columns(3)
        col1.metric(f"Mensal · {ultimo['mes']}", f"{ultimo['mensal']:.2f}%")
        col2.metric("Acumulado no ano", f"{ultimo['no_ano']:.2f}%")
        col3.metric("Acumulado 12 meses", f"{ultimo['em_12_meses']:.2f}%")
        st.line_chart(quadro(combinada, "realizado", 24))
        st.caption(
            f"Últimos 24 meses já divulgados pelo IBGE · último fechamento: {ultimo['mes']} · "
            "fonte: IBGE/SIDRA tabela 1737."
        )

    with aba_futuro:
        col1, col2, col3 = st.columns(3)
        col1.metric("Projeção 12 meses à frente", f"{acumulado_projetado:.2f}%")
        for coluna, anual in zip((col2, col3), projecoes["anuais"][:2]):
            coluna.metric(f"IPCA projetado {anual['ano']}", f"{anual['mediana']:.2f}%")
        st.line_chart(quadro(combinada, "projetado", 18))
        st.caption(
            f"Mediana das expectativas de mercado · pesquisa Focus do Banco Central de "
            f"{projecoes['data_pesquisa']} · estimativa, não é índice oficial fechado."
        )


def chat(
    modelo_escolhido: str | None,
    serie: list[dict],
    projecoes: dict,
    combinada: list[dict],
) -> None:
    if modelo_escolhido is None:
        st.warning(
            "O chat precisa de um modelo local no Ollama. Rode `ollama pull llama3.2` "
            "(ou outro modelo) e recarregue a página. A calculadora e a busca nas fontes "
            "oficiais continuam funcionando normalmente."
        )

    if "mensagens" not in st.session_state:
        st.session_state.mensagens = []

    for mensagem in st.session_state.mensagens:
        with st.chat_message(mensagem["role"]):
            st.markdown(mensagem["content"])

    pergunta = st.chat_input("Ex.: de quanto reajusto um aluguel que vence este mês?")
    if not pergunta:
        return

    st.session_state.mensagens.append({"role": "user", "content": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)

    with st.chat_message("assistant"):
        with st.spinner("Buscando nas fontes oficiais..."):
            trechos = recuperar(pergunta)
            contexto = montar_contexto(trechos, serie, projecoes, combinada)

        if modelo_escolhido is None:
            resposta = (
                "Não há modelo local disponível para redigir a resposta, "
                "mas encontrei estes trechos oficiais:\n\n"
                + "\n\n".join(f"**{t['fonte']}**\n\n{t['texto']}" for t in trechos)
            )
        else:
            with st.spinner(f"Consultando o modelo local `{modelo_escolhido}`..."):
                try:
                    resposta = responder(modelo_escolhido, pergunta, contexto)
                except Exception as exc:
                    resposta = f"Falha ao consultar o modelo local: {exc}"

        st.markdown(resposta)
        with st.expander("Fontes consultadas"):
            for numero, trecho in enumerate(trechos, start=1):
                st.markdown(
                    f"**[{numero}] {trecho['fonte']}** · similaridade "
                    f"{1 - trecho['distancia']:.2f}  \n{trecho['url']}"
                )

    st.session_state.mensagens.append({"role": "assistant", "content": resposta})


def explicacao_rag() -> None:
    with st.expander("Como este RAG funciona"):
        st.markdown(
            """
**1. Retrieval.** As fontes oficiais (IBGE e FGV IBRE) foram coletadas por `ingest.py`,
quebradas em chunks de 1000 caracteres com 200 de sobreposição e convertidas em vetores
de 384 dimensões pelo modelo ONNX `all-MiniLM-L6-v2`, que roda na própria máquina.
A pergunta do usuário vira um vetor e o ChromaDB devolve os trechos mais próximos por
**similaridade de cosseno**.

**2. Augmentation.** Além dos trechos recuperados, o sistema injeta um *panorama atual*
montado direto da API do SIDRA. Isso é necessário porque a busca vetorial não separa bem
um mês do outro — os documentos mensais são quase idênticos — e garante que o número do
"hoje" nunca saia errado.

**3. Generation.** Um LLM local (Ollama) apenas redige a resposta a partir do contexto.
Nenhum dado sai da máquina e o modelo é proibido de inventar números.

**Cálculo do reajuste.** O acumulado é composto, não somado:

$$i_{acumulado} = \\left[ \\prod_{m=1}^{n} \\left(1 + \\frac{i_m}{100}\\right) - 1 \\right] \\times 100$$

Somar os percentuais mensais ignoraria o efeito composto e daria um reajuste menor que o devido.
A Lei 8.245/91 (Lei do Inquilinato) admite reajuste no mínimo anual, por isso a janela padrão
da calculadora é de 12 meses.
"""
        )
