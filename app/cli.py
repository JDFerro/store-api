"""Operational commands.

python -m app.cli init-db --yes       (re)create ALL tables with sample data  [destructive]
python -m app.cli init-auth           add the 'users' table to an existing database
python -m app.cli seed-demo-users     create/reset the demo accounts [not in production]
"""

import argparse
import sys
from pathlib import Path

import psycopg2

from app.config import Settings, get_settings
from app.database import Database
from app.domain.models import ROLE_ADMIN, ROLE_CUSTOMER
from app.repositories.users import UserRepository
from app.security.passwords import PasswordHasher

SQL_DIR = Path(__file__).resolve().parents[1] / "db" / "init"
SCHEMA_FILES = ("01_schema.sql", "02_seed.sql", "03_auth.sql")
AUTH_FILES = ("03_auth.sql",)

# Demo credentials: for local development and automated tests ONLY.
DEMO_USERS = (
    ("admin", "Admin123!", ROLE_ADMIN, None),
    ("juan", "Customer123!", ROLE_CUSTOMER, 1),
    ("maria", "Customer456!", ROLE_CUSTOMER, 2),
)


def run_sql_files(settings: Settings, names: tuple[str, ...]) -> None:
    connection = psycopg2.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password.get_secret_value(),
    )
    try:
        with connection, connection.cursor() as cursor:
            for name in names:
                cursor.execute((SQL_DIR / name).read_text(encoding="utf-8"))
                print(f"Executed {name}")
    finally:
        connection.close()


def seed_demo_users(settings: Settings) -> None:
    if settings.is_production:
        raise SystemExit("Refusing to create demo users when ENVIRONMENT=production")
    db = Database(settings)
    try:
        users = UserRepository(db)
        hasher = PasswordHasher(rounds=settings.bcrypt_rounds)
        for username, password, role, customer_id in DEMO_USERS:
            users.upsert(
                username=username,
                password_hash=hasher.hash(password),
                role=role,
                customer_id=customer_id,
            )
    finally:
        db.close()
    print("Demo users ready: " + ", ".join(user[0] for user in DEMO_USERS))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init_db = sub.add_parser("init-db", help="drop and recreate all tables with sample data")
    init_db.add_argument("--yes", action="store_true", help="confirm the destructive operation")
    sub.add_parser("init-auth", help="create the users table if it does not exist")
    sub.add_parser("seed-demo-users", help="create or reset the demo accounts")
    args = parser.parse_args(argv)

    settings = get_settings()
    if args.command == "init-db":
        if not args.yes:
            print("init-db DROPS and recreates all tables. Re-run with --yes to confirm.")
            return 1
        run_sql_files(settings, SCHEMA_FILES)
    elif args.command == "init-auth":
        run_sql_files(settings, AUTH_FILES)
    elif args.command == "seed-demo-users":
        seed_demo_users(settings)
    return 0


if __name__ == "__main__":
    sys.exit(main())
