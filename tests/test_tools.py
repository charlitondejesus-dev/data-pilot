import pandas as pd
import pytest

from tools import execute_tool


def test_tool_calls_python_summary():
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    result = execute_tool("sales_summary", "{}", df)
    assert result["receita_total"] == 10.0
    assert result["pedidos_concluidos"] == 1


def test_tool_rejects_unknown_name_and_arguments():
    df = pd.DataFrame(columns=["pedido_id", "status", "receita", "quantidade", "cliente", "mes"])
    with pytest.raises(ValueError, match="Ferramenta desconhecida"):
        execute_tool("execute_anything", "{}", df)
    with pytest.raises(ValueError, match="não aceita parâmetros"):
        execute_tool("sales_summary", '{"x": 1}', df)


def test_monthly_tool_returns_records():
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    result = execute_tool("monthly_revenue", {}, df)
    assert result["receita_por_mes"] == [{"mes": "2025-01", "receita": 10.0}]


def test_revenue_per_customer_tool_returns_python_values():
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 100.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"},
                       {"pedido_id": "B", "status": "concluido", "receita": 50.0,
                        "quantidade": 1, "cliente": "Bia", "mes": "2025-01"}])
    assert execute_tool("revenue_per_customer", {}, df)["receita_media_por_cliente"] == 75.0
