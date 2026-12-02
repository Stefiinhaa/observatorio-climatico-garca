from pathlib import Path
import altair as alt
import duckdb
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Observatório Climático Local — Garça/SP",
    page_icon="🌦️",
    layout="wide",
)

ARQUIVO_DUCKDB = Path(__file__).resolve().parent.parent / "dados" / "observatorio_garca.duckdb"


@st.cache_data
def carregar_dados() -> pd.DataFrame:
    con = duckdb.connect(str(ARQUIVO_DUCKDB), read_only=True)
    df = con.execute("SELECT * FROM vw_clima_diario_analitico ORDER BY data_registro;").df()
    con.close()
    df["data_registro"] = pd.to_datetime(df["data_registro"]).dt.date
    return df


df = carregar_dados()

# =====================================================================
# BARRA LATERAL (FILTROS E CONFIGURAÇÕES)
# =====================================================================
st.sidebar.title("🌦️ Observatório Climático")
st.sidebar.markdown("**Município:** Garça — SP")
st.sidebar.caption(
    f"Grade API: Lat {df['lat_api'].iloc[0]:.4f} | Lon {df['lon_api'].iloc[0]:.4f}\n"
    f"Fuso: {df['fuso_horario'].iloc[0]}"
)

data_min = df["data_registro"].min()
data_max = df["data_registro"].max()

intervalo = st.sidebar.date_input(
    "Período de análise:",
    value=(data_min, data_max),
    min_value=data_min,
    max_value=data_max,
)

filtro_chuva = st.sidebar.selectbox(
    "Filtrar por condição hídrica:",
    options=["Todos os dias", "Dia Chuvoso (>= 1 mm)", "Dia Seco (< 1 mm)"],
)

st.sidebar.divider()
st.sidebar.info(
    "**Apoio à Agricultura de Garça/SP**\n\n"
    "Voltado a cafeicultores familiares (fase de granação em março), "
    "fruticultores, horticultores de feira e técnicos da Casa da Agricultura/CATI."
)

# Aplicação dos filtros
if isinstance(intervalo, tuple) and len(intervalo) == 2:
    df_filtrado = df[(df["data_registro"] >= intervalo[0]) & (df["data_registro"] <= intervalo[1])].copy()
else:
    df_filtrado = df.copy()

if filtro_chuva != "Todos os dias":
    df_filtrado = df_filtrado[df_filtrado["condicao_hidrica"] == filtro_chuva].copy()

# =====================================================================
# CABEÇALHO PRINCIPAL
# =====================================================================
st.title("🌦️ Observatório Climático Local — Garça / SP")
st.markdown(
    f"Análise histórica de **{len(df_filtrado)} dias** "
    f"({df_filtrado['data_registro'].min().strftime('%d/%m/%Y')} a "
    f"{df_filtrado['data_registro'].max().strftime('%d/%m/%Y')}) para apoio ao manejo agrícola."
)

# =====================================================================
# BLOCO 1 — CARTÕES DE KPIs (COERENTES COM OS DADOS FILTRADOS)
# =====================================================================
temp_media = df_filtrado["temp_media_c"].mean()
amp_media = df_filtrado["amplitude_termica_c"].mean()
chuva_total = df_filtrado["precipitacao_mm"].sum()
maior_chuva = df_filtrado["precipitacao_mm"].max()
dias_secos = int((df_filtrado["condicao_hidrica"] == "Dia Seco (< 1 mm)").sum())
dias_chuvosos = int((df_filtrado["condicao_hidrica"] == "Dia Chuvoso (>= 1 mm)").sum())
dias_sem_reg = int((df_filtrado["condicao_hidrica"] == "Sem registro").sum())
dias_geada = int((df_filtrado["risco_geada"] == "Risco de Geada (<= 2 °C)").sum())

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "KPI 1: Temperatura Média",
    f"{temp_media:.2f} °C",
    f"Amplitude média: {amp_media:.2f} °C",
)
c2.metric(
    "KPI 2: Precipitação Acumulada",
    f"{chuva_total:.1f} mm",
    f"Maior chuva em 24h: {maior_chuva:.1f} mm",
)
c3.metric(
    "KPI 3: Dias Secos vs. Chuvosos",
    f"{dias_secos} Secos / {dias_chuvosos} Chuvosos",
    f"Sem registro: {dias_sem_reg} dias",
)
c4.metric(
    "KPI 4: Risco de Geada (≤ 2 °C)",
    f"{dias_geada} dias",
    f"Mín. do recorte: {df_filtrado['temp_min_c'].min():.1f} °C",
)

