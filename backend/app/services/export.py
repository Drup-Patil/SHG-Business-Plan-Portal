"""CSV / JSON export of lists (CLAUDE.md rule 5). Every export is audited."""

import csv
import io
import json
from typing import Literal

from fastapi import Response
from sqlalchemy.orm import Session

from app.models import User
from app.services.audit import write_audit

ExportFormat = Literal["csv", "json"]


def export_response(db: Session, user: User, entity: str, rows: list[dict],
                    fmt: ExportFormat, ip: str | None) -> Response:
    write_audit(db, actor_id=user.id, action="export", entity=entity,
                after={"format": fmt, "rows": len(rows)}, ip=ip)
    db.commit()
    if fmt == "json":
        body = json.dumps({"items": rows, "total": len(rows)}, ensure_ascii=False, default=str)
        return Response(body, media_type="application/json")
    buf = io.StringIO()
    if rows:
        w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, list | dict) else v)
                        for k, v in r.items()})
    # BOM so Excel opens Marathi text correctly.
    return Response("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{entity}.csv"'})
