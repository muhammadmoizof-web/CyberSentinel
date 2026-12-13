from cybersentinel.graph import available_now, critical_path, dependency_graph, topological_layers


def test_graph_dependencies(bank):
    graph=dependency_graph(bank)
    assert graph.has_edge('DB','APP')
    assert graph.has_edge('AUTH','PAY')
    assert graph.has_edge('APP','WEB')
    assert graph.number_of_nodes() == 8


def test_topological_layers(bank):
    layers=topological_layers(bank)
    position={asset:i for i,layer in enumerate(layers) for asset in layer}
    for asset in bank.assets:
        for dependency in asset.prerequisites:
            assert position[dependency] < position[asset.id]


def test_available_now(bank):
    assert available_now(bank) == ['AUTH','DB','EMAIL','FILE','WS']
    assert available_now(bank,bank.compromised_ids-{'AUTH','DB'}) == ['APP','EMAIL','FILE','PAY','WS']


def test_critical_path(bank):
    path,hours=critical_path(bank)
    assert path == ['DB','APP','WEB']
    assert hours == 11
