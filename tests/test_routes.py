import networkx as nx
import pytest
from shapely.geometry import LineString

from app import create_app
from app.services.geocoding import Location
from app.services.routing import compute_route


def _sample_curved_graph():
    graph = nx.MultiDiGraph()
    graph.graph["crs"] = "EPSG:4326"
    graph.add_node(1, x=2.350, y=48.850)
    graph.add_node(2, x=2.355, y=48.855)
    graph.add_node(3, x=2.360, y=48.852)

    # Rue courbe entre 1 et 2 avec un point intermédiaire
    graph.add_edge(
        1,
        2,
        0,
        length=750.0,
        geometry=LineString([(2.350, 48.850), (2.352, 48.854), (2.355, 48.855)]),
    )
    # Segment droit sans attribut geometry explicite entre 2 et 3
    graph.add_edge(2, 3, 0, length=500.0)
    return graph


@pytest.fixture
def client():
    app = create_app(graph=nx.MultiDiGraph())  # graphe vide : pas de téléchargement
    return app.test_client()


def test_home(client):
    assert client.get("/").status_code == 200


def test_missing_fields(client):
    response = client.post("/itineraire", data={"depart": "", "arrivee": "Gare du Nord"})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_compute_route_uses_edge_geometry_and_distance():
    graph = _sample_curved_graph()
    start = Location(lat=48.850, lon=2.350, label="Départ", score=0.9)
    end = Location(lat=48.852, lon=2.360, label="Arrivée", score=0.9)

    route = compute_route(graph, start, end)

    assert route is not None
    assert route.distance_km == pytest.approx(1.25)
    assert route.coords == [
        (48.850, 2.350),
        (48.854, 2.352),
        (48.855, 2.355),
        (48.852, 2.360),
    ]


def test_compute_route_same_node():
    graph = _sample_curved_graph()
    loc = Location(lat=48.850, lon=2.350, label="Même point", score=0.9)

    route = compute_route(graph, loc, loc)

    assert route is not None
    assert route.distance_km == 0.0
    assert route.coords == [(48.850, 2.350)]


def test_compute_route_empty_graph():
    empty_graph = nx.MultiDiGraph()
    start = Location(lat=48.850, lon=2.350, label="A", score=0.9)
    end = Location(lat=48.852, lon=2.360, label="B", score=0.9)

    assert compute_route(empty_graph, start, end) is None


def test_itinerary_returns_curved_coords_json(monkeypatch):
    app = create_app(graph=_sample_curved_graph())
    test_client = app.test_client()

    locations = {
        "Point A": Location(lat=48.850, lon=2.350, label="Point A, Paris", score=0.9),
        "Point B": Location(lat=48.852, lon=2.360, label="Point B, Paris", score=0.9),
    }
    monkeypatch.setattr("app.routes.geocode", lambda addr: locations.get(addr))

    response = test_client.post(
        "/itineraire",
        data={"depart": "Point A", "arrivee": "Point B"},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload == {
        "depart": "Point A, Paris",
        "arrivee": "Point B, Paris",
        "distance_km": 1.25,
        "coords": [
            [48.850, 2.350],
            [48.854, 2.352],
            [48.855, 2.355],
            [48.852, 2.360],
        ],
    }


def test_itinerary_routing_exception_returns_json_500(monkeypatch):
    app = create_app(graph=_sample_curved_graph())
    test_client = app.test_client()

    monkeypatch.setattr(
        "app.routes.geocode",
        lambda addr: Location(lat=48.850, lon=2.350, label=addr, score=0.9),
    )

    def _boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr("app.routes.compute_route", _boom)

    response = test_client.post(
        "/itineraire",
        data={"depart": "A", "arrivee": "B"},
    )

    assert response.status_code == 500
    assert "error" in response.get_json()


def test_dijkstra_and_astar_respect_direction_and_parallel_edges():
    from app.services.algorithms import astar, dijkstra

    g = nx.MultiDiGraph()
    g.add_node(1, x=2.350, y=48.850)
    g.add_node(2, x=2.351, y=48.850)
    g.add_node(3, x=2.352, y=48.850)

    # Deux arêtes parallèles 1 -> 2 : on doit prendre la plus courte (100 m)
    g.add_edge(1, 2, 0, length=300.0, oneway=True)
    g.add_edge(1, 2, 1, length=100.0, oneway=True)
    g.add_edge(2, 3, 0, length=200.0, oneway=False)

    res_d = dijkstra(g, 1, 3)
    res_a = astar(g, 1, 3)

    assert res_d is not None and res_a is not None
    assert res_d.path == [1, 2, 3]
    assert res_a.path == [1, 2, 3]
    assert res_d.distance == 300.0
    assert res_a.distance == 300.0
    assert res_d.visited_order[0] == 1
    assert res_d.visited_order[-1] == 3

    # Sens interdit 3 -> 1 (car 1 -> 2 est à sens unique)
    assert dijkstra(g, 3, 1) is None
    assert astar(g, 3, 1) is None


def test_graph_page_and_api():
    graph = _sample_curved_graph()
    # Marquer une arête en sens unique pour vérifier stats.oneway_count
    graph[1][2][0]["oneway"] = True
    app = create_app(graph=graph)
    test_client = app.test_client()

    assert test_client.get("/graphe").status_code == 200

    api_res = test_client.get("/api/graphe")
    assert api_res.status_code == 200
    data = api_res.get_json()
    assert data["stats"] == {"node_count": 3, "edge_count": 2, "oneway_count": 1}
    assert len(data["nodes"]) == 3
    assert len(data["edges"]) == 2

    dijkstra_res = test_client.post(
        "/api/dijkstra",
        json={"start_id": 1, "end_id": 3, "algorithm": "dijkstra"},
    )
    assert dijkstra_res.status_code == 200
    d_payload = dijkstra_res.get_json()
    assert d_payload["path"] == [1, 2, 3]
    assert d_payload["distance_m"] == 1250.0
    assert d_payload["distance_km"] == 1.25
    assert d_payload["explored_count"] == 3

    bad_algo = test_client.post(
        "/api/dijkstra",
        json={"start_id": 1, "end_id": 3, "algorithm": "inconnu"},
    )
    assert bad_algo.status_code == 400

    unreachable = test_client.post(
        "/api/dijkstra",
        json={"start_id": 3, "end_id": 1, "algorithm": "astar"},
    )
    assert unreachable.status_code == 404

