"""Writes `openapi.json`, from which the front end generates its types.

With `--check` it writes nothing: it fails if the file is out of date.
"""

import json
import sys
from pathlib import Path

from moto_copilot.config import Settings
from moto_copilot.main import create_app

TARGET = Path(__file__).parents[1] / "openapi.json"


def main() -> int:
    # Only the route definitions are read: nothing connects to this database.
    settings = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://localhost/none",
        llm_provider="fake",
    )
    schema = json.dumps(create_app(settings).openapi(), ensure_ascii=False, indent=2) + "\n"
    if "--check" not in sys.argv:
        TARGET.write_text(schema, encoding="utf-8", newline="\n")
        return 0
    if TARGET.exists() and TARGET.read_text(encoding="utf-8") == schema:
        return 0
    print("openapi.json is out of date: uv run python scripts/export_openapi.py")
    return 1


if __name__ == "__main__":
    sys.exit(main())
