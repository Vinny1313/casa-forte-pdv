def escapar_like(termo: str) -> str:
    """Escapa os curingas do LIKE. O chamador usa ilike(f"%{t}%", escape="\\")."""
    return termo.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
