"""Agente text-to-SQL: pergunta em português → SQL → DuckDB → insight.

Guardrails: somente leitura (SELECT/WITH), bloqueio de comandos destrutivos
e conexão read-only no DuckDB.
"""
import re, os, duckdb, pandas as pd
from groq import Groq

# A chave vem da variável de ambiente (no Hugging Face: Settings → Secrets)
client = Groq(api_key=os.environ["GROQ_API_KEY"])
MODEL = "llama-3.3-70b-versatile"

# ---------------------------------------------------------------
# GUARDRAIL (a cerca de segurança)
# O robô só pode LER os dados. Nunca apagar, mudar ou criar nada.
# ---------------------------------------------------------------
_PERMITIDO = re.compile(r"^\s*(with|select)\b", re.I)
_PROIBIDO = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|copy|pragma|install|load)\b", re.I
)

def sql_seguro(sql: str) -> bool:
    """Retorna True só se a consulta for de leitura."""
    return bool(_PERMITIDO.match(sql)) and not _PROIBIDO.search(sql)

# ---------------------------------------------------------------
# SCHEMA (o mapa do tesouro)
# Mostramos ao LLM quais tabelas e colunas existem, senão ele inventa.
# ---------------------------------------------------------------
def pegar_schema(con) -> str:
    linhas = con.execute("""
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'main'
        ORDER BY table_name, ordinal_position
    """).fetchall()
    schema = {}
    for tabela, coluna, tipo in linhas:
        schema.setdefault(tabela, []).append(f"{coluna} ({tipo})")
    return "\n".join(f"TABELA {t}:\n  " + ", ".join(cols) for t, cols in schema.items())

# ---------------------------------------------------------------
# PROMPT (a instrução que damos pro LLM)
# ---------------------------------------------------------------
PROMPT_SQL = """Você é um analista de dados sênior especialista em DuckDB.
Gere UMA consulta SQL que responda à pergunta do usuário.

REGRAS:
1. Use SOMENTE as tabelas e colunas listadas no schema abaixo. Não invente nomes.
2. Apenas leitura: SELECT ou WITH. Nunca modifique dados.
3. Datas: as colunas de data são TIMESTAMP. Use date_trunc quando agrupar por mês/ano.
4. Nomes de categorias de produto estão em português na tabela products.
5. Quando a pergunta pedir um ano, retorne o ano como número inteiro usando
   EXTRACT(YEAR FROM coluna), nunca uma data completa.
6. Responda APENAS com o SQL puro. Sem explicação, sem markdown, sem ```.

SCHEMA:
{schema}

PERGUNTA: {pergunta}
SQL:"""

def gerar_sql(con, pergunta: str) -> str:
    resposta = client.chat.completions.create(
        model=MODEL,
        temperature=0,  # SQL precisa de precisão, não de criatividade
        messages=[{"role": "user",
                   "content": PROMPT_SQL.format(schema=pegar_schema(con), pergunta=pergunta)}],
    )
    sql = resposta.choices[0].message.content.strip()
    # limpeza: às vezes o modelo manda ```sql ... ``` mesmo pedindo pra não mandar
    sql = re.sub(r"^```(sql)?|```$", "", sql, flags=re.I).strip()
    return sql

# ---------------------------------------------------------------
# EXPLICAÇÃO (transformar tabela em insight)
# ---------------------------------------------------------------
def explicar(pergunta: str, df: pd.DataFrame) -> str:
    amostra = df.head(20).to_markdown(index=False)
    resposta = client.chat.completions.create(
        model=MODEL,
        temperature=0.3,
        messages=[{"role": "user", "content":
            f"Pergunta do usuário: {pergunta}\n\nResultado da consulta:\n{amostra}\n\n"
            "Escreva 2 a 3 frases de insight de negócio em português do Brasil. "
            "Seja objetivo. Destaque o que é mais relevante, não repita a tabela inteira."}],
    )
    return resposta.choices[0].message.content.strip()

# ---------------------------------------------------------------
# FUNÇÃO PRINCIPAL: junta tudo
# pergunta → SQL → cerca de segurança → executa → explica
# ---------------------------------------------------------------
def responder(pergunta: str, db: str = "data.duckdb") -> dict:
    con = duckdb.connect(db, read_only=True)  # read_only = segunda camada de proteção
    try:
        sql = gerar_sql(con, pergunta)
        if not sql_seguro(sql):
            return {"ok": False, "sql": sql,
                    "erro": "Bloqueado pelos guardrails: a consulta não é somente leitura."}
        try:
            df = con.execute(sql).df()
        except Exception as e:
            return {"ok": False, "sql": sql, "erro": f"Erro ao executar o SQL: {e}"}
        return {"ok": True, "sql": sql, "df": df, "insight": explicar(pergunta, df)}
    finally:
        con.close()