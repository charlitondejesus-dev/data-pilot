from pathlib import Path
import json
import chat

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "src" / "app.py"


def test_dashboard_runs_without_api_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
    assert not app.exception
    assert len(app.metric) == 4
    assert app.metric[0].value == "R$ 326.954,25"
    assert len(app.get("plotly_chart")) == 1


def test_chat_shows_pending_configuration_and_disables_only_input(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
    app.radio[0].set_value("Converse com seus dados").run()
    assert not app.exception
    assert any("Configuração pendente" in item.value for item in app.info)
    assert len(app.chat_input) == 1
    assert app.chat_input[0].disabled


def test_chat_reports_groq_model_when_key_is_configured(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-20b")
    app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
    app.radio[0].set_value("Converse com seus dados").run()
    assert not app.exception
    assert any("GroqCloud configurado" in item.value for item in app.caption)
    assert any("openai/gpt-oss-20b" in item.value for item in app.caption)
    assert not app.chat_input[0].disabled


def test_chat_ui_renders_numeric_model_response_and_formatted_python_evidence(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setattr(chat, "ask_data", lambda *args, **kwargs: (
        "A receita total foi R$ 326.954,25 e a taxa de cancelamento foi 25,78%.",
        [{"ferramenta": "sales_summary", "resultado": {
            "receita_total": 326954.25,
            "taxa_cancelamento_percentual": 25.78,
        }}],
    ))
    app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
    app.radio[0].set_value("Converse com seus dados").run()
    app.chat_input[0].set_value("Qual a receita e o cancelamento?").run()

    assert not app.exception
    markdown = [item.value for item in app.markdown]
    assert any("R$ 326.954,25" in value and "25,78%" in value for value in markdown)
    assert any("Resultados calculados pelo Python" in value for value in markdown)
    assert not any("[valor exibido nos resultados calculados]" in value for value in markdown)
    displayed_evidence = app.json[0].value
    if isinstance(displayed_evidence, str):
        displayed_evidence = json.loads(displayed_evidence)
    assert displayed_evidence[0]["resultado"] == {
        "receita_total": "R$ 326.954,25",
        "taxa_cancelamento_percentual": "25,78%",
    }
