"""
Avaliação do Consultor de IPCA com as 10 perguntas de teste.

Roda o mesmo caminho do chatbot (busca no ChromaDB + panorama + LLM local) e
confere cada resposta contra o gabarito calculado dos dados oficiais.

Antes, rode `python ingest.py`. Depois:

    python avaliar.py                    # usa o primeiro modelo do Ollama
    python avaliar.py --modelo llama3.2  # escolhe o modelo
    python avaliar.py --sem-llm          # avalia só a recuperação (sem Ollama)

O resultado vai para avaliacao/resultado.md e avaliacao/resultado.json.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import date
from pathlib import Path

import ipca_fontes as fontes
from avaliacao.conferir import recuperacao_correta, resposta_correta
from avaliacao.perguntas import gabarito
from contexto import (
    TRECHOS_RECUPERADOS,
    carregar_colecao,
    modelos_disponiveis,
    montar_contexto,
    responder,
)

SAIDA = Path(__file__).parent / "avaliacao"


def recuperar_com_ids(pergunta: str) -> list[dict]:
    """Mesma busca de contexto.recuperar, guardando também o id de cada trecho."""
    resultado = carregar_colecao().query(query_texts=[pergunta], n_results=TRECHOS_RECUPERADOS)
    return [
        {"id": doc_id, "texto": texto, "fonte": meta["fonte"], "url": meta["url"], "distancia": dist}
        for doc_id, texto, meta, dist in zip(
            resultado["ids"][0],
            resultado["documents"][0],
            resultado["metadatas"][0],
            resultado["distances"][0],
        )
    ]


def _marca(valor: bool | None) -> str:
    return "—" if valor is None else ("✅" if valor else "❌")


def _resumo(texto: str, limite: int = 220) -> str:
    texto = " ".join(texto.split()).replace("|", "/")
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def escrever_relatorio(linhas: list[dict], meta: dict) -> None:
    SAIDA.mkdir(exist_ok=True)
    (SAIDA / "resultado.json").write_text(
        json.dumps({"meta": meta, "perguntas": linhas}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    md = [
        "# Resultado da avaliação",
        "",
        f"- Data: {meta['data']}",
        f"- Modelo: {meta['modelo'] or 'nenhum (só recuperação)'}",
        f"- Último IPCA na base: {meta['ultimo_mes']} · pesquisa Focus de {meta['data_pesquisa']}",
        f"- Respostas corretas: **{meta['respostas_ok']}/{meta['respostas_total']}**"
        if meta["modelo"]
        else "- Respostas: não avaliadas (rodado com --sem-llm)",
        f"- Recuperação correta: **{meta['recuperacao_ok']}/{meta['recuperacao_total']}** "
        "(perguntas que dependem de um documento específico)",
        "",
        "| # | Pergunta | Resposta esperada | Recuperação | Resposta | Resposta do modelo |",
        "|---|---|---|---|---|---|",
    ]
    for linha in linhas:
        md.append(
            f"| {linha['id']} | {linha['pergunta']} | {linha['esperado']} | "
            f"{_marca(linha['recuperacao_ok'])} | {_marca(linha['resposta_ok'])} | "
            f"{_resumo(linha['resposta']) if linha['resposta'] else '—'} |"
        )
    (SAIDA / "resultado.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--modelo", help="modelo do Ollama (padrão: o primeiro instalado)")
    parser.add_argument("--sem-llm", action="store_true", help="avalia só a recuperação")
    args = parser.parse_args()

    modelo = None
    if not args.sem_llm:
        modelo = args.modelo or next(iter(modelos_disponiveis()), None)
        if modelo is None:
            raise SystemExit("Nenhum modelo no Ollama. Rode `ollama pull llama3.2` ou use --sem-llm.")

    print("Coletando os dados oficiais (IBGE/SIDRA e Focus/BCB)...")
    serie = fontes.coletar_serie_ipca()
    projecoes = fontes.coletar_projecoes_focus()
    combinada = fontes.serie_combinada(serie, projecoes)

    linhas = []
    for item in gabarito(serie, projecoes):
        inicio = time.time()
        trechos = recuperar_com_ids(item["pergunta"])
        ids = [t["id"] for t in trechos]
        resposta = ""
        if modelo:
            contexto = montar_contexto(trechos, serie, projecoes, combinada)
            resposta = responder(modelo, item["pergunta"], contexto)

        linha = {
            "id": item["id"],
            "pergunta": item["pergunta"],
            "tipo": item["tipo"],
            "esperado": item["esperado"],
            "regra": {k: item[k] for k in ("numero", "tolerancia", "palavras") if k in item},
            "ids_recuperados": ids,
            "recuperacao_ok": recuperacao_correta(item, ids),
            "resposta": resposta,
            "resposta_ok": resposta_correta(item, resposta) if modelo else None,
            "segundos": round(time.time() - inicio, 1),
        }
        linhas.append(linha)
        print(
            f"[{item['id']:>2}] recuperação {_marca(linha['recuperacao_ok'])} · "
            f"resposta {_marca(linha['resposta_ok'])} · {item['pergunta']}"
        )

    com_doc = [l for l in linhas if l["recuperacao_ok"] is not None]
    meta = {
        "data": date.today().isoformat(),
        "modelo": modelo,
        "ultimo_mes": serie[-1]["mes"],
        "data_pesquisa": projecoes["data_pesquisa"],
        "respostas_ok": sum(1 for l in linhas if l["resposta_ok"]),
        "respostas_total": len(linhas),
        "recuperacao_ok": sum(1 for l in com_doc if l["recuperacao_ok"]),
        "recuperacao_total": len(com_doc),
    }
    escrever_relatorio(linhas, meta)
    print(
        f"\nRespostas corretas: {meta['respostas_ok']}/{meta['respostas_total']} · "
        f"recuperação: {meta['recuperacao_ok']}/{meta['recuperacao_total']}"
    )
    print(f"Relatório em {SAIDA / 'resultado.md'}")


if __name__ == "__main__":
    main()
