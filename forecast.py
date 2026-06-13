import duckdb, pandas as pd, numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing

def serie_mensal(db: str = "data.duckdb") -> pd.Series:
    """Pedidos por mês, removendo o primeiro e o último mês (incompletos)."""
    con = duckdb.connect(db, read_only=True)
    df = con.execute("""
        SELECT date_trunc('month', order_purchase_timestamp) AS mes, COUNT(*) AS pedidos
        FROM orders
        WHERE order_purchase_timestamp IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """).df()
    con.close()
    s = df.set_index("mes")["pedidos"].iloc[1:-1]
    s.index = pd.to_datetime(s.index)
    return s.asfreq("MS")

def backtest(serie: pd.Series, h: int = 3) -> dict:
    """Treina no passado, testa no futuro. Compara modelo contra baseline."""
    treino, teste = serie[:-h], serie[-h:]
    baseline = pd.Series([treino.iloc[-1]] * h, index=teste.index)
    modelo = ExponentialSmoothing(treino, trend="add").fit()
    previsao = modelo.forecast(h)
    mape = lambda real, prev: float(np.mean(np.abs((real - prev) / real)) * 100)
    return {
        "treino": treino, "teste": teste,
        "baseline": baseline, "previsao": previsao,
        "mape_baseline": round(mape(teste, baseline), 1),
        "mape_modelo": round(mape(teste, previsao), 1),
    }