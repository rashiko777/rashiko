"""Write the API's OpenAPI schema (the contract the website's typed client is generated from).

    uv run python scripts/export_openapi.py web/openapi.json

Needs no database or real secrets: throwaway values are used where settings are missing.
"""

import json
import os
import sys
from pathlib import Path

from jyotish_server.privacy import new_key

PLACEHOLDERS = {
    "DATABASE_URL": "postgresql+psycopg://unused@localhost/unused",
    "ENCRYPTION_KEYS": f"k1:{new_key()}",
    "ENCRYPTION_ACTIVE_KEY": "k1",
    "BLIND_INDEX_KEY": new_key(),
    "PAYMENT_GATEWAY": "fake",
    "MAIL_BACKEND": "memory",
    "APP_ENV": "dev",
    "BLOB_DIR": os.path.join(os.environ.get("TMPDIR", "/tmp"), "openapi-export-blobs"),
}


def main() -> None:
    for key, value in PLACEHOLDERS.items():
        os.environ[key] = value  # the schema does not depend on these values
    from jyotish_server.api import create_app
    from jyotish_server.settings import Settings

    schema = create_app(Settings(_env_file=None)).openapi()
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "web/openapi.json")
    target.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {target} ({len(schema['paths'])} paths)")


if __name__ == "__main__":
    main()
