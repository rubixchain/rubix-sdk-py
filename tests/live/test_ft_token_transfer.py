import time

import pytest

from rubix.querier import Querier

from .conftest import requires_funded_account

pytestmark = [pytest.mark.live, requires_funded_account]

FT_SUPPLY = 100


# Based on examples/ft_token_transfer.py. The tests depend on each other and run in order,
# sharing what they create through `state`.
@pytest.fixture(scope="module")
def state() -> dict:
    return {}


def ft_count(balances, name: str, creator: str) -> int:
    return sum(
        balance.get("count", 0)
        for balance in balances or []
        if balance.get("name") == name and balance.get("creator") == creator
    )


def test_creates_an_ft(client, funded_signer, state):
    # A new FT on every run, so that minting is always exercised. Each mint locks 1 RBT.
    ft_name = f"PYFT{int(time.time())}"

    response = funded_signer.create_ft(name=ft_name, supply=FT_SUPPLY, rbt_lock_amount=1)

    assert response["status"] is True, f"FT Creation Failed!: {response.get('message', '')}"
    state["ft_name"] = ft_name

    balances = Querier(client).get_ft_balances(funded_signer.did)
    assert ft_count(balances, ft_name, funded_signer.did) == FT_SUPPLY


def test_transfers_the_ft(client, funded_signer, receiver_did, state):
    if "ft_name" not in state:
        pytest.skip("the FT was not created")
    ft_name = state["ft_name"]

    response = funded_signer.send_ft(
        receiver_did=receiver_did,
        ft_name=ft_name,
        ft_count=1,
        ft_creator_did=funded_signer.did,
        comment="Test FT Transfer",
    )

    assert response["status"] is True, f"FT Transfer Failed!: {response.get('message', '')}"

    rubix_querier = Querier(client)
    assert ft_count(rubix_querier.get_ft_balances(receiver_did), ft_name, funded_signer.did) == 1
    assert ft_count(rubix_querier.get_ft_balances(funded_signer.did), ft_name, funded_signer.did) == FT_SUPPLY - 1
