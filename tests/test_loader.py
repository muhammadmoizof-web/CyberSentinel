import io
from copy import deepcopy

import pytest

from cybersentinel.loader import ScenarioError, from_dict, load_csv, load_json, load_scenario


@pytest.fixture
def valid():
    return {"name":"test","incident_type":"other","assets":[
        {"id":"A","restore_hours":1,"cost_per_hour":10,"importance":5},
        {"id":"B","restore_hours":2,"cost_per_hour":20,"importance":8,"prerequisites":["A"]}]}


def test_load_all_five_files(scenario_dir):
    for name in ('reference_bank','ransomware','db_breach','phishing','large_synthetic'):
        scenario = load_json(scenario_dir / f'{name}.json')
        assert scenario.compromised_ids
        assert load_scenario(scenario_dir / f'{name}.json') == scenario


@pytest.mark.parametrize('field', ['id','restore_hours','cost_per_hour','importance'])
def test_missing_field(valid, field):
    del valid['assets'][0][field]
    with pytest.raises(ScenarioError, match='missing required field'):
        from_dict(valid)


def test_unknown_dependency(valid):
    valid['assets'][1]['prerequisites']=['UNKNOWN']
    with pytest.raises(ScenarioError, match='unknown asset'):
        from_dict(valid)


def test_cycle(valid):
    valid['assets'][0]['prerequisites']=['B']
    with pytest.raises(ScenarioError, match='cycle'):
        from_dict(valid)


def test_duplicate_id(valid):
    valid['assets'][1]['id']='A'
    with pytest.raises(ScenarioError, match='Duplicate'):
        from_dict(valid)


@pytest.mark.parametrize('key,value', [
    ('restore_hours',-1),('cost_per_hour',float('inf')),
    ('importance',11),('importance',3.5),('cvss',11),('compromised','no'),
    ('prerequisites','A')])
def test_reject_bad_values(valid,key,value):
    valid['assets'][0][key]=value
    with pytest.raises(ScenarioError):
        from_dict(valid)


def test_uncompromised_asset_valid(valid):
    valid['assets'][0]['compromised']=False
    scenario=from_dict(valid)
    assert scenario.compromised_ids == frozenset({'B'})


def test_csv_input():
    data=io.StringIO('id,restore_hours,cost_per_hour,importance,prerequisites,compromised,cvss\nA,1,10,5,,true,3.5\nB,2,20,8,A,false,\n')
    scenario=load_csv(data)
    assert scenario.compromised_ids == frozenset({'A'})
    assert scenario.asset_map['B'].prerequisites == ('A',)


def test_invalid_csv_and_suffix(tmp_path):
    with pytest.raises(ScenarioError, match='invalid'):
        load_csv(io.StringIO('id,restore_hours,cost_per_hour,importance\nA,no,10,4\n'))
    with pytest.raises(ScenarioError, match='Unsupported'):
        load_scenario(tmp_path/'scenario.txt')


def test_invalid_json(tmp_path):
    file=tmp_path/'broken.json';file.write_text('{not json')
    with pytest.raises(ScenarioError, match='Cannot load'):
        load_json(file)
