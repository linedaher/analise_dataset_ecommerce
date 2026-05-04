import streamlit as st
import pandas as pd
from src.data_loader import carregar_dados, carregar_geojson
from src.features import (
    enriquecer_pedidos,
    calcular_resumo_estados,
    calcular_resumo_pagamentos,
    calcular_resumo_regioes,
    MAPA_REGIOES,
)
from src import charts

st.set_page_config(
    page_title="Olist — Relatório Executivo",
    page_icon="📦",
    layout="wide",
)

# ── Carregamento e processamento ──────────────────────────────────────────────
with st.spinner("Carregando e processando dados..."):
    dados = carregar_dados()
    geojson = carregar_geojson()
    pedidos, itens = enriquecer_pedidos(dados)
    resumo_estados = calcular_resumo_estados(dados, pedidos, itens)
    resumo_pagamentos = calcular_resumo_pagamentos(dados, pedidos)
    resumo_regioes = calcular_resumo_regioes(resumo_estados)

entregues = pedidos[pedidos["order_status"] == "delivered"]

# ── Navegação ─────────────────────────────────────────────────────────────────
st.sidebar.title("📦 Olist Analytics")
st.sidebar.caption("Brazilian E-Commerce Dataset · 2016–2018")
secao = st.sidebar.radio(
    "Navegação",
    ["Visão Geral", "Panorama Regional", "Operações", "Síntese para Investidores"],
)

# ── Visão Geral ───────────────────────────────────────────────────────────────
if secao == "Visão Geral":
    st.title("Olist E-Commerce — Relatório Executivo")
    st.caption("Dataset: Brazilian E-Commerce Public Dataset by Olist | 2016–2018 | ~100 mil pedidos")

    pedidos_ativos = pedidos[pedidos["order_status"] != "canceled"]
    gmv = (dados["order_items"]["price"] + dados["order_items"]["freight_value"]).sum()
    csat_medio = dados["reviews"]["review_score"].mean()
    pct_no_prazo = (1 - entregues["atrasado"].mean()) * 100

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total de Pedidos", f"{len(pedidos_ativos):,.0f}")
    c2.metric("GMV Total", f"R$ {gmv / 1e6:.1f}M")
    c3.metric("CSAT Médio", f"{csat_medio:.2f} / 5,0")
    c4.metric("Pedidos no Prazo", f"{pct_no_prazo:.1f}%")

    st.markdown("---")
    st.subheader("Principais Achados")
    st.markdown(
        """
        1. **Desigualdade regional significativa** — Estados do Norte e Nordeste apresentam CSAT
           até 1 ponto abaixo da média nacional, fortemente correlacionado com tempo de entrega
           2 a 3× maior do que em SP.
        2. **Logística como gargalo central** — A etapa de postagem pelo seller é o maior componente
           variável do lead time e o principal driver de atrasos.
        3. **Oportunidade de expansão no Centro-Oeste e Norte** — Alta demanda com baixa cobertura
           de sellers indica mercados subatendidos com potencial de crescimento imediato.
        """
    )
    st.markdown("---")
    st.caption("Use o menu lateral para navegar pelas frentes analíticas.")

# ── Panorama Regional ─────────────────────────────────────────────────────────
elif secao == "Panorama Regional":
    st.title("Panorama Regional")
    st.caption(
        "O Brasil não é um mercado homogêneo. CSAT, logística e comportamento de pagamento "
        "variam significativamente entre regiões — nenhuma estratégia única otimiza todas."
    )

    # Mapas lado a lado
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            charts.mapa_csat_estado(resumo_estados, geojson), use_container_width=True
        )
    with col2:
        st.plotly_chart(
            charts.mapa_gap_estado(resumo_estados, geojson), use_container_width=True
        )

    st.markdown("---")

    # Entrega e mix de pagamento
    col3, col4 = st.columns(2)
    with col3:
        st.plotly_chart(
            charts.grafico_entrega_estado(resumo_estados), use_container_width=True
        )
    with col4:
        st.plotly_chart(
            charts.grafico_mix_pagamento(resumo_pagamentos), use_container_width=True
        )

    st.markdown("---")

    # Gap de oferta
    st.subheader("Desproporção entre Demanda e Oferta de Sellers")
    st.caption(
        "Índice calculado como **pedidos / número de sellers no estado**. "
        "Um valor alto indica que poucos sellers precisam atender muita demanda local — "
        "o mercado está subatendido e tende a ter pior CSAT e frete mais caro."
    )
    col5, col6 = st.columns(2)
    with col5:
        st.plotly_chart(
            charts.grafico_pedidos_por_seller(resumo_estados), use_container_width=True
        )
    with col6:
        st.plotly_chart(
            charts.grafico_gap_vs_csat(resumo_estados), use_container_width=True
        )

    st.markdown("---")

    # Tabela síntese por estado
    st.subheader("Tabela Síntese por Estado")
    st.dataframe(
        charts.tabela_resumo_estados(resumo_estados),
        use_container_width=True,
        hide_index=True,
    )

