import pandas as pd
import pytest

from metrics import (average_ticket, cancellation_rate, completed_order_count,
                     filter_by_category,
                     monthly_revenue, revenue_per_customer, total_revenue,
                     unique_customers, units_sold)


@pytest.fixture
def sales():
    return pd.DataFrame([
        {"pedido_id": "A", "data": pd.Timestamp("2025-01-01"), "produto": "X", "categoria": "Casa", "cliente": "Ana", "cidade": "Santos", "canal": "Online", "quantidade": 2, "preco_unitario": 10.0, "status": "concluido", "mes": "2025-01", "receita": 20.0},
        {"pedido_id": "B", "data": pd.Timestamp("2025-02-01"), "produto": "Y", "categoria": "Casa", "cliente": "Bia", "cidade": "Santos", "canal": "Loja", "quantidade": 1, "preco_unitario": 30.0, "status": "concluido", "mes": "2025-02", "receita": 30.0},
        {"pedido_id": "C", "data": pd.Timestamp("2025-02-02"), "produto": "Z", "categoria": "Casa", "cliente": "Ana", "cidade": "Santos", "canal": "Online", "quantidade": 1, "preco_unitario": 99.0, "status": "cancelado", "mes": "2025-02", "receita": 99.0},
    ])


def test_completed_metrics_exclude_canceled_rows(sales):
    assert total_revenue(sales) == 50.0
    assert completed_order_count(sales) == 2
    assert average_ticket(sales) == 25.0
    assert units_sold(sales) == 3
    assert unique_customers(sales) == 2
    assert revenue_per_customer(sales) == 25.0


def test_cancellation_rate_uses_all_distinct_orders(sales):
    assert cancellation_rate(sales) == pytest.approx(100 / 3)


def test_monthly_revenue_is_completed_only_and_sorted(sales):
    assert monthly_revenue(sales).to_dict("records") == [
        {"mes": "2025-01", "receita": 20.0}, {"mes": "2025-02", "receita": 30.0}
    ]


def test_empty_dataframe_metrics_are_safe():
    empty = pd.DataFrame(columns=["pedido_id", "status", "receita", "quantidade", "cliente", "mes"])
    assert total_revenue(empty) == 0
    assert average_ticket(empty) == 0
    assert cancellation_rate(empty) == 0
    assert monthly_revenue(empty).empty


def test_category_filter_is_shared_and_does_not_mutate_source(sales):
    original_length = len(sales)
    category = sales.assign(categoria=["Casa", "Eletrônicos", "Casa"])
    filtered = filter_by_category(category, "Casa")
    assert len(filtered) == 2
    assert len(filter_by_category(category, "Todas")) == 3
    assert len(category) == original_length
