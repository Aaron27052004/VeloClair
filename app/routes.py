"""Routes HTTP : elles reçoivent la requête, appellent les services, renvoient du JSON."""
import logging
import time

from flask import Blueprint, current_app, jsonify, render_template, request

from .services.geocoding import GeocodingError, geocode
from .services.routing import compute_route

logger = logging.getLogger(__name__)
bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    return render_template("index.html")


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
