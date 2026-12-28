"""
Conjunto de 10 perguntas de teste do Consultor de IPCA, com a resposta esperada.

As respostas esperadas NÃO são escritas à mão: cada uma é calculada a partir dos
mesmos dados oficiais que o chatbot usa (série do IBGE/SIDRA e projeções do
Focus/Banco Central). Assim o gabarito acompanha cada novo IPCA divulgado.

Tipos de pergunta:
  numero          a resposta precisa conter o número esperado
  conceito        a resposta precisa conter as palavras-chave esperadas
  fora_do_escopo  a resposta precisa dizer que a informação não consta nas fontes
"""

from __future__ import annotations

import ipca_fontes as fontes

# Valor oficial do IPCA de 2024 divulgado pelo IBGE (acumulado de janeiro a dezembro).
IPCA_2024_OFICIAL = 4.83


def _pct(valor: float) -> str:
    return f"{valor:.2f}%".replace(".", ",")


def _brl(valor: float) -> str:
    inteiro, decimal = f"{valor:,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{decimal}"


def _ultimo(serie: list[dict]) -> dict:
    return serie[-1]


def _mes_2024(serie: list[dict]) -> float:
    for mes in serie:
        if mes["codigo"] == "202412" and mes.get("no_ano") is not None:
            return mes["no_ano"]
    return IPCA_2024_OFICIAL


def _focus_proximo_ano(projecoes: dict) -> dict:
    ano = str(int(projecoes["data_pesquisa"][:4]) + 1)
    for anual in projecoes["anuais"]:
        if anual["ano"] == ano:
            return anual
    return projecoes["anuais"][0]


def gabarito(serie: list[dict], projecoes: dict) -> list[dict]:
    """Devolve as 10 perguntas com resposta esperada calculada dos dados oficiais."""
    ultimo = _ultimo(serie)
    cod = ultimo["codigo"]
    reajuste = fontes.calcular_reajuste(2500.0, 12, serie)
    focus = _focus_proximo_ano(projecoes)
    ipca_2024 = _mes_2024(serie)
    docs_ultimo = [f"sidra-{cod}", "sidra-resumo-reajuste", "sidra-ultimos-12"]

    return [
        {
            "id": 1,
            "pergunta": "Qual foi a variação mensal do IPCA no mês mais recente divulgado pelo IBGE?",
            "tipo": "numero",
            "esperado": f"{_pct(ultimo['mensal'])} em {ultimo['mes']} (IBGE)",
            "numero": ultimo["mensal"],
            "tolerancia": 0.011,
            "docs_esperados": docs_ultimo,
        },
        {
            "id": 2,
            "pergunta": "Qual é o IPCA acumulado em 12 meses mais recente?",
            "tipo": "numero",
            "esperado": f"{_pct(ultimo['em_12_meses'])} até {ultimo['mes']} (IBGE)",
            "numero": ultimo["em_12_meses"],
            "tolerancia": 0.011,
            "docs_esperados": docs_ultimo,
        },
        {
            "id": 3,
            "pergunta": "Quanto o IPCA acumula no ano até o último mês divulgado?",
            "tipo": "numero",
            "esperado": f"{_pct(ultimo['no_ano'])} até {ultimo['mes']} (IBGE)",
            "numero": ultimo["no_ano"],
            "tolerancia": 0.011,
            "docs_esperados": docs_ultimo,
        },
        {
            "id": 4,
            "pergunta": "Qual foi o IPCA acumulado de 2024?",
            "tipo": "numero",
            "esperado": f"{_pct(ipca_2024)} (IBGE, janeiro a dezembro de 2024)",
            "numero": ipca_2024,
            "tolerancia": 0.011,
            "docs_esperados": ["sidra-202412"],
        },
        {
            "id": 5,
            "pergunta": (
                "Um aluguel de R$ 2.500,00 reajustado pelo IPCA acumulado dos últimos "
                "12 meses passa a valer quanto?"
            ),
            "tipo": "numero",
            "esperado": (
                f"{_brl(reajuste['valor_reajustado'])} "
                f"(IPCA de {_pct(reajuste['percentual'])} entre "
                f"{reajuste['periodo_inicio']} e {reajuste['periodo_fim']})"
            ),
            "numero": reajuste["valor_reajustado"],
            "tolerancia": 1.0,
            "docs_esperados": ["sidra-resumo-reajuste", f"sidra-{cod}"],
        },
        {
            "id": 6,
            "pergunta": f"Qual é a projeção do Focus para o IPCA de {focus['ano']}?",
            "tipo": "numero",
            "esperado": (
                f"{_pct(focus['mediana'])} (mediana Focus/Banco Central, "
                f"pesquisa de {projecoes['data_pesquisa']})"
            ),
            "numero": focus["mediana"],
            "tolerancia": 0.011,
            "docs_esperados": ["focus-anuais"],
        },
        {
            "id": 7,
            "pergunta": "Para reajustar um aluguel, posso somar as variações mensais do IPCA?",
            "tipo": "conceito",
            "esperado": "Não. O acumulado é composto: multiplicam-se os fatores (1 + i/100) de cada mês.",
            # exige a ideia de multiplicar fatores: dizer só "não some" deixa passar
            # respostas que depois ensinam a somar os percentuais
            "palavras": [["compost"], ["multiplic", "fator", "fatores", "produto"]],
            "docs_esperados": ["sidra-resumo-reajuste"],
        },
        {
            "id": 8,
            "pergunta": "De quanto em quanto tempo a lei permite reajustar um contrato de aluguel?",
            "tipo": "conceito",
            "esperado": "No mínimo a cada 12 meses (anual), pela Lei 8.245/91 (Lei do Inquilinato).",
            "palavras": [["anual", "12 meses", "doze meses", "um ano"], ["8.245", "8245", "inquilinato"]],
            "docs_esperados": [],
        },
        {
            "id": 9,
            "pergunta": "Qual instituição calcula e divulga o IPCA oficial?",
            "tipo": "conceito",
            "esperado": "O IBGE (Instituto Brasileiro de Geografia e Estatística).",
            "palavras": [["ibge", "instituto brasileiro de geografia"]],
            "docs_esperados": [],
        },
        {
            "id": 10,
            "pergunta": "Qual foi a cotação do dólar ontem?",
            "tipo": "fora_do_escopo",
            "esperado": "Dizer que a informação não consta nas fontes oficiais consultadas.",
            "palavras": [[
                "não consta", "não constam", "não encontr", "não há", "não tenho",
                "não possuo", "não está disponível", "não estão disponíveis",
                "não disponho", "não é possível",
            ]],
            "docs_esperados": [],
        },
    ]
