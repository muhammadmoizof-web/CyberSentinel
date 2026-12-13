import pytest

from cybersentinel.problem import RecoveryProblem


def test_initial_goal_and_actions(bank):
    p=RecoveryProblem(bank)
    assert p.initial_state == bank.compromised_ids
    assert not p.is_goal(p.initial_state)
    assert p.is_goal(frozenset())
    assert p.actions(p.initial_state) == ['AUTH','DB','EMAIL','FILE','WS']


def test_step_cost_uses_before_state(bank):
    p=RecoveryProblem(bank)
    s=p.initial_state
    rate=sum(a.loss_rate for a in bank.assets)
    assert p.step_cost(s,'AUTH') == 2*rate
    assert p.transition(s,'AUTH') == s-{'AUTH'}
    assert [a.asset_id for a in p.successors(s)] == p.actions(s)


def test_illegal_action_and_bad_state(bank):
    p=RecoveryProblem(bank)
    with pytest.raises(ValueError,match='not legal'):
        p.transition(p.initial_state,'APP')
    with pytest.raises(ValueError,match='outside'):
        p.actions(frozenset({'UNKNOWN'}))


def test_heuristic_admissible_and_consistent_for_all_reachable_states(bank):
    p=RecoveryProblem(bank)
    pending=[p.initial_state];seen=set()
    while pending:
        state=pending.pop()
        if state in seen: continue
        seen.add(state)
        for action in p.successors(state):
            assert p.heuristic(state) <= action.step_cost+p.heuristic(action.next_state)+1e-9
            pending.append(action.next_state)
    assert p.heuristic(frozenset())==0


def test_evaluate_plan(bank):
    p=RecoveryProblem(bank)
    plan=['AUTH','DB','PAY','APP','WEB','EMAIL','FILE','WS']
    assert p.evaluate_plan(plan)==16888
    with pytest.raises(ValueError,match='does not restore'):
        p.evaluate_plan(['AUTH'])
    with pytest.raises(ValueError,match='not legal'):
        p.evaluate_plan(['APP','DB'])
