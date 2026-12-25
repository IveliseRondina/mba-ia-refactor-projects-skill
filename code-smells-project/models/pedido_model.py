from database import get_db


def _hydrate_orders(rows) -> list[dict]:
    orders_by_id: dict[int, dict] = {}
    for row in rows:
        order_id = row["id"]
        if order_id not in orders_by_id:
            orders_by_id[order_id] = {
                "id": order_id,
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["produto_id"] is not None:
            orders_by_id[order_id]["itens"].append(
                {
                    "produto_id": row["produto_id"],
                    "produto_nome": row["produto_nome"] or "Desconhecido",
                    "quantidade": row["quantidade"],
                    "preco_unitario": row["preco_unitario"],
                }
            )
    return list(orders_by_id.values())


def _fetch_orders(where_clause: str = "", params: tuple = ()) -> list[dict]:
    db = get_db()
    query = f"""
        SELECT
            p.id,
            p.usuario_id,
            p.status,
            p.total,
            p.criado_em,
            ip.produto_id,
            ip.quantidade,
            ip.preco_unitario,
            pr.nome AS produto_nome
        FROM pedidos p
        LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
        LEFT JOIN produtos pr ON pr.id = ip.produto_id
        {where_clause}
        ORDER BY p.id
    """
    rows = db.execute(query, params).fetchall()
    return _hydrate_orders(rows)


def list_all() -> list[dict]:
    return _fetch_orders()


def list_by_user(usuario_id: int) -> list[dict]:
    return _fetch_orders("WHERE p.usuario_id = ?", (usuario_id,))


def get_by_id(pedido_id: int) -> dict | None:
    db = get_db()
    row = db.execute("SELECT id, usuario_id, status, total FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
    return dict(row) if row else None


def create_order_transaction(usuario_id: int, validated_items: list[dict], total: float) -> dict:
    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (usuario_id, total),
        )
        pedido_id = cursor.lastrowid

        for item in validated_items:
            db.execute(
                """
                INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario)
                VALUES (?, ?, ?, ?)
                """,
                (pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"]),
            )
            db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                (item["quantidade"], item["produto_id"]),
            )

        db.commit()
        return {"pedido_id": pedido_id, "total": round(total, 2)}
    except Exception:
        db.rollback()
        raise


def update_status(pedido_id: int, novo_status: str) -> bool:
    db = get_db()
    db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    db.commit()
    return True


def get_sales_aggregates() -> dict:
    db = get_db()
    row = db.execute(
        """
        SELECT
            COUNT(*) AS total_pedidos,
            COALESCE(SUM(total), 0) AS faturamento,
            SUM(CASE WHEN status = 'pendente' THEN 1 ELSE 0 END) AS pendentes,
            SUM(CASE WHEN status = 'aprovado' THEN 1 ELSE 0 END) AS aprovados,
            SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END) AS cancelados
        FROM pedidos
        """
    ).fetchone()
    return {
        "total_pedidos": row["total_pedidos"] or 0,
        "faturamento": float(row["faturamento"] or 0.0),
        "pendentes": row["pendentes"] or 0,
        "aprovados": row["aprovados"] or 0,
        "cancelados": row["cancelados"] or 0,
    }
