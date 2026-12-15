"""Seed sample data (safe to run many times): python -m seed.run"""

import sys

from app.core.db import SessionLocal
from app.services.settings import seed_settings
from seed.demo import seed_demo
from seed.geography import seed_geography
from seed.schemes import seed_schemes
from seed.shgs import seed_shgs
from seed.templates import seed_templates
from seed.users import seed_users


def main() -> None:
    with SessionLocal() as db:
        seed_settings(db)
        geo = seed_geography(db)
        crp_by_gp = seed_users(db, geo)
        seed_templates(db)
        seed_schemes(db)
        seed_shgs(db, geo, crp_by_gp)
        db.commit()
        seed_demo(db, reset="--reset-demo" in sys.argv)
        db.commit()
    print("Seed complete.")


if __name__ == "__main__":
    main()
