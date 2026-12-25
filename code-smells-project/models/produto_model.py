from database import get_db


def _serialize_produto(row) -> dict:
    return {
        "id": row["id"],
        "nome": row["nome"],
        "descricao": row["descricao"],
        "preco": row["preco"],
        "estoque": row["estoque"],
        "categoria": row["categoria"],
        "ativo": row["ativo"],
        "criado_em": row["criado_em"],
    }


def list_all() -> list[dict]:
    db = get_db()
    rows = db.execute("SELECT * FROM produtos").fetchall()
    return [_serialize_produto(row) for row in rows]


def get_by_id(produto_id: int) -> dict | None:
    db = get_db()
    row = db.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return _serialize_produto(row) if row else None


def create(nome: str, descricao: str, preco: float, estoque: int, categoria: str) -> int:
    db = get_db()
    cursor = db.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    )
    db.commit()
    return cursor.lastrowid


def update(produto_id: int, nome: str, descricao: str, preco: float, estoque: int, categoria: str) -> bool:
    db = get_db()
    db.execute(
        """
        UPDATE produtos
        SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ?
        WHERE id = ?
        """,
        (nome, descricao, preco, estoque, categoria, produto_id),
    )
    db.commit()
    return True


def delete(produto_id: int) -> bool:
    db = get_db()
    db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    db.commit()
    return True


def search(termo: str = "", categoria: str | None = None, preco_min: float | None = None, preco_max: float | None = None) -> list[dict]:
    db = get_db()
    clauses = ["1=1"]
    params: list = []

    if termo:
        like_term = f"%{termo}%"
        clauses.append("(nome LIKE ? OR descricao LIKE ?)")
        params.extend([like_term, like_term])
    if categoria:
        clauses.append("categoria = ?")
        params.append(categoria)
    if preco_min is not None:
        clauses.append("preco >= ?")
        params.append(preco_min)
    if preco_max is not None:
        clauses.append("preco <= ?")
        params.append(preco_max)

    query = f"SELECT * FROM produtos WHERE {' AND '.join(clauses)}"
    rows = db.execute(query, params).fetchall()
    return [_serialize_produto(row) for row in rows]
