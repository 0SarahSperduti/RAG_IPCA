"""Auditoria de vulnerabilidades das dependências, com exceções que expiram sozinhas.

Uso (na CI):
    pip-audit -r requirements.txt -f json -o auditoria.json || true
    python scripts/auditoria_dependencias.py auditoria.json

Regras:
- Qualquer vulnerabilidade conhecida reprova a CI.
- A única saída é uma exceção listada em `seguranca/excecoes-auditoria.toml`, com o motivo
  documentado. A exceção só vale enquanto NÃO existir versão corrigida: no dia em que a
  correção for publicada, a CI volta a reprovar até a dependência ser atualizada.
- Exceção que não aparece mais na auditoria também reprova, para a lista não ficar velha.
"""

from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

ARQUIVO_EXCECOES = Path(__file__).resolve().parent.parent / "seguranca" / "excecoes-auditoria.toml"


def carregar_excecoes(caminho: Path = ARQUIVO_EXCECOES) -> dict[tuple[str, str], dict]:
    if not caminho.exists():
        return {}
    dados = tomllib.loads(caminho.read_text(encoding="utf-8"))
    excecoes = {}
    for item in dados.get("excecao", []):
        for campo in ("id", "pacote", "motivo", "por_que_nao_afeta", "como_resolver"):
            if not str(item.get(campo, "")).strip():
                raise SystemExit(f"Exceção sem o campo obrigatório '{campo}': {item}")
        excecoes[(item["pacote"].lower(), item["id"])] = item
    return excecoes


def avaliar(relatorio: dict, excecoes: dict[tuple[str, str], dict]) -> list[str]:
    problemas: list[str] = []
    usadas: set[tuple[str, str]] = set()
    for dep in relatorio.get("dependencies", []):
        nome = dep.get("name", "").lower()
        for vuln in dep.get("vulns", []):
            ids = [vuln["id"], *vuln.get("aliases", [])]
            chave = next(((nome, i) for i in ids if (nome, i) in excecoes), None)
            correcoes = vuln.get("fix_versions") or []
            if chave is None:
                problemas.append(
                    f"{nome} {dep.get('version')}: {vuln['id']} sem exceção"
                    + (f" (corrigido em {', '.join(correcoes)})" if correcoes else "")
                )
            elif correcoes:
                problemas.append(
                    f"{nome} {dep.get('version')}: {vuln['id']} já tem correção em "
                    f"{', '.join(correcoes)}; atualize e remova a exceção"
                )
            else:
                usadas.add(chave)
    for chave in excecoes:
        if chave not in usadas:
            problemas.append(f"Exceção {chave[1]} ({chave[0]}) não aparece mais na auditoria; remova-a")
    return problemas


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    texto = Path(argv[1]).read_text(encoding="utf-8")
    if not texto.strip():
        print("Relatório do pip-audit vazio: a auditoria não rodou.")
        return 1
    relatorio = json.loads(texto)
    excecoes = carregar_excecoes()
    problemas = avaliar(relatorio, excecoes)
    if problemas:
        print("Auditoria reprovada:")
        for p in problemas:
            print(f"  - {p}")
        return 1
    total = sum(len(d.get("vulns", [])) for d in relatorio.get("dependencies", []))
    print(f"Auditoria aprovada. {total} alerta(s) sem correção publicada, todos com exceção documentada.")
    for (pacote, vid), item in excecoes.items():
        print(f"  - {pacote} {vid}: {item['motivo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
