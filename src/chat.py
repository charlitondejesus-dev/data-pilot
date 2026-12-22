"""Orquestra histórico, seleção de ferramenta e explicação final do modelo."""

from __future__ import annotations

import json
import pandas as pd
from llm_client import get_client, get_model
from tools import TOOL_SPECS, execute_tool
from formatting import format_tool_evidence

DEFAULT_MAX_TOOL_ROUNDS = 4
MAX_COMPLETION_TOKENS = 1024


class IncompleteModelResponseError(RuntimeError):
    """O modelo atingiu o limite de saída antes de concluir uma mensagem."""

SYSTEM_PROMPT = """Você é um assistente de análise de vendas. Responda em português do Brasil.
Use somente os resultados devolvidos pelas ferramentas como fatos. Apresente na resposta
os valores numéricos exatos recebidos, preservando quantidades, moeda, percentuais,
períodos e nomes dos meses. Quando o resultado incluir `apresentacao_pt_BR`, copie esses
valores formatados exatamente como estão, inclusive posição de R$, vírgula decimal e
percentual. Não estime, recalcule, arredonde de outra forma nem invente
valores, métricas, períodos ou comparações. Não use marcadores, espaços reservados ou
expressões genéricas no lugar dos valores disponíveis. Se os resultados não responderem
à pergunta, diga claramente que os dados disponíveis não permitem responder. Explique
os resultados de forma breve e clara; a aplicação também exibirá os dados Python
estruturados para conferência."""


def ask_data(question: str, df: pd.DataFrame, history: list[dict] | None = None,
             client=None, model: str | None = None,
             max_tool_rounds: int | None = None) -> tuple[str, list[dict]]:
    """Executa chamadas encadeadas limitadas e exige uma resposta final do modelo."""
    client = client or get_client()
    model = model or get_model()
    max_tool_rounds = DEFAULT_MAX_TOOL_ROUNDS if max_tool_rounds is None else max_tool_rounds
    if isinstance(max_tool_rounds, bool) or not isinstance(max_tool_rounds, int) or not 1 <= max_tool_rounds <= 8:
        raise ValueError("max_tool_rounds precisa ser um inteiro entre 1 e 8.")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend((history or [])[-12:])
    messages.append({"role": "user", "content": question})
    evidence: list[dict] = []
    total_tool_calls = 0
    max_tool_calls = 16

    # Uma rodada pode retornar várias ferramentas; a quantidade total também é limitada.
    for _ in range(max_tool_rounds):
        response = client.chat.completions.create(model=model, messages=messages,
                                                   tools=TOOL_SPECS, tool_choice="auto",
                                                   max_completion_tokens=MAX_COMPLETION_TOKENS)
        choice = response.choices[0]
        if getattr(choice, "finish_reason", None) == "length":
            raise IncompleteModelResponseError(
                "O modelo encerrou a resposta antes de concluí-la (limite de saída atingido)."
            )
        message = choice.message
        if not message.tool_calls:
            if not evidence:
                raise RuntimeError("O modelo não consultou uma ferramenta; não é possível responder com números confiáveis.")
            return message.content or "As ferramentas foram consultadas, mas o modelo não produziu uma explicação.", evidence

        if total_tool_calls + len(message.tool_calls) > max_tool_calls:
            raise RuntimeError(f"A consulta excedeu o limite seguro de {max_tool_calls} execuções de ferramentas.")
        # Keep every provider message field (including Groq's optional reasoning
        # metadata) with the tool-call IDs so the next request can continue it.
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            result = execute_tool(call.function.name, call.function.arguments, df)
            evidence.append({"ferramenta": call.function.name, "resultado": result})
            total_tool_calls += 1
            formatted_result = format_tool_evidence([{
                "ferramenta": call.function.name,
                "resultado": result,
            }])[0]["resultado"]
            tool_payload = {
                "valores_calculados": result,
                "apresentacao_pt_BR": formatted_result,
            }
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(tool_payload, ensure_ascii=False, default=str)})

    # Depois do último lote permitido, ainda fazemos uma chamada sem ferramentas
    # para dar ao modelo a oportunidade de explicar a evidência já calculada.
    final_response = client.chat.completions.create(model=model, messages=messages,
                                                     tools=TOOL_SPECS, tool_choice="none",
                                                     max_completion_tokens=MAX_COMPLETION_TOKENS)
    final_choice = final_response.choices[0]
    if getattr(final_choice, "finish_reason", None) == "length":
        raise IncompleteModelResponseError(
            "O modelo encerrou a resposta antes de concluí-la (limite de saída atingido)."
        )
    final_message = final_choice.message
    if final_message.tool_calls:
        raise RuntimeError("O modelo tentou chamar outra ferramenta após atingir o limite configurado.")
    if not evidence:
        raise RuntimeError("Nenhuma ferramenta foi executada; não há resultados para explicar.")
    content = final_message.content or "As ferramentas foram executadas, mas o modelo não produziu uma explicação."
    return content, evidence
