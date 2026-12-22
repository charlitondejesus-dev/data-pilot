import pandas as pd
import pytest

from data_processor import clean_sales, save_clean_sales, read_clean_sales


def fixture_rows():
    return pd.DataFrame([
        {"pedido_id": "A1", "data": "2025-01-02", "produto": "Caneca", "categoria": "Casa", "cliente": "Ana", "cidade": "Santos", "canal": "Online", "quantidade": 2, "preco_unitario": 10.5, "status": "Concluído"},
        {"pedido_id": "B2", "data": "2025-01-03", "produto": "Livro", "categoria": "Livros", "cliente": "Bia", "cidade": "Santos", "canal": "Loja", "quantidade": 1, "preco_unitario": 20, "status": "CANCELADO"},
    ])


def test_clean_normalizes_status_calculates_revenue_and_month():
    result = clean_sales(fixture_rows())
    assert result["status"].tolist() == ["concluido", "cancelado"]
    assert result["receita"].tolist() == [21.0, 20.0]
    assert result["mes"].tolist() == ["2025-01", "2025-01"]


def test_clean_drops_only_exact_duplicate_rows():
    raw = pd.concat([fixture_rows(), fixture_rows().iloc[[0]]], ignore_index=True)
    assert len(clean_sales(raw)) == 2


def test_clean_rejects_unknown_status():
    raw = fixture_rows()
    raw.loc[0, "status"] = "em análise"
    with pytest.raises(ValueError, match="Status não reconhecidos"):
        clean_sales(raw)


@pytest.mark.parametrize("bad_date", [None, ""])
def test_clean_rejects_missing_or_invalid_date(bad_date):
    raw = fixture_rows()
    raw.loc[0, "data"] = bad_date
    with pytest.raises(ValueError, match="datas vazias ou inválidas"):
        clean_sales(raw)


@pytest.mark.parametrize("column", ["pedido_id", "produto", "categoria", "cliente", "cidade", "canal", "status"])
def test_clean_rejects_empty_essential_text_fields(column):
    raw = fixture_rows()
    raw.loc[0, column] = "  "
    with pytest.raises(ValueError, match="Campos essenciais vazios"):
        clean_sales(raw)


@pytest.mark.parametrize("quantity", [-1, 0, 1.5, "não numérica", float("inf")])
def test_clean_rejects_invalid_quantity(quantity):
    raw = fixture_rows()
    raw["quantidade"] = raw["quantidade"].astype(object)
    raw.loc[0, "quantidade"] = quantity
    with pytest.raises(ValueError):
        clean_sales(raw)


@pytest.mark.parametrize("price", [-0.01, float("inf"), "inválido"])
def test_clean_rejects_negative_or_nonfinite_price(price):
    raw = fixture_rows()
    raw["preco_unitario"] = raw["preco_unitario"].astype(object)
    raw.loc[0, "preco_unitario"] = price
    with pytest.raises(ValueError):
        clean_sales(raw)


def test_clean_rejects_status_conflict_inside_same_order_without_mutating_input():
    raw = fixture_rows()
    raw.loc[1, "pedido_id"] = "A1"
    before = raw.copy(deep=True)
    with pytest.raises(ValueError, match="status"):
        clean_sales(raw)
    pd.testing.assert_frame_equal(raw, before)


def test_clean_rejects_inconsistent_order_customer():
    raw = fixture_rows()
    raw.loc[1, "pedido_id"] = "A1"
    raw.loc[1, "status"] = "concluído"
    with pytest.raises(ValueError, match="cliente"):
        clean_sales(raw)


def test_clean_csv_round_trip_uses_semicolon_and_decimal_comma(tmp_path):
    cleaned = clean_sales(fixture_rows())
    target = tmp_path / "clean.csv"
    save_clean_sales(cleaned, target)
    assert ";" in target.read_text(encoding="utf-8").splitlines()[0]
    reread = read_clean_sales(target)
    assert reread["receita"].tolist() == [21.0, 20.0]
