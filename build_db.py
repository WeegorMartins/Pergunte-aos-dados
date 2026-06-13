"""Baixa o dataset Olist do Kaggle e cria o banco data.duckdb."""
import kagglehub, glob, os, duckdb

caminho = kagglehub.dataset_download("olistbr/brazilian-ecommerce")
con = duckdb.connect("data.duckdb")

for csv in glob.glob(os.path.join(caminho, "*.csv")):
    tabela = (os.path.basename(csv).replace(".csv", "")
              .replace("olist_", "").replace("_dataset", ""))
    con.execute(f"CREATE OR REPLACE TABLE {tabela} AS SELECT * FROM read_csv_auto('{csv}')")
    print("Carregado:", tabela)

con.close()
print("Banco criado: data.duckdb")