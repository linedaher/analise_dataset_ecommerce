# Olist E-Commerce — Análise Executiva

Aplicativo de análise interativa do **Brazilian E-Commerce Public Dataset by Olist**, construído com Streamlit e Plotly. O projeto transforma ~100 mil pedidos reais (2016–2018) em um relatório executivo voltado a investidores, com foco em desigualdade regional, eficiência logística e comportamento de pagamentos.

## Demonstração

Acesse o app em produção: **[dataset-ecommerce.streamlit.app](https://dataset-ecommerce.streamlit.app/)**

## Pré-requisitos

- Python 3.10+
- Conta no Kaggle com token de API configurado

## Instalação

```bash
# 1. Clone o repositório
git clone <url-do-repositorio>
cd postech

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Configure o token do Kaggle
export KAGGLE_API_TOKEN=seu_token_aqui
# ou crie o arquivo ~/.kaggle/kaggle.json com {"key": "seu_token"}

# 4. Execute o app
streamlit run app.py
```

Acesse em `http://localhost:8501`.

Na primeira execução, o app baixa automaticamente:
- O dataset Olist via `kagglehub` (~43 MB, salvo em cache)
- O GeoJSON dos estados brasileiros via API do IBGE (salvo em `assets/`)

As execuções seguintes usam cache — sem re-download.

## Estrutura do Projeto

```
postech/
├── app.py                      # Aplicativo Streamlit (entry point)
├── requirements.txt            # Dependências Python
│
├── src/
│   ├── data_loader.py          # Download e cache do dataset (kagglehub + IBGE)
│   ├── features.py             # Engenharia de features e agregações
│   └── charts.py               # Funções de visualização (Plotly)
│
├── assets/
│   └── brazil_states.geojson   # GeoJSON dos estados (gerado automaticamente)
│
├── executive_report.md         # Relatório executivo para investidores
└── README.md                   # Este arquivo
```

## Seções do App

| Seção | Conteúdo |
|---|---|
| **Visão Geral** | KPIs consolidados: pedidos, GMV, CSAT médio, % no prazo |
| **Panorama Regional** | Mapas de CSAT e gap de sellers, entrega por estado, mix de pagamento, índice de gap |
| **Operações** | Pipeline logístico por etapa com filtro de região, % de atrasos, meios de pagamento |
| **Síntese para Investidores** | Diagnóstico por macrorregião, perfil estratégico e recomendações acionáveis |

## Dataset

| Atributo | Valor |
|---|---|
| Fonte | [Kaggle — Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) |
| Licença | CC BY-NC-SA 4.0 |
| Período | Setembro 2016 – Setembro 2018 |
| Volume | ~100 mil pedidos, 9 tabelas CSV |

### Tabelas utilizadas

| Tabela | Descrição |
|---|---|
| `olist_customers_dataset` | Clientes com CEP, cidade e estado |
| `olist_orders_dataset` | Pedidos com status e todos os timestamps |
| `olist_order_items_dataset` | Itens por pedido: produto, seller, preço, frete |
| `olist_order_payments_dataset` | Pagamentos: tipo, parcelas, valor |
| `olist_order_reviews_dataset` | Avaliações: nota (1–5) e comentário |
| `olist_products_dataset` | Produtos: categoria, peso, dimensões |
| `olist_sellers_dataset` | Sellers com CEP, cidade e estado |
| `olist_geolocation_dataset` | Coordenadas lat/lng por CEP |
| `product_category_name_translation` | Tradução de categorias para inglês |

## Métricas e Features Derivadas

| Feature | Descrição |
|---|---|
| `dias_atraso_entrega` | Diferença em dias entre entrega real e estimada |
| `atrasado` | Booleano: entrega real > estimada |
| `tempo_aprovacao` | Dias entre compra e aprovação do pagamento |
| `tempo_postagem` | Dias entre aprovação e postagem pelo seller |
| `tempo_transito` | Dias entre postagem e entrega ao cliente |
| `proporcao_frete` | `frete / (preço + frete)` por item |
| `indice_gap` | `pedidos / sellers` por estado — mede subatendimento local |
| `regiao_cliente` | Macrorregião mapeada a partir da UF do cliente |

## Decisões de Qualidade dos Dados

| Problema | Decisão |
|---|---|
| Pedidos sem data de entrega | Excluídos das métricas de SLA e CSAT (apenas `status = delivered`) |
| `geolocation` com múltiplas entradas por CEP | Deduplicado; primeira ocorrência mantida |
| Pedidos de 2016 (período parcial, ~300 pedidos) | Sinalizados com flag `periodo_parcial`; excluídos de análises de tendência |
| Itens com `preço + frete = 0` | `proporcao_frete` fixada em 0 para evitar divisão por zero |

## Limitações Conhecidas

- **Baixa recompra**: ~97% dos clientes compraram apenas uma vez — análises de retenção são limitadas pelo período coberto (2 anos).
- **2016 parcial**: o dataset começa em setembro de 2016 com volume muito baixo; incluí-lo em séries temporais distorce a linha de base.
- **Geolocalização por CEP**: coordenadas representam o centroide do CEP, não o endereço exato.
- **Reviews não obrigatórias**: há viés de seleção — clientes muito satisfeitos ou insatisfeitos tendem a avaliar mais.
- **Anonimização**: nomes de produtos e sellers foram removidos; análises de marca ou seller específico não são possíveis.

## Reprodutibilidade

O app é totalmente reprodutível a partir do zero seguindo a seção de instalação. O único requisito externo é o token do Kaggle. O GeoJSON é baixado programaticamente da API pública do IBGE.
