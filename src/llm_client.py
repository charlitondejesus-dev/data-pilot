"""Cliente GroqCloud compatível com o SDK OpenAI, sem credenciais embutidas."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from openai import OpenAI

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_DEFAULT_MODEL = "openai/gpt-oss-20b"


def get_client() -> OpenAI:
    """Cria o cliente apenas quando o chat é usado; não tenta outro provedor."""
    load_dotenv()
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        raise RuntimeError("Configuração pendente: preencha GROQ_API_KEY no arquivo .env local para ativar o chat.")
    # Desabilita retries implícitos para evitar chamadas repetidas sem controle.
    return OpenAI(api_key=key, base_url=GROQ_BASE_URL, timeout=30.0, max_retries=0)


def is_groq_configured() -> bool:
    """Retorna somente o estado da configuração; nunca revela a credencial."""
    load_dotenv()
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def get_model() -> str:
    """Aceita apenas o modelo gratuito aprovado para impedir mudança tarifada."""
    load_dotenv()
    configured = os.getenv("GROQ_MODEL", GROQ_DEFAULT_MODEL).strip()
    if not configured:
        return GROQ_DEFAULT_MODEL
    if configured != GROQ_DEFAULT_MODEL:
        raise ValueError(f"GROQ_MODEL deve ser {GROQ_DEFAULT_MODEL}; outros modelos não estão habilitados neste projeto.")
    return configured


def describe_provider_error(exc: Exception) -> str:
    """Converte falhas conhecidas em mensagens seguras, sem revelar detalhes da chave."""
    error_name = type(exc).__name__
    if error_name == "IncompleteModelResponseError":
        return "O modelo encerrou a resposta antes de concluí-la. Tente uma pergunta mais curta; a aplicação não repetirá a chamada automaticamente."
    status_code = getattr(exc, "status_code", None)
    if error_name == "AuthenticationError" or status_code in (401, 403):
        return "A autenticação no GroqCloud falhou. Confira GROQ_API_KEY no .env local."
    if error_name == "RateLimitError" or status_code == 429:
        return "O limite gratuito de requisições ou tokens do GroqCloud foi atingido. Aguarde a janela de renovação e tente novamente."
    if error_name == "APITimeoutError":
        return "O GroqCloud demorou para responder. Tente novamente mais tarde."
    if error_name == "APIConnectionError":
        return "Não foi possível conectar ao GroqCloud. Verifique a conexão e tente novamente."
    if status_code == 404:
        return "O modelo não está disponível para esta conta. Confira o modelo e o acesso no plano Free; não será usado outro modelo automaticamente."
    if status_code == 413:
        return "A solicitação excedeu o limite de tamanho ou tokens aceito pelo GroqCloud. Reduza o contexto e tente novamente."
    if status_code == 400:
        return "O GroqCloud rejeitou o formato da solicitação. Confira a compatibilidade do modelo e das chamadas de ferramenta."
    if status_code in (500, 502, 503, 504):
        return "O GroqCloud está temporariamente indisponível. Tente novamente mais tarde."
    if error_name in {"APIError", "APIStatusError", "InternalServerError"}:
        return "O GroqCloud não concluiu a solicitação. Confira o estado do serviço e tente novamente."
    return "A consulta não foi concluída. Confira a configuração e tente novamente."
