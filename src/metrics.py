"""Métricas de negócio calculadas exclusivamente em Python/pandas."""

from __future__ import annotations

import pandas as pd
from data_processor import COMPLETED_STATUS, CANCELED_STATUS


def filter_by_category(df: pd.DataFrame, category: str | None) -> pd.DataFrame:
    """Aplica o filtro partilhado entre dashboard e chat; None significa todas."""
    if category in (None, "Todas"):
        return df.copy()
    return df.loc[df["categoria"] == category].copy()


def completed_orders(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna as linhas concluídas; filtros da interface são aplicados antes."""
    return df.loc[df["status"] == COMPLETED_STATUS].copy()


def total_revenue(df: pd.DataFrame) -> float:
    return float(completed_orders(df)["receita"].sum())


def completed_order_count(df: pd.DataFrame) -> int:
    return int(completed_orders(df)["pedido_id"].nunique())


def average_ticket(df: pd.DataFrame) -> float:
    count = completed_order_count(df)
    return total_revenue(df) / count if count else 0.0


def units_sold(df: pd.DataFrame) -> int:
    return int(completed_orders(df)["quantidade"].sum())


def unique_customers(df: pd.DataFrame) -> int:
    return int(completed_orders(df)["cliente"].nunique())


def cancellation_rate(df: pd.DataFrame) -> float:
    """Cancelados / pedidos distintos totais. Cancelamento requer a base total."""
    total = int(df["pedido_id"].nunique())
    canceled = int(df.loc[df["status"] == CANCELED_STATUS, "pedido_id"].nunique())
    return canceled / total * 100 if total else 0.0


def monthly_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Receita concluída agrupada por mês, sem depender da ordem de entrada."""
    done = completed_orders(df)
    if done.empty:
        return pd.DataFrame({"mes": pd.Series(dtype="str"), "receita": pd.Series(dtype="float")})
    return (done.groupby("mes", as_index=False)["receita"].sum()
            .sort_values("mes", kind="stable").reset_index(drop=True))


def revenue_per_customer(df: pd.DataFrame) -> float:
    """Melhoria: receita concluída média por cliente concluído único."""
    customers = unique_customers(df)
    return total_revenue(df) / customers if customers else 0.0


def sales_summary(df: pd.DataFrame) -> dict[str, int | float]:
    """Retorna os principais indicadores para dashboard e ferramenta do chat."""
    monthly = monthly_revenue(df)
    return {
        "receita_total": round(total_revenue(df), 2),
        "pedidos_concluidos": completed_order_count(df),
        "ticket_medio": round(average_ticket(df), 2),
        "unidades_vendidas": units_sold(df),
        "clientes_unicos": unique_customers(df),
        "taxa_cancelamento_percentual": round(cancellation_rate(df), 2),
        "receita_media_por_cliente": round(revenue_per_customer(df), 2),
        "meses_com_vendas": int(len(monthly)),
    }
