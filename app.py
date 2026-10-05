from __future__ import annotations

import streamlit as st

import interface
import ipca_fontes as fontes
from panorama import carregar_projecoes, carregar_serie

interface.configurar_pagina()

try:
    serie = carregar_serie()
    projecoes = carregar_projecoes()
except Exception as exc:
    st.error(f"Não foi possível consultar as fontes oficiais agora: {exc}")
    st.stop()

combinada = fontes.serie_combinada(serie, projecoes)

modelo_escolhido = interface.barra_lateral(serie)
interface.abas_indicadores(serie, projecoes, combinada)
interface.chat(modelo_escolhido, serie, projecoes, combinada)
interface.explicacao_rag()
