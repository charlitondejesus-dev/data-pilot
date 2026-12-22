from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from data_processor import clean_sales
from metrics import cancellation_rate, completed_order_count, total_revenue, units_sold, unique_customers
from charts import monthly_revenue_figure


def test_synthetic_dataset_has_documented_shape_and_balanced_statuses():
    source = pd.read_csv(ROOT / "data" / "sales.csv")
    cleaned = clean_sales(source)
    assert len(cleaned) == 225
    assert completed_order_count(cleaned) == 167
    assert int((cleaned["status"] == "cancelado").sum()) == 58
    assert units_sold(cleaned) == 480
    assert unique_customers(cleaned) == 76
    assert round(total_revenue(cleaned), 2) == 326_954.25
    assert round(cancellation_rate(cleaned), 2) == 25.78
    monthly = cleaned.loc[cleaned["status"] == "concluido"].groupby("mes")["receita"].sum()
    assert monthly.idxmax() == "2025-09"
    assert monthly.idxmin() == "2025-04"


def test_plotly_monthly_figure_has_data_and_expected_axes():
    monthly = pd.DataFrame({"mes": ["2025-01", "2025-02"], "receita": [100.0, 200.0]})
    figure = monthly_revenue_figure(monthly)
    assert list(figure.data[0].x) == monthly["mes"].tolist()
    assert list(figure.data[0].y) == monthly["receita"].tolist()
    assert figure.layout.xaxis.title.text == "Mês"
    assert figure.layout.separators == ",."
