"""Routes HTTP : elles reçoivent la requête, appellent les services, renvoient du JSON."""
import logging
import time

from flask import Blueprint, current_app, jsonify, render_template, request

from .services.algorithms import ALGORITHMS
from .services.geocoding import GeocodingError, geocode
from .services.routing import compute_route

logger = logging.getLogger(__name__)
bp = Blueprint("main", __name__)


def _resolve_node_id(graph, raw_id):
    if raw_id in graph:
        return raw_id
    if isinstance(raw_id, str):
        try:
            as_int = int(raw_id)
        except ValueError:
            return None
        if as_int in graph:
            return as_int
    return None


def _build_graph_payload(graph):
    nodes_data = list(graph.nodes(data=True))
    id_to_idx = {node_id: idx for idx, (node_id, _) in enumerate(nodes_data)}
    nodes = [
        [node_id, round(float(data["x"]), 6), round(float(data["y"]), 6)]
        for node_id, data in nodes_data
    ]

    edges = []
    oneway_count = 0
    for u, v, data in graph.edges(data=True):
        is_oneway = 1 if data.get("oneway") else 0
        oneway_count += is_oneway
        edges.append([
            id_to_idx[u],
            id_to_idx[v],
            round(float(data.get("length", 1.0)), 1),
            is_oneway,
        ])

    return {
        "nodes": nodes,
        "edges": edges,
        "stats": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "oneway_count": oneway_count,
        },
    }


@bp.get("/")
def home():
    return render_template("index.html")


@bp.get("/graphe")
def graph_view():
    return render_template("graphe.html")


@bp.get("/api/graphe")
def graph_data():
    payload = current_app.extensions.get("graph_payload")
    if payload is None:
        graph = current_app.extensions["bike_graph"]
        payload = _build_graph_payload(graph)
        current_app.extensions["graph_payload"] = payload
    return jsonify(payload)


@bp.post("/api/dijkstra")
def graph_shortest_path():
    body = request.get_json(silent=True) or {}
    algo_name = body.get("algorithm", "dijkstra")
    algo = ALGORITHMS.get(algo_name)
    if algo is None:
        return jsonify(error=f"Algorithme inconnu : {algo_name}"), 400

    graph = current_app.extensions["bike_graph"]
    start_id = _resolve_node_id(graph, body.get("start_id"))
    end_id = _resolve_node_id(graph, body.get("end_id"))
    if start_id is None or end_id is None:
        return jsonify(error="Nœud de départ ou d'arrivée introuvable."), 400

    started = time.perf_counter()
    result = algo(graph, start_id, end_id, weight="length")
    elapsed_ms = (time.perf_counter() - started) * 1000
    if result is None:
        return jsonify(error="Aucun chemin orienté trouvé entre ces deux nœuds."), 404

    return jsonify(
        algorithm=algo_name,
        path=result.path,
        visited=result.visited_order,
        explored_count=len(result.visited_order),
        distance_m=round(result.distance, 1),
        distance_km=round(result.distance / 1000, 3),
        elapsed_ms=round(elapsed_ms, 2),
    )


@bp.post("/itineraire")
def itinerary():
    start_text = (request.form.get("depart") or "").strip()
    end_text = (request.form.get("arrivee") or "").strip()
    if not start_text or not end_text:
        return jsonify(error="Indique une adresse de départ et d'arrivée."), 400

    started = time.perf_counter()
    try:
        start = geocode(start_text)
        end = geocode(end_text)
    except GeocodingError:
        logger.exception("Service de géocodage indisponible")
        return jsonify(error="Le service d'adresses est indisponible, réessaie."), 502

    if start is None or end is None:
        return jsonify(error="Je n'ai pas trouvé l'une des adresses."), 404

    graph = current_app.extensions["bike_graph"]
    try:
        route = compute_route(graph, start, end)
    except Exception:
        logger.exception("Erreur lors du calcul de l'itinéraire")
        return jsonify(error="Erreur lors du calcul de l'itinéraire."), 500

    if route is None:
        return jsonify(error="Aucun itinéraire cyclable trouvé."), 404

    logger.info("Requête traitée en %.2f s", time.perf_counter() - started)
    return jsonify(
        depart=start.label,
        arrivee=end.label,
        distance_km=round(route.distance_km, 2),
        coords=route.coords
    )
