from cybersentinel.models import Action, Result


def test_bank_rates(bank):
    assert bank.asset_map['DB'].loss_rate == 500
    assert bank.asset_map['AUTH'].loss_rate == 315
    assert len(bank.compromised_ids) == 8


def test_result_and_action_types():
    action = Action('A', frozenset(), 5)
    result = Result(('A',), 5, 1, 1, 1, 0.5, 4.2)
    assert action.next_state == frozenset()
    assert result.cost == 5
