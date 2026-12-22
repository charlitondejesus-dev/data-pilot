import json
from types import SimpleNamespace
import pandas as pd
import pytest

from chat import IncompleteModelResponseError, ask_data
import llm_client
from llm_client import describe_provider_error, get_client, get_model


def tool_call(call_id, name, arguments="{}"):
    return SimpleNamespace(id=call_id, function=SimpleNamespace(name=name, arguments=arguments))


def tool_message(*calls, reasoning=None):
    serialized = [{"id": call.id, "type": "function", "function":
                   {"name": call.function.name, "arguments": call.function.arguments}} for call in calls]
    message = {"role": "assistant", "content": None, "tool_calls": serialized}
    if reasoning is not None:
        message["reasoning"] = reasoning
    return SimpleNamespace(tool_calls=list(calls), model_dump=lambda **kwargs:
                           message.copy())


def final_message(content="Receita R$ 10,00 no ano de 2025.", finish_reason=None):
    return SimpleNamespace(tool_calls=None, content=content, finish_reason=finish_reason)


class FakeClient:
    """Resposta controlada para validar o ciclo sem chamar uma API externa."""
    def __init__(self, responses=None):
        if responses is None:
            responses = [tool_message(tool_call("call_1", "sales_summary")), final_message()]
        self.responses = iter(responses)
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        message = next(self.responses)
        return SimpleNamespace(choices=[SimpleNamespace(
            message=message, finish_reason=getattr(message, "finish_reason", None)
        )])


def test_chat_preserves_exact_numeric_values_from_final_model_response():
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    client = FakeClient([
        tool_message(tool_call("call_summary", "sales_summary")),
        final_message("A receita total foi R$ 10,00, com 1 pedido em janeiro de 2025.")
    ])
    answer, evidence = ask_data("Qual a receita?", df, client=client, model="test-model")
    assert evidence[0]["resultado"]["receita_total"] == 10.0
    assert "R$ 10,00" in answer
    assert "1 pedido" in answer
    assert "janeiro de 2025" in answer
    assert "[valor exibido" not in answer
    assert len(client.calls) == 2
    assert all(call["max_completion_tokens"] == 1024 for call in client.calls)


def test_monthly_tool_result_is_serialized_and_returned_with_matching_tool_call_id():
    df = pd.DataFrame([
        {"pedido_id": "A", "status": "concluido", "receita": 19.5,
         "quantidade": 1, "cliente": "Ana", "mes": "2025-01"},
        {"pedido_id": "B", "status": "concluido", "receita": 20.25,
         "quantidade": 1, "cliente": "Bia", "mes": "2025-02"},
    ])
    client = FakeClient([
        tool_message(tool_call("call_monthly", "monthly_revenue")),
        final_message("Janeiro de 2025 teve R$ 19,50 e fevereiro teve R$ 20,25.")
    ])
    answer, evidence = ask_data("Como foi por mês?", df, client=client, model="test-model")
    continuation = client.calls[1]["messages"]
    assert continuation[-1]["role"] == "tool"
    assert continuation[-1]["tool_call_id"] == "call_monthly"
    payload = json.loads(continuation[-1]["content"])
    assert payload["valores_calculados"]["receita_por_mes"][0] == {"mes": "2025-01", "receita": 19.5}
    assert payload["apresentacao_pt_BR"]["receita_por_mes"][0] == {"mes": "2025-01", "receita": "R$ 19,50"}
    assert [row["receita"] for row in evidence[0]["resultado"]["receita_por_mes"]] == [19.5, 20.25]
    assert "R$ 19,50" in answer and "R$ 20,25" in answer


def test_unicode_portuguese_response_is_preserved():
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    response = "A receita foi R$ 10,00; desempenho estável e ótimo para análise."
    answer, _ = ask_data("Qual a receita?", df, client=FakeClient([
        tool_message(tool_call("call_1", "sales_summary")), final_message(response)
    ]), model="test-model")
    assert answer == response


def test_truncated_model_response_is_reported_and_not_returned_as_complete():
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    client = FakeClient([
        tool_message(tool_call("call_1", "sales_summary")),
        final_message("Resposta pela metade", finish_reason="length"),
    ])
    with pytest.raises(IncompleteModelResponseError, match="limite de saída atingido"):
        ask_data("Qual a receita?", df, client=client, model="test-model")
    assert len(client.calls) == 2
    assert all(call["max_completion_tokens"] == 1024 for call in client.calls)


