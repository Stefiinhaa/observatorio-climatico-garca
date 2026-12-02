import json
from datetime import datetime
from pathlib import Path
import requests

# Configurações do recorte — Garça/SP
LOCALIDADE_ID = "garca_sp"
LOCALIDADE_NOME = "Garça - SP"
LATITUDE = -22.2106
LONGITUDE = -49.6561
DATA_INICIO = "2026-03-01"
DATA_FIM = "2026-03-30"
VARIAVEIS = "temperature_2m_max,temperature_2m_min,precipitation_sum"
FUSO_HORARIO = "America/Sao_Paulo"

URL_API = "https://archive-api.open-meteo.com/v1/archive"
PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"
ARQUIVO_JSON = PASTA_DADOS / "clima_garca_bruto.json"


def coletar_dados():
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": DATA_INICIO,
        "end_date": DATA_FIM,
        "daily": VARIAVEIS,
        "timezone": FUSO_HORARIO,
    }

    print("=" * 65)
    print("OBSERVATÓRIO CLIMÁTICO LOCAL — COLETA DE DADOS (OPEN-METEO)")
    print("=" * 65)
    response = requests.get(URL_API, params=params, timeout=30)
    response.raise_for_status()
    dados_brutos = response.json()

    # Preserva o JSON original integralmente
    with open(ARQUIVO_JSON, "w", encoding="utf-8") as f:
        json.dump(dados_brutos, f, ensure_ascii=False, indent=2)

    total_dias = len(dados_brutos.get("daily", {}).get("time", []))
    print(f"[SUCESSO] Status HTTP {response.status_code} | Dias retornados: {total_dias}")
    print(f"[SUCESSO] Coordenadas da grade API: lat={dados_brutos.get('latitude')}, lon={dados_brutos.get('longitude')}")
    print(f"[SUCESSO] Fuso retornado: {dados_brutos.get('timezone')} | Unidades: {dados_brutos.get('daily_units')}")
    print(f"[SUCESSO] JSON preservado em: {ARQUIVO_JSON}")
    print(f"[INFO]    Data/Hora da coleta: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")


if __name__ == "__main__":
    coletar_dados()