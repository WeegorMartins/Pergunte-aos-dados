# 📊 Pergunte aos Dados — Analista de Dados com IA

> Pergunte em português. A IA gera o SQL, executa com guardrails sobre 100 mil
> pedidos reais de e-commerce e explica o insight.

**🔗 [Teste ao vivo aqui](COLE_O_LINK_DO_SEU_SPACE)**

![demo](demo.gif)

## Por que este projeto é diferente
A maioria dos projetos "LLM + dados" para na demo. Este vai além em 3 pontos:

1. **Avaliação (eval harness):** gold set de 20 perguntas com gabarito calculado
   manualmente em SQL. Acurácia atual: **85%**. Casos de falha documentados abaixo.
2. **Guardrails de produção:** somente leitura, bloqueio de DDL/DML por regex,
   conexão read-only no DuckDB, tratamento de erros.
3. **DS clássico com rigor:** previsão de demanda com backtesting temporal
   (sem split aleatório) e comparação contra baseline naive.

## Arquitetura
Pergunta (PT) → Llama 3.3 70B (Groq) gera SQL → validação de segurança →
DuckDB executa → gráfico Plotly + insight em linguagem natural

## Stack (100% gratuita)
DuckDB · Groq (Llama 3.3 70B) · Streamlit · Plotly · statsmodels · Hugging Face Spaces

## Resultados da avaliação
| | |
|---|---|
| Acurácia no gold set | 17/20 (85%) |
| Principais falhas | perguntas ambíguas com múltiplos JOINs |

### Casos de falha conhecidos
- "Qual o valor médio?" → ambíguo entre payment_value e price (documentado)
- (liste os seus)

## Limitações
- Servidor gratuito hiberna após inatividade (primeira carga ~30s)
- Free tier da Groq: 30 req/min (suficiente para demo, não para produção)
- Base Olist cobre 2016-2018 (dados históricos públicos)

## Rodando localmente
```bash
pip install -r requirements.txt
python build_db.py        # baixa Olist e cria data.duckdb
export GROQ_API_KEY=...   # chave grátis em console.groq.com
streamlit run app.py
python eval.py            # roda a avaliação
```