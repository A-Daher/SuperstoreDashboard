import streamlit as st
import numpy as np
import plotly.express as px
import pandas as pd
from millify import millify
from streamlit_extras.metric_cards import style_metric_cards
import plotly.graph_objects as go
import altair as alt


def style_metric_cards(
    color: str = "#232323",
    background_color: str = "#FFF",
    border_size_px: int = 1,
    border_color: str = "#CCC",
    border_radius_px: int = 5,
    border_left_color: str = "#9AD8E1",
    box_shadow: bool = True,
):

    box_shadow_str = (
        "box-shadow: 0 0.15rem 1.75rem 0 rgba(58, 59, 69, 0.15) !important;"
        if box_shadow
        else "box-shadow: none !important;"
    )
    st.markdown(
        f"""
        <style>
            div[data-testid="metric-container"] {{
                background-color: {background_color};
                border: {border_size_px}px solid {border_color};
                padding: 5% 5% 5% 10%;
                border-radius: {border_radius_px}px;
                border-left: 0.5rem solid {border_left_color} !important;
                color: {color};
                {box_shadow_str}
            }}
             div[data-testid="metric-container"] p {{
              color: {color};
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


st.set_page_config(
    page_title="Analyse commerciale Superstore",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
        <style>
               .block-container {
                    padding-top: 1rem;
                    padding-bottom: 1rem;
                   
                }
        </style>
        """,
    unsafe_allow_html=True,
)


# Fonction pour obtenir le pourcentage de changement annuel d’une colonne
def get_per_year_change(col, df, metric):
    grp_years = df.groupby("year")[col].agg([metric])[metric]
    grp_years = grp_years.pct_change() * 100
    grp_years.fillna(0, inplace=True)
    grp_years = grp_years.apply(lambda x: f"{x:.1f}%" if pd.notnull(x) else "NaN")

    return grp_years


# Mettre le jeu de données en cache
@st.cache_data(ttl=3600)
def load_data():
    df = pd.read_excel("Sample - Superstore.xls", sheet_name=0)
    #  Extraire l'année et la stocker dans une nouvelle colonne
    df["year"] = df["Order Date"].dt.year
    # Calculer la différence entre la date d’expédition et la date de commande
    df["days to ship"] = abs(df["Ship Date"] - df["Order Date"]).dt.days

    # Calculer le pourcentage de variation des ventes, du profit et des commandes au fil des années
    grp_years_sales = get_per_year_change("Sales", df, "sum")
    grp_year_profit = get_per_year_change("Profit", df, "sum")
    grp_year_orders = get_per_year_change("Order ID", df, "count")

    return df, grp_years_sales, grp_year_profit, grp_year_orders


sidebar = st.sidebar
dash_1 = st.container()
dash_2 = st.container()
dash_3 = st.container()
dash_4 = st.container()
dash_5 = st.container()
dash_6 = st.container()

# Charger les données mises en cache
df_original, grp_years_sales, grp_year_profit, grp_year_orders = load_data()

with sidebar:

    # Extraire la liste des années
    year_list = grp_years_sales.index.to_list()  # Obtenir la liste des années uniques
    year_list.insert(0, "All")
    # Créer un filtre déroulant pour l'année
    selected_year = st.selectbox("Select a year", year_list)

    if selected_year == "All":
        df = df_original
    else:
        df = df_original[df_original["year"] == int(selected_year)]


with dash_1:
    st.markdown(
        """
        <h2 style='
            text-align: center; 
            padding-top: 60px;    /* espace depuis le haut */
            padding-bottom: 20px; /* espace depuis le bas */
        '>
            Tableau de bord des ventes Superstore
        </h2>
        """,
        unsafe_allow_html=True,
    )


