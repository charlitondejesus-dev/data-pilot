"""Formatação brasileira separada dos valores numéricos calculados."""

from __future__ import annotations


def format_number_br(value: int | float, decimals: int = 0) -> str:
    """Formata milhares com ponto e parte decimal com vírgula."""
    pattern = f",.{decimals}f" if decimals else ",.0f"
    return format(value, pattern).replace(",", "\0").replace(".", ",").replace("\0", ".")


def format_brl(value: int | float) -> str:
    return f"R$ {format_number_br(value, 2)}"


def format_percent_br(value: int | float) -> str:
    return f"{format_number_br(value, 2)}%"


def format_integer_br(value: int | float) -> str:
    return format_number_br(int(value))


def format_tool_evidence(evidence: list[dict]) -> list[dict]:
    """Formata a cópia exibida no chat; não altera os números da evidência Python."""
    currency_keys = {"receita_total", "ticket_medio", "receita_media_por_cliente", "receita"}
    count_keys = {"pedidos_concluidos", "unidades_vendidas", "clientes_unicos", "meses_com_vendas"}
    formatted = []
    for item in evidence:
        result = item.get("resultado", {})
        display = {}
        for key, value in result.items():
            if key == "taxa_cancelamento_percentual":
                display[key] = format_percent_br(value)
            elif key == "receita_por_mes":
                display[key] = [{"mes": row["mes"], "receita": format_brl(row["receita"])} for row in value]
            elif key in currency_keys:
                display[key] = format_brl(value)
            elif key in count_keys:
                display[key] = format_integer_br(value)
            else:
                display[key] = value
        formatted.append({"ferramenta": item.get("ferramenta"), "resultado": display})
    return formatted
