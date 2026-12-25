from database import get_db


def _serialize_usuario(row) -> dict:
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def list_all() -> list[dict]:
    db = get_db()
    rows = db.execute("SELECT id, nome, email, tipo, criado_em FROM usuarios").fetchall()
    return [_serialize_usuario(row) for row in rows]


def get_by_id(usuario_id: int) -> dict | None:
    db = get_db()
    row = db.execute(
        "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?",
        (usuario_id,),
    ).fetchone()
    return _serialize_usuario(row) if row else None


def get_auth_by_email(email: str) -> dict | None:
    db = get_db()
    row = db.execute(
        "SELECT id, nome, email, senha, tipo FROM usuarios WHERE email = ?",
        (email,),
    ).fetchone()
    return dict(row) if row else None


def create(nome: str, email: str, senha_hash: str, tipo: str = "cliente") -> int:
    db = get_db()
    cursor = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, senha_hash, tipo),
    )
    db.commit()
    return cursor.lastrowid
