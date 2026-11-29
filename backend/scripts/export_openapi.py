"""Export the running FastAPI app's OpenAPI schema without database access."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


def main() -> None:
    with redirect_stdout(sys.stderr):
        from app.core.loader import load_modules
        from app.entities import load_all_entities
        from app.infrastructure.database.repositories.entity_repository import (
            register_core_models,
        )

        load_modules()
        load_all_entities()
        register_core_models()

        from app.main import fastapi_app
        from fastapi.openapi.utils import get_openapi

        # Use the runtime route templates instead of the Swagger-only concrete
        # entity expansion; generated clients need one generic path per route.
        schema = get_openapi(
            title=fastapi_app.title,
            version=fastapi_app.version,
            description=fastapi_app.description,
            routes=fastapi_app.routes,
            tags=fastapi_app.openapi_tags,
        )

    json.dump(schema, sys.stdout, separators=(",", ":"))
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
