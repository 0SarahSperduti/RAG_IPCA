# Segurança

## Auditoria das dependências

A cada push e pull request, o workflow **Testes** roda, depois do pytest, o
[`pip-audit`](https://pypi.org/project/pip-audit/) sobre `requirements-dev.txt` (o mesmo
arquivo que a CI instala, que inclui `requirements.txt`). O relatório em JSON é avaliado por
`scripts/auditoria_dependencias.py`:

- qualquer vulnerabilidade conhecida reprova a CI;
- a única saída é uma exceção em `seguranca/excecoes-auditoria.toml`, permitida só quando
  **não existe versão corrigida** e depois de conferir no código que o uso afetado não acontece;
- quando a correção for publicada, a CI volta a reprovar até a dependência ser atualizada;
- exceção que deixa de aparecer na auditoria também reprova, para a lista não ficar velha.

Para rodar na sua máquina:

```bash
pip install pip-audit==2.10.1
pip-audit -r requirements-dev.txt -f json -o auditoria.json
python scripts/auditoria_dependencias.py auditoria.json
```

## Exceções em vigor (conferidas em 28/12/2026)

| Pacote | IDs | Falha | Por que não afeta este projeto |
|---|---|---|---|
| `chromadb` 1.5.9 | PYSEC-2026-311, PYSEC-2026-3813, PYSEC-2026-3814, PYSEC-2026-3815 | Execução de código e falta de autorização entre tenants no **servidor HTTP** do Chroma (endpoints `/api/v2` com `trust_remote_code`, RBAC) | O projeto usa o Chroma **embutido** (`PersistentClient` em `ingest.py` e `contexto.py`, `EphemeralClient` nos testes). Não sobe servidor Chroma, não usa `HttpClient`, não configura autenticação nem passa `trust_remote_code`. |
| `orjson` 3.13.0 | PYSEC-2026-4403, PYSEC-2026-4404, PYSEC-2026-4405, PYSEC-2026-4406 | Erros de memória e colisão de chaves em `orjson.loads`/`orjson.dumps` | O projeto não importa `orjson`. Ele vem com o `chromadb`, que só o chama no cliente e no servidor HTTP. Um rastreamento do fluxo embutido (criar coleção, inserir, buscar, reabrir o banco) não registrou nenhuma chamada ao `orjson`. |
| `pillow` 13.0.0 | CVE-2026-137940 | Divisão/resto de `INT32_MIN` por `-1` no `ImageMath` derruba o processo | O projeto não importa `PIL` nem usa `ImageMath` e não recebe imagens do usuário. O Pillow vem com o Streamlit, que também não usa `ImageMath`. |

Nenhuma dessas falhas tem versão corrigida publicada. Os detalhes de cada uma (motivo,
por que não afeta e como resolver) estão em `seguranca/excecoes-auditoria.toml`.

## Outras práticas

- Nenhuma chave, senha ou token fica no código: o app usa só fontes públicas (IBGE, FGV IBRE,
  Banco Central) e o Ollama local, sem API paga.
- O banco vetorial (`vector_db/`) é gerado localmente pelo `ingest.py` e não vai para o
  repositório.
