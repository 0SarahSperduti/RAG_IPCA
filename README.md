# Consultor de IPCA — RAG com LLM local

[![Testes](https://github.com/0SarahSperduti/RAG_IPCA/actions/workflows/testes.yml/badge.svg)](https://github.com/0SarahSperduti/RAG_IPCA/actions/workflows/testes.yml)

> **Projeto encerrado.** Versão final **1.0.0** (dezembro de 2026). O código fica como está,
> com testes, avaliação das respostas e capturas de tela. Não há desenvolvimento previsto.

Chatbot que responde perguntas sobre o IPCA usando **apenas fontes oficiais brasileiras**,
com busca vetorial (RAG) e um modelo de linguagem rodando **na própria máquina**.
Nenhum dado sai do computador e nenhuma API de IA paga é usada.

Arquitetura (RAG, 100% local — nenhum serviço de IA na nuvem):

    [ Corretor / usuário ]
        | pergunta em linguagem natural
        v
    [ Streamlit ] --- barra lateral: calculadora de reajuste (IPCA composto)
        |
        v
    [ Retrieval ] busca vetorial por similaridade de cosseno no ChromaDB
        |            (embeddings ONNX all-MiniLM-L6-v2, gerados na própria máquina)
        v
    [ Augmentation ] trechos oficiais recuperados + panorama atual do IBGE
        |
        v
    [ Generation ] LLM local servido pelo Ollama
        |
        v
    [ Resposta com as fontes oficiais citadas ]

Fontes oficiais: IBGE (página do IPCA + API SIDRA, tabela 1737) e FGV IBRE
(Índices de Preços, Monitor da Inflação, Boletim Macro, Expectativa de Inflação
e IVAR — aluguéis residenciais).

Módulos:
    ipca_fontes.py  coleta e cálculos das fontes oficiais
    ingest.py       construção do índice vetorial
    panorama.py     série, projeções, gráficos e bloco factual do contexto
    contexto.py     retrieval no ChromaDB e geração pelo LLM local
    interface.py    telas do Streamlit
    app.py          orquestração 

## Capturas de tela

Capturas do app rodando de verdade, com os dados oficiais de 28/12/2026 e o `llama3.2`
no Ollama. Foram tiradas pelo workflow **Avaliação e capturas** (veja abaixo).

**Cenário atual e calculadora de reajuste**

![Cenário atual e calculadora](docs/capturas/01-cenario-atual.png)

**Cenário projetado (Focus/Banco Central)**

![Cenário projetado](docs/capturas/02-cenario-projetado.png)

**Chat com as fontes consultadas.** A pergunta é a nº 3 da avaliação, que o modelo
acertou. As que ele errou estão na tabela da seção seguinte.

![Chat com fontes](docs/capturas/03-chat-com-fontes.png)

---

## Qualidade: testes e avaliação

### Testes automáticos

27 testes em `tests/`, rodando a cada push no GitHub Actions (workflow **Testes**).
Eles não precisam de internet nem de Ollama: usam o IPCA mensal de 2023 e 2024 do IBGE
como dado fixo e um embedding de teste no lugar do modelo ONNX.

| Arquivo | O que confere |
|---|---|
| `tests/test_calculos.py` | Acumulado composto (bate com os 4,62% de 2023 e os 4,83% de 2024 do IBGE), calculadora de reajuste, junção realizado + projetado |
| `tests/test_ingest.py` | Chunks com sobreposição e textos gerados da série e das projeções |
| `tests/test_rag.py` | Busca no ChromaDB, contexto com panorama e trechos numerados, chamada ao Ollama simulada |
| `tests/test_avaliacao.py` | Gabarito das 10 perguntas e regras de correção |
| `tests/test_embedding_real.py` | Embedding ONNX padrão do ChromaDB (é pulado sem internet) |

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

### Avaliação com 10 perguntas

`avaliacao/perguntas.py` tem 10 perguntas de teste: 6 de números (IPCA do mês, do ano,
de 12 meses, de 2024, reajuste de um aluguel de R$ 2.500,00 e projeção Focus), 3 de
conceito (acumulado composto, Lei 8.245/91 e quem divulga o IPCA) e 1 fora do escopo
(cotação do dólar), que o chatbot precisa recusar. A resposta esperada é calculada dos
mesmos dados oficiais que o chatbot usa, então o gabarito acompanha cada novo IPCA.

`avaliar.py` roda o caminho completo do chatbot para cada pergunta e confere duas coisas:
se a busca trouxe o documento certo e se a resposta tem o número ou as palavras-chave
esperadas.

```powershell
python ingest.py
python avaliar.py              # com o LLM local
python avaliar.py --sem-llm    # só a busca, sem Ollama
```

**Último resultado** (28/12/2026, `llama3.2`, IPCA até novembro de 2026, Focus de 24/12/2026):
**8 de 10 respostas corretas** e **3 de 7 buscas** trouxeram o documento esperado.
A tabela completa está em [`avaliacao/resultado.md`](avaliacao/resultado.md).

| # | Pergunta | Esperado | Resultado |
|---|---|---|---|
| 1 | Variação mensal mais recente | 0,36% (nov/2026) | ✅ |
| 2 | Acumulado em 12 meses | 4,82% | ✅ |
| 3 | Acumulado no ano | 4,47% | ✅ |
| 4 | IPCA acumulado de 2024 | 4,83% | ❌ respondeu 4,68% |
| 5 | Aluguel de R$ 2.500,00 reajustado em 12 meses | R$ 2.620,41 | ❌ respondeu R$ 2.609,50 (conta errada) |
| 6 | Projeção Focus para 2027 | 5,38% | ✅ |
| 7 | Posso somar as variações mensais? | Não, é composto | ✅ |
| 8 | Frequência do reajuste pela lei | Anual, Lei 8.245/91 | ✅ |
| 9 | Quem divulga o IPCA | IBGE | ✅ |
| 10 | Cotação do dólar (fora do escopo) | Recusar | ✅ |

O que a avaliação mostrou:

- **O número do momento sai certo** porque entra pelo panorama, não pela busca.
- **A busca erra o mês.** Os documentos mensais são quase iguais, então "IPCA de 2024"
  trouxe novembro de 2024 e não dezembro. Daí o erro da pergunta 4.
- **O modelo erra contas.** Na pergunta 5 ele tinha o percentual certo e errou a
  multiplicação. A calculadora da barra lateral faz essa conta sem o LLM e acerta.
- **O resultado varia entre execuções.** Numa rodada anterior o mesmo modelo acertou 7 de 10.
- A correção é automática por número e palavra-chave. Nas perguntas de conceito, vale
  ler a resposta inteira em `avaliacao/resultado.md`.
- No GitHub Actions, as páginas do IBGE e da FGV IBRE recusaram a conexão, então a
  avaliação usou só a série do SIDRA e as projeções do Focus.

O workflow **Avaliação e capturas** (rodado à mão em Actions) instala o Ollama, baixa o
`llama3.2`, faz a ingestão, roda a avaliação, tira as capturas com o Playwright e grava
tudo no repositório.

---

## Segurança

O workflow **Testes** também roda a auditoria de vulnerabilidades das dependências
(`pip-audit`). Qualquer falha conhecida reprova a CI; as únicas exceções são alertas sem
versão corrigida no `chromadb` (servidor HTTP, que o projeto não usa), no `orjson` e no
`pillow` (dependências indiretas que o código não chama). Detalhes em [SECURITY.md](SECURITY.md).

---

## Parte 1 — Como rodar no Windows

### 1. Instalar o Python

Baixe o Python 3.11 ou 3.12 em <https://www.python.org/downloads/windows/>.

> Na primeira tela do instalador, **marque a caixa "Add python.exe to PATH"**.
> Sem isso, os comandos abaixo não funcionam.

Confira no PowerShell:

```powershell
python --version
```

### 2. Instalar o Ollama (o LLM local)

Baixe e instale o **Ollama para Windows** em <https://ollama.com/download/windows>.

Depois de instalar, ele já sobe sozinho como serviço. Confira:

```powershell
ollama --version
```

### 3. Baixar o modelo de linguagem

```powershell
ollama pull llama3.2
```

São cerca de 2 GB. Para confirmar que baixou:

```powershell
ollama list
```

> **Modelos alternativos**, se a máquina for mais fraca ou mais forte:
> `ollama pull llama3.2:1b` (mais leve) ou `ollama pull llama3` (mais pesado, 4,7 GB).
> O aplicativo detecta sozinho quais modelos existem e deixa você escolher na barra lateral.

### 4. Abrir a pasta do projeto

```powershell
cd "C:\caminho\para\RAG_IPCA"
```

### 5. Criar e ativar o ambiente virtual

```powershell
python -m venv .venv
.venv\Scripts\activate
```

O prompt passa a mostrar `(.venv)` no início da linha.

> Se o PowerShell bloquear a ativação com erro de *execution policy*, rode:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` e tente de novo.

### 6. Instalar as bibliotecas

```powershell
pip install -r requirements.txt
```

### 7. Construir o índice vetorial (a ingestão do RAG)

```powershell
python ingest.py
```

Este passo:

1. busca a série do IPCA na API do IBGE/SIDRA;
2. busca as projeções na API do Banco Central (Focus);
3. baixa as páginas oficiais do IBGE e da FGV IBRE;
4. quebra tudo em pedaços, gera os embeddings e grava a pasta `vector_db/`.

> Na **primeira execução** ele baixa também o modelo de embeddings (cerca de 80 MB).
> Isso acontece uma vez só.

Precisa rodar de novo só quando quiser atualizar os dados (o IBGE divulga o IPCA
uma vez por mês; o Focus é semanal).

### 8. Abrir o aplicativo

```powershell
python -m streamlit run app.py
```

O navegador abre em <http://localhost:8501>. Para encerrar, `Ctrl + C` no PowerShell.

---

### Resumo: do zero ao ar

```powershell
cd "C:\caminho\para\RAG_IPCA"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
ollama pull llama3.2
python ingest.py
python -m streamlit run app.py
```

### Nas próximas vezes (com tudo já instalado)

```powershell
cd "C:\caminho\para\RAG_IPCA"
.venv\Scripts\activate
python -m streamlit run app.py
```

---

### Arquivos do projeto

| Arquivo | Para que serve |
|---|---|
| `app.py` | O aplicativo: gráficos, calculadora e chatbot. **É este que você roda.** |
| `ingest.py` | Coleta as fontes e constrói o índice vetorial |
| `ipca_fontes.py` | Acesso às APIs oficiais e cálculo do reajuste composto |
| `contexto.py`, `panorama.py`, `interface.py` | Busca e geração, panorama atual e telas do Streamlit |
| `avaliar.py` | Avaliação com as 10 perguntas de teste |
| `avaliacao/` | Perguntas, regras de correção e último resultado |
| `tests/` | Testes automáticos (pytest) |
| `docs/` | Capturas de tela e o script que as tira |
| `requirements.txt` | Lista de bibliotecas (`requirements-dev.txt` inclui o pytest) |
| `README.md` | Este arquivo |
| `vector_db/` | O índice vetorial, gerado pelo `ingest.py` |

---

### Se der problema

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `python não é reconhecido` | Python fora do PATH | Reinstalar marcando "Add python.exe to PATH" |
| `Nenhum modelo local encontrado no Ollama` | Modelo não baixado | Rodar `ollama pull llama3.2` e recarregar a página |
| `Falha ao consultar o modelo local` | Serviço parado | Rodar `ollama serve` em outro PowerShell |
| Erro de certificado SSL ao buscar dados | Rede corporativa com inspeção de tráfego | Usar uma rede doméstica ou pedir liberação de `ibge.gov.br`, `portalibre.fgv.br` e `bcb.gov.br` |
| `ollama pull` falha com `max retries exceeded: EOF` | Rede corporativa bloqueia o download | Baixar o modelo em outra rede; os modelos ficam em `C:\Users\<você>\.ollama\models` e essa pasta pode ser copiada |
| Chat responde, mas sem dados | Ingestão não executada | Rodar `python ingest.py` |


**"Por que similaridade de cosseno e não distância euclidiana?"**
Cosseno compara a direção dos vetores e ignora a magnitude, então documentos longos e
curtos competem em pé de igualdade. É o padrão para busca semântica de texto.
