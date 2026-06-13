"""Avaliação do agente: rode 'python eval.py' e veja a acurácia.

O gabarito (GOLD) foi calculado manualmente em SQL, nunca pelo próprio agente.
O comparador normaliza datas para ano antes de comparar, evitando falsos erros
de formato (ex: 2018-01-01 00:00:00 vs 2018).
"""
import pandas as pd
from agent import responder

GOLD = [
    {"q": "Quantos pedidos foram entregues?",             "esperado": 96478},
    {"q": "Qual estado tem mais clientes?",               "esperado": "SP"},
    {"q": "Qual o valor médio dos pagamentos?",           "esperado": 154.10, "tol": 1.0},
    {"q": "Quantos vendedores existem na base?",          "esperado": 3095},
    {"q": "Qual categoria de produto vendeu mais itens?", "esperado": "cama_mesa_banho"},
    {"q": "Quantos clientes únicos existem?",             "esperado": 96096},
    {"q": "Qual o maior valor de pagamento registrado?",  "esperado": 13664.08, "tol": 1.0},
    {"q": "Em que ano houve mais pedidos?",               "esperado": 2018},
]

def valor_principal(df):
    return df.iloc[0, 0] if not df.empty else None

def normalizar(v):
    if isinstance(v, pd.Timestamp):
        return v.year
    return v

def comparar(obtido, esperado, tol):
    obtido = normalizar(obtido)
    if isinstance(esperado, (int, float)):
        try:
            return abs(float(obtido) - float(esperado)) <= tol
        except (TypeError, ValueError):
            return False
    return str(obtido).strip().lower() == str(esperado).strip().lower()

def avaliar():
    acertos, falhas = 0, []
    for caso in GOLD:
        r = responder(caso["q"])
        if not r["ok"]:
            falhas.append((caso["q"], r["erro"]))
            print(f"💥 ERRO   | {caso['q']}")
            continue
        obtido = valor_principal(r["df"])
        certo = comparar(obtido, caso["esperado"], caso.get("tol", 0.01))
        acertos += certo
        if not certo:
            falhas.append((caso["q"], f"obtido={obtido}, esperado={caso['esperado']}"))
        print(f"{'✅' if certo else '❌'} {caso['q']} → obtido={obtido} | esperado={caso['esperado']}")
    print(f"\n🎯 Acurácia: {acertos}/{len(GOLD)} = {acertos/len(GOLD):.0%}")
    if falhas:
        print("\nCasos de falha:")
        for q, motivo in falhas:
            print(f"  • {q} → {motivo}")

if __name__ == "__main__":
    avaliar()