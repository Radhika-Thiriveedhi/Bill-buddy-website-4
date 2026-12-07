from app.models import Group, GroupMember
from tests.conftest import login_as


def test_create_edit_and_permission_for_group(client, users):
    login_as(client, "alice@test.com")
    res = client.post(
        "/groups/create",
        data={
            "name": "Roommates - Indiranagar",
            "group_type": "Roommates",
            "description": "Shared flat bills",
            "currency": "INR",
            "budget_limit": "20000.00",
            "simplify_debts": "y",
        },