# =====================================================================
# BLOCO 2 — GRÁFICOS INTERATIVOS REAIS
# =====================================================================
col_g1, col_g2 = st.columns(2)

with col_g1:
    st.subheader("📈 Evolução Diária das Temperaturas (°C)")
    df_temp = df_filtrado[["data_registro", "temp_max_c", "temp_media_c", "temp_min_c"]].rename(
        columns={
            "temp_max_c": "Temp. máxima (°C)",
            "temp_media_c": "Temp. média (°C)",
            "temp_min_c": "Temp. mínima (°C)",
        }
    ).melt(id_vars="data_registro", var_name="Série", value_name="Temperatura (°C)")

    chart_temp = (
        alt.Chart(df_temp)
        .mark_line(point=True)
        .encode(
            x=alt.X("data_registro:T", title="Data"),
            y=alt.Y("Temperatura (°C):Q", scale=alt.Scale(zero=False)),
            color=alt.Color(
                "Série:N",
                scale=alt.Scale(
                    domain=["Temp. máxima (°C)", "Temp. média (°C)", "Temp. mínima (°C)"],
                    range=["#dc2626", "#f59e0b", "#2563eb"],
                ),
            ),
            tooltip=["data_registro:T", "Série:N", "Temperatura (°C):Q"],
        )
        .properties(height=300)
    )
    st.altair_chart(chart_temp, use_container_width=True)

with col_g2:
    st.subheader("🌧️ Precipitação Diária Acumulada (mm)")
    chart_chuva = (
        alt.Chart(df_filtrado)
        .mark_bar(color="#0f4c5c")
        .encode(
            x=alt.X("data_registro:T", title="Data"),
            y=alt.Y("precipitacao_mm:Q", title="Precipitação (mm)"),
            tooltip=[
                alt.Tooltip("data_registro:T", title="Data"),
                alt.Tooltip("precipitacao_mm:Q", title="Chuva (mm)"),
                alt.Tooltip("condicao_hidrica:N", title="Condição"),
            ],
        )
        .properties(height=300)
    )
    st.altair_chart(chart_chuva, use_container_width=True)

# =====================================================================
# BLOCO 3 — TABELA COM RÓTULOS AMIGÁVEIS AO PRODUTOR
# =====================================================================
st.subheader("📋 Registros Diários Consolidados")
df_exibicao = df_filtrado[[
    "data_registro",
    "temp_max_c",
    "temp_min_c",
    "temp_media_c",
    "amplitude_termica_c",
    "precipitacao_mm",
    "condicao_hidrica",
    "risco_geada",
]].rename(columns={
    "data_registro": "Data",
    "temp_max_c": "Temp. máxima (°C)",
    "temp_min_c": "Temp. mínima (°C)",
    "temp_media_c": "Temp. média (°C)",
    "amplitude_termica_c": "Amplitude (°C)",
    "precipitacao_mm": "Precipitação (mm)",
    "condicao_hidrica": "Condição hídrica",
    "risco_geada": "Risco de geada",
})
st.dataframe(df_exibicao, use_container_width=True, hide_index=True)

# =====================================================================
# BLOCO 4 — ORIENTAÇÕES AO PRODUTOR, FONTE E LIMITAÇÕES (VISÍVEL NO PAINEL)
# =====================================================================
st.divider()
st.info(
    "**Como ler estes números no campo:**\n"
    "- **1 mm de chuva = 1 litro de água por metro quadrado (10.000 litros/hectare).**\n"
    "- **Por que consideramos Dia Seco abaixo de 1,0 mm?** Garoas menores que 1 mm evaporam rapidamente na folhagem e na palhada sem chegar à zona radicular das plantas.\n\n"
    "**Fonte, Unidades e Limitações:**\n"
    "- **Fonte:** API Histórica Open-Meteo (`https://open-meteo.com/`) · Unidades: `°C` (a 2 m) e `mm` · Fuso: `America/Sao_Paulo`.\n"
    "- **Histórico não é previsão:** Este painel mostra o que **já ocorreu** nos últimos 30 dias e não substitui a previsão do tempo para dias futuros.\n"
    "- **Natureza dos dados:** Estimativas de reanálise atmosférica em grade espacial (~9 a 11 km), não substituindo medições diretas de pluviômetro no sítio.\n"
    "- **Ética e LGPD:** Utiliza apenas coordenadas públicas de Garça — SP, sem coleta de dados pessoais de produtores."
)