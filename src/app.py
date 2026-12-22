"""Entrada Streamlit do Data Pilot: dashboard e conversa com os dados."""

from pathlib import Path
import sys

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from data_processor import process_sales_file, read_clean_sales
from metrics import (average_ticket, cancellation_rate, completed_order_count,
                     filter_by_category, monthly_revenue, total_revenue,
                     unique_customers, units_sold)
from charts import monthly_revenue_figure
from chat import ask_data
from formatting import format_brl, format_integer_br, format_percent_br, format_tool_evidence
from llm_client import describe_provider_error, is_groq_configured

RAW_PATH = ROOT / "data" / "sales.csv"
CLEAN_PATH = ROOT / "data" / "processed" / "sales_clean.csv"

st.set_page_config(page_title="Data Pilot | Vendas", page_icon="📊", layout="wide")


@st.cache_data(show_spinner="Preparando os dados de vendas...")
def get_data():
    """Executa o ETL uma vez por versão do app e carrega o CSV processado."""
    if not CLEAN_PATH.exists() or CLEAN_PATH.stat().st_mtime < RAW_PATH.stat().st_mtime:
        process_sales_file(RAW_PATH, CLEAN_PATH)
    return read_clean_sales(CLEAN_PATH)


try:
    sales = get_data()
except Exception as exc:
    st.error(f"Não foi possível carregar a base: {exc}")
    st.stop()

st.title("Data Pilot — análise inteligente de vendas")
menu = st.sidebar.radio("Navegação", ["Painel", "Converse com seus dados"])
categories = ["Todas"] + sorted(sales["categoria"].dropna().unique().tolist())
category = st.sidebar.selectbox("Categoria", categories)
filtered = filter_by_category(sales, category)

if menu == "Painel":
    st.subheader("Resumo de vendas")
    monthly = monthly_revenue(filtered)
    a, b, c, d = st.columns(4)
    a.metric("Receita total", format_brl(total_revenue(filtered)))
    b.metric("Pedidos concluídos", format_integer_br(completed_order_count(filtered)))
    c.metric("Ticket médio", format_brl(average_ticket(filtered)))
    d.metric("Receita do mês mais recente", format_brl(monthly["receita"].iloc[-1]) if not monthly.empty else "R$ 0,00")

    st.caption(f"Unidades vendidas: {format_integer_br(units_sold(filtered))} · Clientes únicos: {format_integer_br(unique_customers(filtered))} · Cancelamento: {format_percent_br(cancellation_rate(filtered))}")
    if monthly.empty:
        st.info("Não há pedidos concluídos para os filtros selecionados.")
    else:
        st.plotly_chart(monthly_revenue_figure(monthly), width="stretch")
    st.caption("Os indicadores de venda usam pedidos concluídos. A taxa de cancelamento considera pedidos cancelados sobre pedidos totais.")
else:
    st.subheader("Converse com seus dados")
    st.caption(f"Escopo atual: {category}. As respostas usam métricas calculadas em Python.")
    api_configured = is_groq_configured()
    if api_configured:
        st.caption("GroqCloud configurado. Modelo selecionado: openai/gpt-oss-20b.")
    else:
        st.info("Configuração pendente: o chat precisa de GROQ_API_KEY no arquivo .env local. O painel, os filtros, os gráficos e as métricas Python continuam disponíveis sem a chave.")
    starter = [{"role": "assistant", "content": "Olá! Posso consultar indicadores, receita mensal, cancelamentos e receita média por cliente."}]
    if "messages" not in st.session_state:
        st.session_state.messages = starter
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    question = st.chat_input("Pergunte sobre as vendas", disabled=not api_configured)
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Consultando as métricas..."):
                try:
                    answer, evidence = ask_data(question, filtered,
                        [m for m in st.session_state.messages[:-1] if m["role"] in {"user", "assistant"}])
                    st.markdown(answer)
                    st.markdown("**Resultados calculados pelo Python**")
                    st.json(format_tool_evidence(evidence))
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                except Exception as exc:
                    st.error(describe_provider_error(exc))
