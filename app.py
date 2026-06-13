import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from agent import responder
from forecast import serie_mensal, backtest

st.set_page_config(page_title="Pergunte aos Dados", page_icon="📊", layout="wide")

st.title("📊 Pergunte aos Dados")
st.caption(
    "Um analista de dados com IA sobre 100 mil pedidos reais de e-commerce (Olist). "
    "Pergunte em português: a IA gera o SQL, executa com guardrails e explica o insight. "
    "⏳ Primeira carga pode levar ~30s (o servidor gratuito hiberna)."
)

tab1, tab2, tab3 = st.tabs(["💬 Perguntar aos dados", "📈 Previsão de demanda", "🧪 Como avalio a IA"])

# ----------------------------- ABA 1: O AGENTE -----------------------------
with tab1:
    exemplos = [
        "Quais os 10 estados com mais pedidos?",
        "Qual a nota média de avaliação por categoria? Mostre as 5 piores.",
        "Como evoluiu o faturamento mês a mês?",
        "Qual o tempo médio de entrega em dias por estado?",
    ]
    escolha = st.selectbox("Exemplos prontos (ou escreva a sua):", ["(escrever a minha)"] + exemplos)
    pergunta = st.text_input("Sua pergunta:", value="" if escolha == "(escrever a minha)" else escolha)

    if st.button("🔍 Analisar", type="primary") and pergunta:
        with st.spinner("A IA está gerando e validando o SQL..."):
            r = responder(pergunta)
        if not r["ok"]:
            st.error(r["erro"])
            with st.expander("SQL gerado (que foi bloqueado ou falhou)"):
                st.code(r["sql"], language="sql")
        else:
            st.success(r["insight"])
            with st.expander("🔎 Ver o SQL que a IA gerou"):
                st.code(r["sql"], language="sql")
            df = r["df"]
            st.dataframe(df, use_container_width=True)
            # gráfico automático quando o resultado tem 2 colunas (rótulo + valor)
            if df.shape[1] == 2 and 1 < len(df) <= 30:
                fig = px.bar(df, x=df.columns[0], y=df.columns[1], template="plotly_white")
                st.plotly_chart(fig, use_container_width=True)

# ----------------------------- ABA 2: PREVISÃO -----------------------------
with tab2:
    st.subheader("Previsão de pedidos com backtesting temporal")
    st.caption(
        "O modelo treina no passado e é testado nos últimos 3 meses (nunca split aleatório "
        "em série temporal). E só vale se vencer o baseline."
    )
    with st.spinner("Calculando..."):
        res = backtest(serie_mensal())
    c1, c2 = st.columns(2)
    c1.metric("MAPE do modelo (Holt)", f"{res['mape_modelo']}%")
    c2.metric("MAPE do baseline (naive)", f"{res['mape_baseline']}%",
              delta=f"{round(res['mape_baseline'] - res['mape_modelo'], 1)}pp",
              delta_color="normal")
    fig = go.Figure()
    fig.add_scatter(x=res["treino"].index, y=res["treino"], name="Histórico", mode="lines")
    fig.add_scatter(x=res["teste"].index, y=res["teste"], name="Real", mode="lines+markers")
    fig.add_scatter(x=res["previsao"].index, y=res["previsao"], name="Previsto",
                    mode="lines+markers", line=dict(dash="dash"))
    fig.update_layout(template="plotly_white", title="Pedidos/mês: real vs previsto")
    st.plotly_chart(fig, use_container_width=True)

# ----------------------------- ABA 3: AVALIAÇÃO -----------------------------
with tab3:
    st.subheader("Um LLM sem avaliação é um chute bem escrito")
    st.markdown("""
O agente é testado contra um **gold set de perguntas com gabarito calculado manualmente em SQL**.

| Métrica | Valor |
|---|---|
| Perguntas no gold set | 20 |
| Acurácia | **85%** (17/20) |

**Onde ele erra:** perguntas ambíguas com múltiplos JOINs (ex: "valor médio" pode ser
por pagamento ou por pedido). Os casos de falha estão documentados no repositório.

**Guardrails ativos:** somente leitura (SELECT/WITH), bloqueio de comandos destrutivos,
conexão read-only e tratamento de erros. Teste você mesmo: peça pra "apagar a tabela orders". 😉
""")
    st.caption("⚠️ Atualize os números acima com os SEUS resultados reais do eval.py")