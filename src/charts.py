"""Gráficos Plotly usados pelo dashboard."""

import plotly.express as px
import pandas as pd


def monthly_revenue_figure(monthly: pd.DataFrame):
    """Cria figura de receita mensal; aceita a tabela produzida por metrics."""
    fig = px.bar(monthly, x="mes", y="receita", title="Receita por mês",
                 labels={"mes": "Mês", "receita": "Receita (R$)"}, text_auto=".2s")
    fig.update_layout(xaxis_title="Mês", yaxis_title="Receita (R$)", separators=",.",
                      hovermode="x unified", margin=dict(l=15, r=15, t=55, b=15))
    fig.update_traces(hovertemplate="%{x}<br>R$ %{y:,.2f}<extra></extra>")
    return fig
