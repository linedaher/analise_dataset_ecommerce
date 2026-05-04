import os
import json
import requests
import pandas as pd
import streamlit as st
import kagglehub

URL_GEOJSON = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
    "?formato=application/vnd.geo%2Bjson&qualidade=minima&intrarregiao=UF"
)
CAMINHO_GEOJSON = "assets/brazil_states.geojson"

# Mapeamento IBGE codarea → sigla UF
CODAREA_PARA_UF = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA",
    "16": "AP", "17": "TO", "21": "MA", "22": "PI", "23": "CE",
    "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE",
    "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
    "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT",
    "52": "GO", "53": "DF",
}

ARQUIVOS_CSV = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}


@st.cache_data(show_spinner=False)
def carregar_dados() -> dict[str, pd.DataFrame]:
    """Baixa o dataset Olist via kagglehub e carrega os 9 CSVs em memória."""
    caminho = kagglehub.dataset_download("olistbr/brazilian-ecommerce")
    dados = {}
    for chave, arquivo in ARQUIVOS_CSV.items():
        dados[chave] = pd.read_csv(os.path.join(caminho, arquivo))
    return dados


@st.cache_data(show_spinner=False)
def carregar_geojson() -> dict:
    """Carrega o GeoJSON dos estados brasileiros, baixando da API do IBGE se necessário."""
    if not os.path.exists(CAMINHO_GEOJSON):
        os.makedirs("assets", exist_ok=True)
        resposta = requests.get(URL_GEOJSON, timeout=30)
        resposta.raise_for_status()
        geojson = resposta.json()
        # A API do IBGE retorna código numérico — adiciona SIGLA_UF para o plotly
        for feature in geojson["features"]:
            codigo = str(feature["properties"].get("codarea", ""))
            feature["properties"]["SIGLA_UF"] = CODAREA_PARA_UF.get(codigo, "")
        with open(CAMINHO_GEOJSON, "w", encoding="utf-8") as arquivo:
            json.dump(geojson, arquivo)
    with open(CAMINHO_GEOJSON, encoding="utf-8") as arquivo:
        return json.load(arquivo)
