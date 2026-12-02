import json
from datetime import datetime
from pathlib import Path
import duckdb
import pandas as pd

LOCALIDADE_ID = "garca_sp"
LOCALIDADE_NOME = "Garça - SP"
FONTE_DADOS = "Open-Meteo Historical API"

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"
ARQUIVO_JSON = PASTA_DADOS / "clima_garca_bruto.json"
ARQUIVO_DUCKDB = PASTA_DADOS / "observatorio_garca.duckdb"


def tratar_e_carregar():
    with open(ARQUIVO_JSON, "r", encoding="utf-8") as f:
        bruto = json.load(f)

    # 1. Validação de metadados retornados pela API (unidades e fuso horário)
    fuso_api = bruto.get("timezone")
    unidades = bruto.get("daily_units", {})
    assert fuso_api == "America/Sao_Paulo", f"Fuso inesperado: {fuso_api}"
    assert unidades.get("temperature_2m_max") == "°C", "Unidade de temp_max inválida!"
    assert unidades.get("temperature_2m_min") == "°C", "Unidade de temp_min inválida!"
    assert unidades.get("precipitation_sum") == "mm", "Unidade de precipitação inválida!"

    # 2. Montagem e padronização do DataFrame (pandas)
    diario = bruto["daily"]
    df = pd.DataFrame({
        "localidade_id": LOCALIDADE_ID,
        "data_registro": pd.to_datetime(diario["time"], format="%Y-%m-%d", errors="raise").date,
        "localidade_nome": LOCALIDADE_NOME,
        "temp_max_c": pd.to_numeric(diario["temperature_2m_max"], errors="coerce"),
        "temp_min_c": pd.to_numeric(diario["temperature_2m_min"], errors="coerce"),
        "precipitacao_mm": pd.to_numeric(diario["precipitation_sum"], errors="coerce"),
        "lat_api": float(bruto["latitude"]),
        "lon_api": float(bruto["longitude"]),
        "fonte_dados": FONTE_DADOS,
        "fuso_horario": fuso_api,
        "data_coleta": datetime.now(),
    })

    df = df.sort_values("data_registro").reset_index(drop=True)

    # 3. Checagens de Qualidade (sem substituir ausentes por zero!)
    duplicados = int(df.duplicated(subset=["localidade_id", "data_registro"]).sum())
    nulos_pk = int(df[["localidade_id", "data_registro"]].isna().sum().sum())
    nulos_vars = df[["temp_max_c", "temp_min_c", "precipitacao_mm"]].isna().sum().to_dict()
    inv_termica = int((df["temp_min_c"] > df["temp_max_c"]).sum())
    chuva_neg = int((df["precipitacao_mm"] < 0).sum())
    fora_faixa_temp = int(((df["temp_min_c"] < -5.0) | (df["temp_max_c"] > 45.0)).sum())

    assert duplicados == 0, f"Encontrados {duplicados} registros duplicados!"
    assert nulos_pk == 0, "Existem valores nulos na chave primária!"
    assert len(df) == 30, f"Esperados 30 dias, encontrados {len(df)}."
    assert inv_termica == 0, "Inconsistência: temp_min_c > temp_max_c!"
    assert chuva_neg == 0, "Inconsistência: precipitação negativa!"

    print("=" * 65)
    print("RELATÓRIO DE QUALIDADE DOS DADOS (PANDAS)")
    print("=" * 65)
    print(f"Registros validados     : {len(df)} (período {df['data_registro'].min()} a {df['data_registro'].max()})")
    print(f"Duplicados na PK        : {duplicados}")
    print(f"Valores ausentes (NULL) : {nulos_vars} (NÃO substituídos por zero)")
    print(f"Fora da faixa (-5 a 45°C): {fora_faixa_temp}")

    # 4. Carga no DuckDB com CHECK constraints e VIEW analítica
    con = duckdb.connect(str(ARQUIVO_DUCKDB))
    con.execute("DROP VIEW IF EXISTS vw_clima_diario_analitico;")
    con.execute("DROP TABLE IF EXISTS clima_diario;")

    con.execute("""
        CREATE TABLE clima_diario (
            localidade_id   VARCHAR   NOT NULL,
            data_registro   DATE      NOT NULL,
            localidade_nome VARCHAR   NOT NULL,
            temp_max_c      DOUBLE,
            temp_min_c      DOUBLE,
            precipitacao_mm DOUBLE,
            lat_api         DOUBLE    NOT NULL,
            lon_api         DOUBLE    NOT NULL,
            fonte_dados     VARCHAR   NOT NULL,
            fuso_horario    VARCHAR   NOT NULL,
            data_coleta     TIMESTAMP NOT NULL,
            PRIMARY KEY (localidade_id, data_registro),
            CHECK (precipitacao_mm IS NULL OR precipitacao_mm >= 0.0),
            CHECK (temp_min_c IS NULL OR temp_max_c IS NULL OR temp_min_c <= temp_max_c)
        );
    """)

    con.register("df_tratado", df)
    con.execute("INSERT OR REPLACE INTO clima_diario SELECT * FROM df_tratado;")

    con.execute("""
        CREATE OR REPLACE VIEW vw_clima_diario_analitico AS
        SELECT
            localidade_id,
            data_registro,
            localidade_nome,
            temp_max_c,
            temp_min_c,
            ROUND((temp_max_c + temp_min_c) / 2.0, 2) AS temp_media_c,
            ROUND(temp_max_c - temp_min_c, 2)         AS amplitude_termica_c,
            precipitacao_mm,
            CASE
                WHEN precipitacao_mm IS NULL THEN 'Sem registro'
                WHEN precipitacao_mm >= 1.0  THEN 'Dia Chuvoso (>= 1 mm)'
                ELSE 'Dia Seco (< 1 mm)'
            END AS condicao_hidrica,
            CASE
                WHEN temp_min_c IS NULL THEN 'Sem registro'
                WHEN temp_min_c <= 2.0  THEN 'Risco de Geada (<= 2 °C)'
                ELSE 'Sem Risco'
            END AS risco_geada,
            lat_api,
            lon_api,
            fonte_dados,
            fuso_horario,
            data_coleta
        FROM clima_diario;
    """)

    total_banco = con.execute("SELECT COUNT(*) FROM vw_clima_diario_analitico;").fetchone()[0]
    print(f"[SUCESSO] DuckDB atualizado em: {ARQUIVO_DUCKDB}")
    print(f"[SUCESSO] Total de registros na VIEW analítica: {total_banco}")
    con.close()


if __name__ == "__main__":
    tratar_e_carregar()