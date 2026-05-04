import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Centro geográfico aproximado do Brasil
CENTRO_BRASIL = {"lat": -14.2, "lon": -51.9}
ZOOM_BRASIL = 2.8

ROTULOS_PAGAMENTO = {
    "credit_card": "Cartão de Crédito",
    "boleto": "Boleto",
    "debit_card": "Cartão de Débito",
    "voucher": "Voucher",
}


# ── Mapas Geográficos ─────────────────────────────────────────────────────────

def mapa_csat_estado(resumo_estados: pd.DataFrame, geojson: dict) -> go.Figure:
    """Mapa choropleth com CSAT médio por estado."""
    fig = px.choropleth_mapbox(
        resumo_estados.dropna(subset=["csat_medio"]),
        geojson=geojson,
        locations="estado",
        featureidkey="properties.SIGLA_UF",
        color="csat_medio",
        color_continuous_scale=["#d73027", "#fee08b", "#1a9850"],
        range_color=[3.0, 5.0],
        mapbox_style="carto-positron",
        zoom=ZOOM_BRASIL,
        center=CENTRO_BRASIL,
        opacity=0.75,
        title="CSAT Médio por Estado",
        labels={"csat_medio": "CSAT Médio", "estado": "Estado"},
        hover_data={"estado": True, "csat_medio": ":.2f", "regiao": True},
    )
    fig.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})
    return fig


def mapa_gap_estado(resumo_estados: pd.DataFrame, geojson: dict) -> go.Figure:
    """Mapa choropleth com índice de gap (pedidos/seller) por estado."""
    fig = px.choropleth_mapbox(
        resumo_estados.dropna(subset=["indice_gap"]),
        geojson=geojson,
        locations="estado",
        featureidkey="properties.SIGLA_UF",
        color="indice_gap",
        color_continuous_scale=["#1a9850", "#fee08b", "#d73027"],
        mapbox_style="carto-positron",
        zoom=ZOOM_BRASIL,
        center=CENTRO_BRASIL,
        opacity=0.75,
        title="Índice de Gap por Estado (Pedidos / Sellers)",
        labels={"indice_gap": "Pedidos/Seller", "estado": "Estado"},
        hover_data={"estado": True, "indice_gap": ":.0f", "csat_medio": ":.2f"},
    )
    fig.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})
    return fig


# ── DNA Regional ──────────────────────────────────────────────────────────────