# ── Operações ─────────────────────────────────────────────────────────────────
elif secao == "Operações":
    st.title("Operações")
    st.caption("Análise do pipeline logístico e comportamento de pagamentos por região.")

    # Filtro de região
    regioes_disponiveis = ["Todas"] + sorted(
        [r for r in resumo_estados["regiao"].dropna().unique()]
    )
    regiao_filtro = st.selectbox("Filtrar por região", regioes_disponiveis)

    st.markdown("---")
    st.subheader("Pipeline Logístico")
    st.caption(
        "Decomposição do tempo total de entrega em três etapas. "
        "A etapa de **postagem pelo seller** é a de maior variância e principal causa de atrasos."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            charts.grafico_etapas_pipeline(pedidos, regiao_filtro),
            use_container_width=True,
        )
    with col2:
        st.plotly_chart(
            charts.grafico_atrasos_estado(resumo_estados, regiao_filtro),
            use_container_width=True,
        )

    st.markdown("---")
    st.subheader("Comportamento de Pagamentos")

    col3, col4 = st.columns(2)
    with col3:
        st.plotly_chart(
            charts.grafico_tipos_pagamento(resumo_pagamentos), use_container_width=True
        )
    with col4:
        st.plotly_chart(
            charts.grafico_parcelamento_regiao(resumo_pagamentos), use_container_width=True
        )

# ── Síntese para Investidores ─────────────────────────────────────────────────
elif secao == "Síntese para Investidores":
    st.title("Síntese para Investidores")
    st.caption(
        "Diagnóstico consolidado por macrorregião e recomendações acionáveis "
        "com métricas-alvo para acompanhamento."
    )

    st.subheader("Diagnóstico por Região")
    st.dataframe(resumo_regioes, use_container_width=True, hide_index=True)

    st.markdown(
        """
        **Como ler:** *Pedidos/Seller* indica quantos pedidos cada seller local precisa atender
        em média — quanto maior, mais subatendida está a região.
        O *Perfil Estratégico* combina CSAT, velocidade de entrega e índice de gap.
        """
    )

    st.markdown("---")
    st.subheader("Recomendações Acionáveis")

    recomendacoes = pd.DataFrame(
        {
            "Região / Escopo": [
                "Norte e Nordeste",
                "Centro-Oeste",
                "SP / Sul",
                "Todo o Brasil",
                "Nordeste",
            ],
            "Problema Identificado": [
                "CSAT baixo, entrega 2–3× acima da média nacional",
                "Alto índice de gap: muita demanda, poucos sellers locais",
                "Mercado maduro — potencial de otimização de margem",
                "Postagem pelo seller é o maior gargalo variável do lead time",
                "Alta penetração de boleto indica oportunidade de inclusão financeira",
            ],
            "Alavanca Recomendada": [
                "Centros de distribuição regionais ou parceiros logísticos locais",
                "Programa ativo de recrutamento de sellers no Centro-Oeste",
                "Estratégias de venda cruzada e aumento de ticket médio por categoria",
                "SLA máximo de postagem com sistema de incentivo e penalidade para sellers",
                "Parcelamento de boleto via parceiro fintech regional",
            ],
            "Métrica-Alvo": [
                "Reduzir entrega em 30% · CSAT ≥ 4,0",
                "Reduzir índice de gap em 50% nos estados-alvo",
                "Aumentar ticket médio em 15%",
                "% pedidos atrasados < 10% no âmbito nacional",
                "% boleto parcelado +20%",
            ],
        }
    )
    st.dataframe(recomendacoes, use_container_width=True, hide_index=True)
