from fastapi import Query
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


class PageParams:
    def __init__(self, page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=200)):
        self.page = page
        self.size = size


def paginate(db: Session, q: Select, p: PageParams) -> tuple[list, int]:
    """Returns (rows, total). Rows are Row objects (use .scalars-style unpacking per query)."""
    total = db.scalar(select(func.count()).select_from(q.order_by(None).subquery()))
    rows = db.execute(q.offset((p.page - 1) * p.size).limit(p.size)).all()
    return rows, total