def test_missing_groq_key_gives_clear_message_and_ignores_legacy_keys(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("OPENAI_API_KEY", "legacy")
    monkeypatch.setenv("OPENROUTER_API_KEY", "legacy")
    with pytest.raises(RuntimeError, match="GROQ_API_KEY no arquivo .env local"):
        get_client()


def test_groq_client_uses_official_endpoint_and_environment_key_without_retries(monkeypatch):
    captured = {}
    monkeypatch.setenv("GROQ_API_KEY", "test-secret-not-output")
    monkeypatch.setattr(llm_client, "OpenAI", lambda **kwargs: captured.update(kwargs) or "client")
    assert get_client() == "client"
    assert captured == {
        "api_key": "test-secret-not-output",
        "base_url": "https://api.groq.com/openai/v1",
        "timeout": 30.0,
        "max_retries": 0,
    }


def test_groq_model_default_and_paid_or_unknown_model_are_bounded(monkeypatch):
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    assert get_model() == "openai/gpt-oss-20b"
    monkeypatch.setenv("GROQ_MODEL", "another-model")
    with pytest.raises(ValueError, match="GROQ_MODEL deve ser openai/gpt-oss-20b"):
        get_model()


def test_chained_tools_are_executed_then_final_call_is_forced():
    client = FakeClient([
        tool_message(tool_call("call_1", "sales_summary")),
        tool_message(tool_call("call_2", "cancellation_rate")),
        final_message("Os indicadores estão disponíveis nos resultados calculados."),
    ])
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    answer, evidence = ask_data("Resuma vendas e cancelamentos", df, client=client,
                                model="test-model", max_tool_rounds=2)
    assert [entry["ferramenta"] for entry in evidence] == ["sales_summary", "cancellation_rate"]
    assert len(client.calls) == 3
    assert [call["tool_choice"] for call in client.calls] == ["auto", "auto", "none"]
    assert all(call["max_completion_tokens"] == 1024 for call in client.calls)
    assert "Os indicadores" in answer


def test_max_tool_rounds_is_validated_and_configurable():
    client = FakeClient([tool_message(tool_call("call_1", "sales_summary")),
                         final_message("Consulta concluída.")])
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    answer, evidence = ask_data("Resumo", df, client=client, model="test-model", max_tool_rounds=1)
    assert evidence and "Consulta concluída" in answer
    assert client.calls[-1]["tool_choice"] == "none"
    with pytest.raises(ValueError, match="entre 1 e 8"):
        ask_data("Resumo", df, client=FakeClient([]), model="test-model", max_tool_rounds=9)


def test_chat_rejects_tool_batch_over_execution_cap():
    many_calls = [tool_call(f"call_{index}", "sales_summary") for index in range(17)]
    client = FakeClient([tool_message(*many_calls)])
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    with pytest.raises(RuntimeError, match="limite seguro de 16"):
        ask_data("Resumo", df, client=client, model="test-model", max_tool_rounds=1)


def test_tool_calls_are_executed_sequentially_and_provider_message_fields_are_preserved():
    first = tool_message(tool_call("call_sales", "sales_summary"),
                         tool_call("call_cancel", "cancellation_rate"),
                         reasoning="provider metadata")
    client = FakeClient([first, final_message("Usei os cálculos disponíveis.")])
    df = pd.DataFrame([{"pedido_id": "A", "status": "concluido", "receita": 10.0,
                        "quantidade": 1, "cliente": "Ana", "mes": "2025-01"}])
    answer, evidence = ask_data("Resumo", df, client=client, model="test-model", max_tool_rounds=1)
    assert [item["ferramenta"] for item in evidence] == ["sales_summary", "cancellation_rate"]
    continuation = client.calls[-1]["messages"]
    assistant_call = continuation[2]
    assert assistant_call["reasoning"] == "provider metadata"
    assert [item["tool_call_id"] for item in continuation[3:]] == ["call_sales", "call_cancel"]
    assert "cálculos disponíveis" in answer


@pytest.mark.parametrize(("exception_name", "status_code", "expected"), [
    ("AuthenticationError", 401, "autenticação no GroqCloud falhou"),
    ("APIStatusError", 403, "autenticação no GroqCloud falhou"),
    ("RateLimitError", 429, "limite gratuito"),
    ("APITimeoutError", None, "demorou para responder"),
    ("APIConnectionError", None, "Não foi possível conectar"),
    ("APIStatusError", 503, "temporariamente indisponível"),
    ("APIStatusError", 404, "modelo não está disponível"),
    ("APIStatusError", 413, "excedeu o limite de tamanho ou tokens"),
    ("APIStatusError", 400, "rejeitou o formato da solicitação"),
    ("UnexpectedError", None, "A consulta não foi concluída"),
])
def test_provider_errors_are_safe_and_user_friendly(exception_name, status_code, expected):
    error_type = type(exception_name, (Exception,), {})
    error = error_type("credential-like detail must not be surfaced")
    if status_code is not None:
        error.status_code = status_code
    message = describe_provider_error(error)
    assert expected in message
    assert "credential-like" not in message


def test_incomplete_response_error_is_explained_without_retry():
    error = IncompleteModelResponseError("implementation detail")
    message = describe_provider_error(error)
    assert "resposta antes de concluí-la" in message
    assert "não repetirá" in message
    assert "implementation detail" not in message