with dash_2:
    # Calculer les indicateurs clés de performance (KPI)
    total_sales = df["Sales"].sum()
    total_profit = df["Profit"].sum()
    total_orders = df["Order ID"].nunique()

    # Changer le % de variation des principaux KPI en fonction du filtre
    if selected_year == "All":
        sales_per_change = grp_years_sales.iloc[-1]
        profit_per_change = grp_year_profit.iloc[-1]
        order_count_per_change = grp_year_orders.iloc[-1]
    else:
        sales_per_change = grp_years_sales[selected_year]
        profit_per_change = grp_year_profit[selected_year]
        order_count_per_change = grp_year_orders[selected_year]

    col1, col2, col3 = st.columns(3)
    # Créer la colonne d’écart
    # sales_per_change = grp_years_sales.iloc[-1]
    col1.metric(
        label="Ventes",
        value="$" + millify(total_sales, precision=2),
        delta=sales_per_change,
    )

    # profit_per_change = grp_year_profit.iloc[-1]
    col2.metric(
        label="Bénéfice",
        value="$" + millify(total_profit, precision=2),
        delta=profit_per_change,
    )

    # order_count_per_change = grp_year_orders.iloc[-1]
    col3.metric(label="commandes", value=total_orders, delta=order_count_per_change)

    style_metric_cards(border_left_color="#DBF227")


# Tracer le graphique du groupe 1
with dash_3:

    col1, col2 = st.columns(2)
    top_product_sales = df.groupby("Product Name")["Sales"].sum()
    top_product_sales = top_product_sales.nlargest(10)
    top_product_sales = pd.DataFrame(top_product_sales).reset_index()

    top_product_profit = df.groupby("Product Name")["Profit"].sum()
    top_product_profit = top_product_profit.nlargest(10)
    top_product_profit = pd.DataFrame(top_product_profit).reset_index()

    with col1:
        chart = (
            alt.Chart(top_product_sales)
            .mark_bar(opacity=0.9, color="#97C951")
            .encode(
                x=alt.X("sum(Sales):Q", axis=alt.Axis(title=None)),
                y=alt.Y("Product Name:N", sort="-x", axis=alt.Axis(title=None)),
            )
        )
        chart = chart.properties(title="Top 10 des meilleures ventes")

        st.altair_chart(chart, use_container_width=True)

    with col2:
        chart = (
            alt.Chart(top_product_profit)
            .mark_bar(opacity=0.9, color="#97C951")
            .encode(
                x=alt.X("sum(Profit):Q", axis=alt.Axis(title=None)),
                y=alt.Y("Product Name:N", sort="-x", axis=alt.Axis(title=None)),
            )
        )
        chart = chart.properties(title="Top 10 des produits les plus rentables")

        st.altair_chart(chart, use_container_width=True)


# dash 4 section
with dash_4:

    col1, spacer, col2 = st.columns([1, 0.2, 2])

    with col1:
        value = int(np.round(df["days to ship"].mean()))  # Example value

        fig = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=value,
                title={"text": "Délai moyen d'expédition"},
                gauge={
                    "axis": {
                        "range": [df["days to ship"].min(), df["days to ship"].max()]
                    },
                    "bar": {"color": "#005C53"},
                },
            )
        )

        fig.update_layout(height=370)

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Création d'une colonne "Discount %" pour plus de lisibilité
        df["Discount_pct"] = df["Discount"] * 100

        # Scatter plot : Profit vs Discount
        fig = px.scatter(
            df,
            x="Discount_pct",
            y="Profit",
            size="Sales",  # taille des points selon les ventes
            color="Category",  # couleur par catégorie
            hover_data=["Sales", "Profit", "Category", "Discount_pct"],
            labels={"Discount_pct": "Réduction (%)", "Profit": "Bénéfice ($)"},
        )

        # Ajout d'une ligne de tendance pour mieux visualiser l'effet des discounts
        fig.update_traces(
            marker=dict(opacity=0.7, line=dict(width=1, color="DarkSlateGrey"))
        )

        # Mise en forme du layout pour titres et axes
        fig.update_layout(
            title=dict(
                text="Impact des remises sur la marge",
                x=0.5,  # centrer le titre
                xanchor="center",
                font=dict(size=18),
            ),
            xaxis=dict(
                title="Réduction (%)", title_font=dict(size=14), tickfont=dict(size=12)
            ),
            yaxis=dict(
                title="Bénéfice ($)", title_font=dict(size=14), tickfont=dict(size=12)
            ),
            legend_title_text="Catégorie",
            legend=dict(font=dict(size=12)),
            height=450,
        )

        st.plotly_chart(fig, use_container_width=True)
