"""Leitura, validação, limpeza e persistência da base de vendas."""

from __future__ import annotations

import math
from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = {
    "pedido_id", "data", "produto", "categoria", "cliente", "cidade",
    "canal", "quantidade", "preco_unitario", "status",
}
COMPLETED_STATUS = "concluido"
CANCELED_STATUS = "cancelado"
REQUIRED_TEXT_COLUMNS = ("pedido_id", "produto", "categoria", "cliente", "cidade", "canal", "status")
ORDER_LEVEL_COLUMNS = ("data", "cliente", "cidade", "canal", "status")


def read_raw_sales(path: str | Path) -> pd.DataFrame:
    """Lê o CSV de entrada, que usa vírgula como delimitador e ponto decimal."""
    return pd.read_csv(path)


def validate_sales_columns(df: pd.DataFrame) -> None:
    """Falha cedo se a fonte não trouxer o esquema ensinado nas aulas."""
    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(sorted(missing))}")


def normalize_status(value: object) -> str:
    """Normaliza caixa, acentos e espaços dos status mais comuns em português."""
    text = str(value).strip().lower()
    replacements = str.maketrans({"á": "a", "à": "a", "ã": "a", "â": "a", "é": "e", "ê": "e", "í": "i", "ó": "o", "ô": "o", "õ": "o", "ú": "u", "ç": "c"})
    return text.translate(replacements)


def clean_sales(df: pd.DataFrame) -> pd.DataFrame:
    """Padroniza tipos/status, elimina linhas idênticas e calcula receita.

    A deduplicação é de linhas integralmente iguais: um pedido pode conter
    vários produtos e, por isso, pedido_id sozinho não identifica duplicidade.
    """
    validate_sales_columns(df)
    clean = df.copy()
    # Identificadores e dimensões em branco alterariam filtros ou contagens.
    for column in REQUIRED_TEXT_COLUMNS:
        clean[column] = clean[column].astype("string").str.strip()
    empty_fields = [column for column in REQUIRED_TEXT_COLUMNS
                    if clean[column].isna().any() or clean[column].eq("").any()]
    if empty_fields:
        raise ValueError(f"Campos essenciais vazios: {', '.join(empty_fields)}")

    clean["data"] = pd.to_datetime(clean["data"], errors="coerce")
    if clean["data"].isna().any():
        raise ValueError("Há datas vazias ou inválidas em 'data'. Corrija a fonte antes de calcular métricas.")
    clean["quantidade"] = pd.to_numeric(clean["quantidade"], errors="coerce")
    clean["preco_unitario"] = pd.to_numeric(clean["preco_unitario"], errors="coerce")
    if clean[["quantidade", "preco_unitario"]].isna().any().any():
        raise ValueError("Quantidade e preço unitário precisam ser numéricos e não vazios.")
    for column in ("quantidade", "preco_unitario"):
        if not clean[column].map(lambda value: math.isfinite(float(value))).all():
            raise ValueError(f"A coluna '{column}' contém valores infinitos ou inválidos.")
    if (clean["quantidade"] <= 0).any():
        raise ValueError("Quantidade precisa ser maior que zero.")
    if (clean["quantidade"] % 1 != 0).any():
        raise ValueError("Quantidade precisa ser um número inteiro; valores fracionários não são aceitos.")
    if (clean["preco_unitario"] < 0).any():
        raise ValueError("Preço unitário não pode ser negativo.")
    clean["quantidade"] = clean["quantidade"].astype("int64")
    clean["status"] = clean["status"].map(normalize_status)
    aliases = {"completed": COMPLETED_STATUS, "complete": COMPLETED_STATUS, "concluida": COMPLETED_STATUS,
               "canceled": CANCELED_STATUS, "cancelled": CANCELED_STATUS, "cancelada": CANCELED_STATUS}
    clean["status"] = clean["status"].replace(aliases)
    unknown = sorted(set(clean["status"]) - {COMPLETED_STATUS, CANCELED_STATUS})
    if unknown:
        raise ValueError(f"Status não reconhecidos: {', '.join(unknown)}")

    # Linhas de produtos diferentes podem partilhar o mesmo pedido, mas dados
    # que identificam o pedido precisam concordar. Nada é escolhido silenciosamente.
    inconsistent_orders = []
    for column in ORDER_LEVEL_COLUMNS:
        distinct_counts = clean.groupby("pedido_id", dropna=False)[column].nunique(dropna=False)
        bad_ids = distinct_counts[distinct_counts > 1].index.astype(str).tolist()
        if bad_ids:
            inconsistent_orders.append(f"{column}: {', '.join(bad_ids[:5])}")
    if inconsistent_orders:
        raise ValueError("Registros incompatíveis dentro do mesmo pedido (" + "; ".join(inconsistent_orders) + ").")

    clean = clean.drop_duplicates().reset_index(drop=True)
    clean["mes"] = clean["data"].dt.to_period("M").astype(str)
    clean["receita"] = (clean["quantidade"] * clean["preco_unitario"]).round(2)
    return clean


def save_clean_sales(df: pd.DataFrame, path: str | Path) -> None:
    """Salva o CSV processado no formato local brasileiro usado nas aulas."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(target, index=False, sep=";", decimal=",", date_format="%Y-%m-%d")


def read_clean_sales(path: str | Path) -> pd.DataFrame:
    """Relê o arquivo transformado com as mesmas convenções de gravação."""
    df = pd.read_csv(path, sep=";", decimal=",")
    df["data"] = pd.to_datetime(df["data"], errors="raise")
    return df


def process_sales_file(input_path: str | Path, output_path: str | Path) -> pd.DataFrame:
    """Executa a etapa ETL: extrair, transformar e carregar o CSV limpo."""
    cleaned = clean_sales(read_raw_sales(input_path))
    save_clean_sales(cleaned, output_path)
    return cleaned
