"""One definition of 'administrator is superuser', shared by the app and the permission layer."""

from types import SimpleNamespace

import pytest

from app.core.permissions import is_superuser_role
from app.core.roles import RoleCode
from app.core.security import is_system_admin_user


@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
def test_app_and_permission_layer_agree_for_every_builtin_role(role):
    for superuser_flag in (False, True):
        user = SimpleNamespace(roles=[role.value], is_superuser=superuser_flag)
        assert is_system_admin_user(user) == is_superuser_role([role.value], superuser_flag)


def test_only_administrator_or_superuser_is_admin():
    assert is_superuser_role([RoleCode.ADMINISTRATOR.value]) is True
    assert is_superuser_role([RoleCode.HR.value]) is False
    assert is_superuser_role([RoleCode.HR.value], True) is True
