"""Generate random secrets for docker compose (files under ./secrets, git-ignored).

Run:  python scripts/generate_secrets.py            (refuses to overwrite)
      python scripts/generate_secrets.py --force    (overwrite; then run
                                                     `docker compose down -v` so PostgreSQL
                                                     picks up the new password)
"""

import argparse
import secrets
from pathlib import Path

SECRETS_DIR = Path(__file__).resolve().parents[1] / "secrets"
FILES = {"db_password.txt": 32, "jwt_secret.txt": 48}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="overwrite existing secrets")
    args = parser.parse_args()

    SECRETS_DIR.mkdir(exist_ok=True)
    for name, size in FILES.items():
        path = SECRETS_DIR / name
        if path.exists() and not args.force:
            print(f"Keeping existing {path.name} (use --force to replace)")
            continue
        path.write_text(secrets.token_urlsafe(size), encoding="utf-8")  # no trailing newline
        path.chmod(0o644)  # must be readable by the non-root user inside the container
        print(f"Wrote {path.name}")


if __name__ == "__main__":
    main()
