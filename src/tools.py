"""Catálogo de ferramentas que o modelo pode solicitar ao código Python."""

from __future__ import annotations

import json
import pandas as pd
from metrics import cancellation_rate, monthly_revenue, sales_summary

TOOL_SPECS = [
    {"type": "function", "function": {"name": "sales_summary",
     "description": "Retorna indicadores consolidados das vendas: receita, pedidos concluídos, ticket médio, unidades e clientes únicos. Use para perguntas gerais sobre o desempenho de vendas.",
     "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "monthly_revenue",
     "description": "Retorna a receita calculada de pedidos concluídos agrupada por mês. Use para perguntas sobre evolução, comparação ou tendência mensal.",
     "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "cancellation_rate",
     "description": "Retorna a taxa percentual de pedidos cancelados sobre o total de pedidos. Use para perguntas sobre cancelamentos.",
     "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "revenue_per_customer",
     "description": "Retorna a receita média por cliente único com pedidos concluídos. Use para perguntas sobre quanto cada cliente gerou em média.",
     "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}}},
]


def execute_tool(name: str, arguments: str | dict, df: pd.DataFrame) -> dict:
    """Executa somente ferramentas registradas; nunca avalia código do modelo."""
    if isinstance(arguments, str):
        try:
            args = json.loads(arguments or "{}")
        except json.JSONDecodeError as exc:
            raise ValueError("Argumentos da ferramenta não formam JSON válido.") from exc
    else:
        args = arguments
    if not isinstance(args, dict) or args:
        raise ValueError("Esta ferramenta não aceita parâmetros; argumentos precisam ser um objeto vazio.")
    if name == "sales_summary":
        return sales_summary(df)
    if name == "monthly_revenue":
        return {"receita_por_mes": monthly_revenue(df).to_dict(orient="records")}
    if name == "cancellation_rate":
        return {"taxa_cancelamento_percentual": round(cancellation_rate(df), 2)}
    if name == "revenue_per_customer":
        summary = sales_summary(df)
        return {"receita_media_por_cliente": summary["receita_media_por_cliente"],
                "clientes_unicos": summary["clientes_unicos"],
                "receita_total": summary["receita_total"]}
    raise ValueError(f"Ferramenta desconhecida: {name}")
