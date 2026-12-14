import networkx as nx
import pytest

from app import create_app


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
