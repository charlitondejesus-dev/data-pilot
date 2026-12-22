from formatting import (format_brl, format_integer_br, format_percent_br,
                        format_tool_evidence)


def test_brazilian_currency_integer_and_percentage_formatting():
    assert format_brl(326954.25) == "R$ 326.954,25"
    assert format_brl(0) == "R$ 0,00"
    assert format_integer_br(1234567) == "1.234.567"
    assert format_percent_br(25.78) == "25,78%"


def test_tool_evidence_is_localized_without_mutating_calculated_result():
    evidence = [{"ferramenta": "sales_summary", "resultado": {
        "receita_total": 326954.25, "pedidos_concluidos": 167,
        "taxa_cancelamento_percentual": 25.78,
    }}]
    formatted = format_tool_evidence(evidence)
    assert formatted[0]["resultado"]["receita_total"] == "R$ 326.954,25"
    assert formatted[0]["resultado"]["taxa_cancelamento_percentual"] == "25,78%"
    assert evidence[0]["resultado"]["receita_total"] == 326954.25


def test_monthly_and_cancel_rate_tool_values_are_localized():
    evidence = [
        {"ferramenta": "monthly_revenue", "resultado": {
            "receita_por_mes": [{"mes": "2025-01", "receita": 1234.5}]}},
        {"ferramenta": "cancellation_rate", "resultado": {
            "taxa_cancelamento_percentual": 25.78}},
    ]
    formatted = format_tool_evidence(evidence)
    assert formatted[0]["resultado"]["receita_por_mes"] == [
        {"mes": "2025-01", "receita": "R$ 1.234,50"}]
    assert formatted[1]["resultado"]["taxa_cancelamento_percentual"] == "25,78%"
