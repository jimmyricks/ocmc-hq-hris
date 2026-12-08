"""The hand-maintained entity catalog must cover every resource defined in the code permission map."""

from app.core.entity_catalog import ENTITY_CATALOG
from app.core.permissions import ROLE_ACCESS


def test_every_code_map_resource_is_in_the_catalog():
    code_resources = {resource for access in ROLE_ACCESS.values() for resource in access}
    catalog_names = {entry.name for entry in ENTITY_CATALOG}

    assert sorted(code_resources - catalog_names) == []
