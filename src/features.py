import pandas as pd

MAPA_REGIOES = {
    "AC": "Norte", "AM": "Norte", "AP": "Norte", "PA": "Norte",
    "RO": "Norte", "RR": "Norte", "TO": "Norte",
    "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste",
    "PB": "Nordeste", "PE": "Nordeste", "PI": "Nordeste", "RN": "Nordeste", "SE": "Nordeste",
    "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MS": "Centro-Oeste", "MT": "Centro-Oeste",
    "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
    "PR": "Sul", "RS": "Sul", "SC": "Sul",
}

ORDEM_REGIOES = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]


def enriquecer_pedidos(dados: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Adiciona colunas derivadas às tabelas de pedidos e itens."""
    pedidos = dados["orders"].copy()
    itens = dados["order_items"].copy()
    clientes = dados["customers"].copy()

    # Converter timestamps
    colunas_ts = [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for coluna in colunas_ts:
        pedidos[coluna] = pd.to_datetime(pedidos[coluna], errors="coerce")

    # Atraso de entrega: positivo = atrasado, negativo = adiantado
    pedidos["dias_atraso_entrega"] = (
        pedidos["order_delivered_customer_date"]
        - pedidos["order_estimated_delivery_date"]
    ).dt.days
    pedidos["atrasado"] = (
        pedidos["dias_atraso_entrega"].notna() & (pedidos["dias_atraso_entrega"] > 0)
    )

    # Duração de cada etapa do pipeline logístico
    pedidos["tempo_aprovacao"] = (
        pedidos["order_approved_at"] - pedidos["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400
    pedidos["tempo_postagem"] = (
        pedidos["order_delivered_carrier_date"] - pedidos["order_approved_at"]
    ).dt.total_seconds() / 86400
    pedidos["tempo_transito"] = (
        pedidos["order_delivered_customer_date"] - pedidos["order_delivered_carrier_date"]
    ).dt.total_seconds() / 86400

    # 2016 é período parcial (poucos pedidos) — sinalizar para análises temporais
    pedidos["ano"] = pedidos["order_purchase_timestamp"].dt.year
    pedidos["periodo_parcial"] = pedidos["ano"] == 2016

    # Adicionar estado e região do cliente
    pedidos = pedidos.merge(
        clientes[["customer_id", "customer_state"]], on="customer_id", how="left"
    )
    pedidos["regiao_cliente"] = pedidos["customer_state"].map(MAPA_REGIOES)

    # Proporção do frete no valor total do item
    denominador = itens["price"] + itens["freight_value"]
    itens["proporcao_frete"] = 0.0
    itens.loc[denominador > 0, "proporcao_frete"] = (
        itens["freight_value"] / denominador
    )

    return pedidos, itens


def calcular_resumo_estados(
    dados: dict, pedidos: pd.DataFrame, itens: pd.DataFrame
) -> pd.DataFrame:
    """Agrega as métricas principais por estado do cliente."""
    avaliacoes = dados["reviews"].copy()
    vendedores = dados["sellers"].copy()

    # Apenas pedidos entregues para métricas de CSAT e SLA
    entregues = pedidos[pedidos["order_status"] == "delivered"].copy()

    # CSAT por estado
    csat = avaliacoes.merge(
        entregues[["order_id", "customer_state"]], on="order_id", how="inner"
    )
    csat_estado = (
        csat.groupby("customer_state")["review_score"]
        .mean()
        .reset_index()
        .rename(columns={"customer_state": "estado", "review_score": "csat_medio"})
    )

    # Tempo de entrega e % de atraso por estado
    metricas_entrega = (
        entregues.groupby("customer_state")
        .agg(
            dias_entrega_medio=("tempo_transito", "mean"),
            pct_atrasado=("atrasado", "mean"),
            total_pedidos=("order_id", "count"),
        )
        .reset_index()
        .rename(columns={"customer_state": "estado"})
    )

    # Proporção de frete por estado
    itens_entregues = itens.merge(
        entregues[["order_id", "customer_state"]], on="order_id", how="inner"
    )
    frete_estado = (
        itens_entregues.groupby("customer_state")["proporcao_frete"]
        .mean()
        .reset_index()
        .rename(columns={"customer_state": "estado", "proporcao_frete": "proporcao_frete_medio"})
    )

    # Índice de gap: pedidos / sellers por estado
    pedidos_estado = (
        pedidos.groupby("customer_state")["order_id"]
        .count()
        .reset_index()
        .rename(columns={"customer_state": "estado", "order_id": "pedidos_total"})
    )
    sellers_estado = (
        vendedores.groupby("seller_state")["seller_id"]
        .count()
        .reset_index()
        .rename(columns={"seller_state": "estado", "seller_id": "sellers_total"})
    )
    gap = pedidos_estado.merge(sellers_estado, on="estado", how="left")
    gap["sellers_total"] = gap["sellers_total"].fillna(1)
    gap["indice_gap"] = gap["pedidos_total"] / gap["sellers_total"]

    # Consolidar tudo
    resumo = metricas_entrega.copy()
    resumo = resumo.merge(csat_estado, on="estado", how="left")
    resumo = resumo.merge(frete_estado, on="estado", how="left")
    resumo = resumo.merge(
        gap[["estado", "indice_gap", "pedidos_total", "sellers_total"]], on="estado", how="left"
    )
    resumo["regiao"] = resumo["estado"].map(MAPA_REGIOES)

    return resumo


def calcular_resumo_pagamentos(dados: dict, pedidos: pd.DataFrame) -> pd.DataFrame:
    """Cruza pagamentos com estado/região do cliente."""
    pagamentos = dados["payments"].copy()
    estados = pedidos[["order_id", "customer_state", "regiao_cliente"]].dropna()
    return pagamentos.merge(estados, on="order_id", how="inner")


def calcular_resumo_regioes(resumo_estados: pd.DataFrame) -> pd.DataFrame:
    """Agrega o resumo de estados por macrorregião com perfil estratégico."""
    agrupado = (
        resumo_estados.groupby("regiao")
        .agg(
            csat_medio=("csat_medio", "mean"),
            dias_entrega=("dias_entrega_medio", "mean"),
            pct_atrasado=("pct_atrasado", "mean"),
            proporcao_frete=("proporcao_frete_medio", "mean"),
            indice_gap=("indice_gap", "mean"),
            total_pedidos=("total_pedidos", "sum"),
        )
        .reset_index()
    )

    def classificar_perfil(linha):
        if linha["csat_medio"] < 3.9 and linha["dias_entrega"] > 15:
            return "🎯 Fronteira — Alta Prioridade"
        elif linha["csat_medio"] >= 4.0 and linha["dias_entrega"] <= 12:
            return "✅ Mercado Maduro"
        elif linha["indice_gap"] > 200:
            return "📈 Em Desenvolvimento"
        else:
            return "⚠️ Em Atenção"

    agrupado["perfil"] = agrupado.apply(classificar_perfil, axis=1)

    # Formatar colunas para exibição
    agrupado["csat_medio"] = agrupado["csat_medio"].round(2)
    agrupado["dias_entrega"] = agrupado["dias_entrega"].round(1)
    agrupado["pct_atrasado"] = (agrupado["pct_atrasado"] * 100).round(1)
    agrupado["proporcao_frete"] = (agrupado["proporcao_frete"] * 100).round(1)
    agrupado["indice_gap"] = agrupado["indice_gap"].round(0).astype(int)

    agrupado.columns = [
        "Região", "CSAT Médio", "Entrega (dias)", "% Atrasado",
        "Frete %", "Pedidos/Seller", "Total Pedidos", "Perfil Estratégico",
    ]
    # Ordenar por prioridade (CSAT crescente = pior primeiro)
    return agrupado.sort_values("CSAT Médio").reset_index(drop=True)
