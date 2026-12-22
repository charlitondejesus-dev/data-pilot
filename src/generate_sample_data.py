"""Gera a base sintética incluída no projeto, de forma reproduzível."""

from __future__ import annotations

from pathlib import Path
import random
import pandas as pd

PRODUCTS = {
    "Eletrônicos": ["Fone Bluetooth", "Mouse sem fio", "Teclado mecânico"],
    "Casa": ["Luminária de mesa", "Jogo de panelas", "Organizador"],
    "Esporte": ["Garrafa térmica", "Tapete de yoga", "Mochila esportiva"],
    "Livros": ["Livro de negócios", "Romance", "Livro de tecnologia"],
    "Papelaria": ["Caderno", "Caneta premium", "Agenda"],
}
CITIES = ["São Paulo", "Campinas", "Santos", "Curitiba", "Belo Horizonte", "Rio de Janeiro", "Porto Alegre", "Salvador"]


def generate_sales(seed: int = 2026, completed_count: int = 167, canceled_count: int = 58) -> pd.DataFrame:
    """Cria registros plausíveis sem alegar que são os dados originais do curso."""
    rng = random.Random(seed)
    total_rows = completed_count + canceled_count
    rows: list[dict] = []
    # Quotas mensais dão cobertura ao ano e uma série mensal útil para o painel.
    months = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    month_weights = [9, 9, 10, 5, 10, 10, 10, 11, 22, 11, 10, 10]

    for index in range(total_rows):
        completed = index < completed_count
        order_id = f"PED-{index + 1:04d}"
        month = rng.choices(months, weights=month_weights, k=1)[0]
        day = rng.randint(1, 27)
        category = rng.choice(list(PRODUCTS))
        product = rng.choice(PRODUCTS[category])
        if completed:
            # 147 linhas com 3 unidades, 19 com 2 e 1 com 1 totalizam 480.
            if index == completed_count - 1:
                quantity = 1
            elif index < 147:
                quantity = 3
            else:
                quantity = 2
            customer = f"Cliente {((index % 76) + 1):03d}"
            status = rng.choice(["concluído", "CONCLUÍDO", "Concluido"])
        else:
            quantity = rng.randint(1, 4)
            customer = f"Cliente {rng.randint(1, 90):03d}"
            status = rng.choice(["cancelado", "CANCELADO", "Cancelado"])
        rows.append({
            "pedido_id": order_id,
            "data": f"2025-{month:02d}-{day:02d}",
            "produto": product,
            "categoria": category,
            "cliente": customer,
            "cidade": rng.choice(CITIES),
            "canal": rng.choice(["Online", "Loja física", "Marketplace"]),
            "quantidade": quantity,
            "preco_unitario": round(rng.uniform(120, 1250), 2),
            "status": status,
        })

    df = pd.DataFrame(rows)
    # Ajuste por centavos em uma linha concluída de 1 unidade mantém total exato.
    done_indices = df.index[:completed_count]
    target_cents = 326_954_25
    current_cents = sum(round(float(df.at[i, "preco_unitario"]) * 100) * int(df.at[i, "quantidade"]) for i in done_indices)
    factor = target_cents / current_cents
    for i in done_indices[:-1]:
        df.at[i, "preco_unitario"] = round(float(df.at[i, "preco_unitario"]) * factor, 2)
    subtotal_cents = sum(round(float(df.at[i, "preco_unitario"]) * 100) * int(df.at[i, "quantidade"]) for i in done_indices[:-1])
    final_price = (target_cents - subtotal_cents) / 100
    df.at[done_indices[-1], "preco_unitario"] = round(final_price, 2)
    return df


def write_sales(path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    generate_sales().to_csv(target, index=False)
    return target


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "data" / "sales.csv"
    write_sales(destination)
    print(f"Base sintética salva em: {destination}")
