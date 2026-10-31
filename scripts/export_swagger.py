"""Export the Swagger document to swagger.json.

Swagger UI (/docs) only *renders* this document; having the raw file lets you
import it into Postman or generate client code. It needs neither the database
nor a running server, so placeholder secrets are enough here.

Run:  python scripts/export_swagger.py
"""

import json
import sys
from pathlib import Path

from pydantic import SecretStr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

settings = Settings(
    _env_file=None,
    db_password=SecretStr("not-used"),
    jwt_secret=SecretStr("x" * 32),
)
document = create_app(settings).openapi()

output = Path(__file__).resolve().parents[1] / "swagger.json"
output.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Swagger document written to {output}")
print(f"Paths: {sorted(document['paths'])}")
