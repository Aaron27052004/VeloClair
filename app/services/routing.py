"""Calcul d'itinéraire sur le graphe."""
import logging
from dataclasses import dataclass, field

import osmnx as ox

from .algorithms import dijkstra

logger = logging.getLogger(__name__)


@dataclass
class Route:
    distance_km: float
    path: list  # liste d'identifiants de nœuds
    coords: list = field(default_factory=list)


def _extract_coords(segments):
    """Extrait la liste ordonnée des points (lat, lon) depuis la géométrie des segments."""
    coords = []
    for geom in segments["geometry"]:
        segment_pts = [(float(y), float(x)) for x, y in geom.coords]
        for pt in segment_pts:
            if not coords or pt != coords[-1]:
                coords.append(pt)
    return coords


def compute_route(graph, start, end, weight="length"):
    """Plus court chemin entre deux Location. Renvoie None s'il n'y en a pas."""
    if len(graph.nodes) == 0:
        logger.warning("Graphe vide : impossible de calculer un itinéraire")
        return None

    start_node = ox.distance.nearest_nodes(graph, X=start.lon, Y=start.lat)
    end_node = ox.distance.nearest_nodes(graph, X=end.lon, Y=end.lat)

    result = dijkstra(graph, start_node, end_node, weight=weight)
    if result is None:
        logger.warning("Aucun chemin entre %s et %s", start_node, end_node)
        return None

    path = result.path
    if len(path) < 2:
        node_data = graph.nodes[path[0]]
        return Route(
            distance_km=0.0,
            path=path,
            coords=[(float(node_data["y"]), float(node_data["x"]))],
        )

    segments = ox.routing.route_to_gdf(graph, path)
    coords = _extract_coords(segments)
    distance_km = float(segments["length"].sum() / 1000)
    return Route(distance_km=distance_km, path=path, coords=coords)
