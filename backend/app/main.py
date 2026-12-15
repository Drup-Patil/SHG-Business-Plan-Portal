from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    actuals,
    admin_catalog,
    admin_users,
    auth,
    dashboard,
    geo,
    health,
    me,
    notifications,
    plan_extras,
    plans,
    shgs,
    templates,
    tickets,
    workflow,
)
from app.core.config import get_settings
from app.core.errors import register_error_handlers

settings = get_settings()

app = FastAPI(
    title="SHG Business Plan Portal API",
    description="Lot L-01(b), Sant Gadge Baba Unnat Gram Yojana – ZP Pune (demo).",
    version="0.1.0",
    docs_url="/docs",
    openapi_url="/api/v1/openapi.json",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_error_handlers(app)

API_PREFIX = "/api/v1"
for r in (
    health.router,
    auth.router,
    me.router,
    geo.router,
    shgs.router,
    templates.router,
    templates.admin_router,
    admin_users.router,
    plans.router,
    plan_extras.router,
    workflow.router,
    notifications.router,
    actuals.router,
    dashboard.router,
    admin_catalog.router,
    tickets.router,
):
    app.include_router(r, prefix=API_PREFIX)