def grafico_entrega_estado(resumo_estados: pd.DataFrame) -> go.Figure:
    """Barras horizontais: top 10 estados por maior tempo médio de entrega."""
    top10 = (
        resumo_estados.dropna(subset=["dias_entrega_medio"])
        .nlargest(10, "dias_entrega_medio")[["estado", "dias_entrega_medio", "regiao"]]
        .sort_values("dias_entrega_medio")
    )
    media_nacional = resumo_estados["dias_entrega_medio"].mean()
    fig = px.bar(
        top10,
        x="dias_entrega_medio",
        y="estado",
        orientation="h",
        color="regiao",
        title="Top 10 Estados — Maior Tempo Médio de Entrega",
        labels={"dias_entrega_medio": "Dias", "estado": "Estado", "regiao": "Região"},
        text="dias_entrega_medio",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_traces(texttemplate="%{text:.1f}d", textposition="outside")
    fig.add_vline(
        x=media_nacional, line_dash="dash", line_color="gray",
        annotation_text=f"Média BR: {media_nacional:.1f}d",
        annotation_position="top right",
    )
    return fig


def grafico_mix_pagamento(resumo_pagamentos: pd.DataFrame) -> go.Figure:
    """Stacked bar 100%: distribuição de meios de pagamento por macrorregião."""
    df = resumo_pagamentos[resumo_pagamentos["payment_type"].isin(ROTULOS_PAGAMENTO)].copy()
    df["meio_pagamento"] = df["payment_type"].map(ROTULOS_PAGAMENTO)
    contagem = df.groupby(["regiao_cliente", "meio_pagamento"]).size().reset_index(name="qtd")
    contagem["pct"] = contagem.groupby("regiao_cliente")["qtd"].transform(
        lambda x: x / x.sum() * 100
    )
    fig = px.bar(
        contagem,
        x="regiao_cliente",
        y="pct",
        color="meio_pagamento",
        barmode="stack",
        title="Mix de Pagamento por Região (%)",
        labels={"pct": "%", "regiao_cliente": "Região", "meio_pagamento": "Meio de Pagamento"},
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(yaxis_range=[0, 100])
    return fig


def tabela_resumo_estados(resumo_estados: pd.DataFrame) -> pd.DataFrame:
    """Tabela síntese por estado com métricas principais."""
    colunas = ["estado", "regiao", "csat_medio", "dias_entrega_medio", "pct_atrasado",
               "proporcao_frete_medio", "total_pedidos"]
    df = resumo_estados[colunas].copy().sort_values("csat_medio", ascending=False)
    df.columns = ["Estado", "Região", "CSAT Médio", "Entrega (dias)", "% Atrasado",
                  "Frete %", "Pedidos"]
    df["CSAT Médio"] = df["CSAT Médio"].round(2)
    df["Entrega (dias)"] = df["Entrega (dias)"].round(1)
    df["% Atrasado"] = (df["% Atrasado"] * 100).round(1)
    df["Frete %"] = (df["Frete %"] * 100).round(1)
    return df.reset_index(drop=True)


# ── Gap Oferta / Demanda ──────────────────────────────────────────────────────

def grafico_pedidos_por_seller(resumo_estados: pd.DataFrame) -> go.Figure:
    """
    Barras horizontais: pedidos por seller local por estado (top 15).
    Quanto maior o índice, mais subatendido está o mercado local.
    """
    top15 = (
        resumo_estados.dropna(subset=["indice_gap"])
        .nlargest(15, "indice_gap")[["estado", "indice_gap", "regiao"]]
        .sort_values("indice_gap")
    )
    media_nacional = resumo_estados["indice_gap"].median()
    fig = px.bar(
        top15,
        x="indice_gap",
        y="estado",
        orientation="h",
        color="regiao",
        title="Pedidos por Seller Local — Estados Mais Subatendidos",
        labels={
            "indice_gap": "Pedidos por Seller",
            "estado": "Estado",
            "regiao": "Região",
        },
        text="indice_gap",
        color_discrete_sequence=px.colors.qualitative.Set1,
    )
    fig.update_traces(texttemplate="%{text:.0f}x", textposition="outside")
    fig.add_vline(
        x=media_nacional, line_dash="dash", line_color="gray",
        annotation_text=f"Mediana BR: {media_nacional:.0f}x",
        annotation_position="top right",
    )
    return fig


def grafico_gap_vs_csat(resumo_estados: pd.DataFrame) -> go.Figure:
    """Scatter: índice de gap × CSAT médio por estado."""
    df = resumo_estados.dropna(subset=["indice_gap", "csat_medio", "total_pedidos"]).copy()
    fig = px.scatter(
        df,
        x="indice_gap",
        y="csat_medio",
        text="estado",
        size="total_pedidos",
        color="regiao",
        title="Correlação: Gap de Sellers × Satisfação (CSAT)",
        labels={
            "indice_gap": "Pedidos por Seller Local",
            "csat_medio": "CSAT Médio",
            "regiao": "Região",
        },
        color_discrete_sequence=px.colors.qualitative.Set1,
        size_max=50,
    )
    fig.update_traces(textposition="top center")
    return fig


# ── Logística ─────────────────────────────────────────────────────────────────

def grafico_etapas_pipeline(
    pedidos: pd.DataFrame, regiao: str | None = None
) -> go.Figure:
    """Barras: tempo médio de cada etapa do pipeline logístico."""
    entregues = pedidos[pedidos["order_status"] == "delivered"].copy()
    if regiao and regiao != "Todas":
        entregues = entregues[entregues["regiao_cliente"] == regiao]

    etapas = {
        "Compra → Aprovação": entregues["tempo_aprovacao"].mean(),
        "Aprovação → Postagem": entregues["tempo_postagem"].mean(),
        "Postagem → Entrega": entregues["tempo_transito"].mean(),
    }
    df = pd.DataFrame({"Etapa": list(etapas.keys()), "Dias": list(etapas.values())})
    sufixo = f" — {regiao}" if regiao and regiao != "Todas" else " — Brasil"
    fig = px.bar(
        df,
        x="Etapa",
        y="Dias",
        title=f"Tempo Médio por Etapa do Pipeline Logístico{sufixo}",
        color="Etapa",
        text="Dias",
        color_discrete_sequence=["#42A5F5", "#66BB6A", "#FFA726"],
    )
    fig.update_traces(texttemplate="%{text:.1f}d", textposition="outside")
    fig.update_layout(showlegend=False, yaxis_title="Dias em Média")
    return fig


def grafico_atrasos_estado(
    resumo_estados: pd.DataFrame, regiao: str | None = None
) -> go.Figure:
    """Barras horizontais: top 10 estados por % de pedidos atrasados."""
    df = resumo_estados.dropna(subset=["pct_atrasado"]).copy()
    if regiao and regiao != "Todas":
        df = df[df["regiao"] == regiao]

    n = min(10, len(df))
    top = df.nlargest(n, "pct_atrasado")[["estado", "pct_atrasado", "regiao"]].sort_values("pct_atrasado")
    top["pct_display"] = top["pct_atrasado"] * 100
    media = df["pct_atrasado"].mean() * 100

    sufixo = f" — {regiao}" if regiao and regiao != "Todas" else ""
    fig = px.bar(
        top,
        x="pct_display",
        y="estado",
        orientation="h",
        color="regiao",
        title=f"Estados com Maior % de Pedidos Atrasados{sufixo}",
        labels={"pct_display": "% Atrasados", "estado": "Estado", "regiao": "Região"},
        text="pct_display",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.add_vline(
        x=media, line_dash="dash", line_color="gray",
        annotation_text=f"Média: {media:.1f}%",
        annotation_position="top right",
    )
    return fig


# ── Pagamentos ────────────────────────────────────────────────────────────────

def grafico_tipos_pagamento(resumo_pagamentos: pd.DataFrame) -> go.Figure:
    """Barras: distribuição de meios de pagamento com % do total."""
    df = resumo_pagamentos[resumo_pagamentos["payment_type"].isin(ROTULOS_PAGAMENTO)].copy()
    df["meio"] = df["payment_type"].map(ROTULOS_PAGAMENTO)
    contagem = df["meio"].value_counts().reset_index()
    contagem.columns = ["Meio de Pagamento", "Quantidade"]
    contagem["% do Total"] = (contagem["Quantidade"] / contagem["Quantidade"].sum() * 100).round(1)
    fig = px.bar(
        contagem,
        x="Meio de Pagamento",
        y="Quantidade",
        title="Distribuição de Meios de Pagamento",
        text="% do Total",
        color="Meio de Pagamento",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    fig.update_layout(showlegend=False)
    return fig


def grafico_parcelamento_regiao(resumo_pagamentos: pd.DataFrame) -> go.Figure:
    """Barras: média de parcelas no cartão de crédito por macrorregião."""
    credito = resumo_pagamentos[resumo_pagamentos["payment_type"] == "credit_card"].copy()
    parcelamento = (
        credito.groupby("regiao_cliente")["payment_installments"]
        .mean()
        .reset_index()
        .rename(columns={"regiao_cliente": "Região", "payment_installments": "Média de Parcelas"})
        .sort_values("Média de Parcelas", ascending=False)
    )
    fig = px.bar(
        parcelamento,
        x="Região",
        y="Média de Parcelas",
        title="Média de Parcelas (Cartão de Crédito) por Região",
        color="Média de Parcelas",
        color_continuous_scale=["#90CAF9", "#1565C0"],
        text="Média de Parcelas",
    )
    fig.update_traces(texttemplate="%{text:.1f}x", textposition="outside")
    fig.update_coloraxes(showscale=False)
    return fig
