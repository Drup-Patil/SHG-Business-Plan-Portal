"""Admin-configurable defaults and thresholds, stored in the `setting` table (BRD).
DEFAULTS is only the seed value / fallback when a key is missing."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Setting

DEFAULTS: dict[str, dict] = {
    "viability": {
        "green_profit_from_month": 3,
        "red_loss_after_month": 6,
        "dscr_green": 1.5,
        "dscr_red": 1.2,
        "payback_green_months": 24,
        "payback_red_months": 48,
        "price_above_market_green": 0.15,
        "price_above_market_red": 0.30,
    },
    "calc": {
        "depreciation_rates": {"machinery": 0.10, "setup": 0.05, "licence": 0.0, "other": 0.10},
        "capacity_utilisation": [0.6, 0.7, 0.8],
        "bank_loan": {"annual_rate": 0.11, "tenure_months": 36},
        "shg_loan": {"annual_rate": 0.12, "tenure_months": 24},
        "own_contribution_pct": 0.10,
    },
    # FR-11.3 / FR-11.4 plan vs actual tracking
    "tracking": {
        "alert_profit_pct": 0.70,  # flag below 70% of planned profit...
        "alert_months": 2,  # ...for this many months running
        "lakhpati_income": 10_000_000,  # paise = Rs 1,00,000 over the window
        "lakhpati_window_months": 12,  # last 12 recorded months
    },
    # FR-12.7 support tickets
    "support": {"response_hours": 48},
}


def get_setting(db: Session, key: str) -> dict:
    row = db.scalar(select(Setting).where(Setting.key == key, Setting.deleted_at.is_(None)))
    merged = dict(DEFAULTS.get(key, {}))
    if row and isinstance(row.value, dict):
        merged.update(row.value)
    return merged


def seed_settings(db: Session) -> None:
    for key, value in DEFAULTS.items():
        if not db.scalar(select(Setting).where(Setting.key == key)):
            db.add(Setting(key=key, value=value, description=f"Default {key} settings (BRD)"))
