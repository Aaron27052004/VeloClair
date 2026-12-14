"""Calcul d'itinéraire sur le graphe."""
import logging
from dataclasses import dataclass

import osmnx as ox

logger = logging.getLogger(__name__)


@dataclass
class Route:
    distance_km: float
    path: list  # liste d'identifiants de nœuds
    coords: list = None  


def compute_route(graph, start, end, weight="length"):
    """Plus court chemin entre deux Location. Renvoie None s'il n'y en a pas."""
    start_node = ox.distance.nearest_nodes(graph, X=start.lon, Y=start.lat)
    end_node = ox.distance.nearest_nodes(graph, X=end.lon, Y=end.lat)

    path = ox.routing.shortest_path(graph, start_node, end_node, weight=weight)
    if path is None:
        logger.warning("Aucun chemin entre %s et %s", start_node, end_node)
        return None

    segments = ox.routing.route_to_gdf(graph, path)

    coords = [(graph.nodes[n]["y"], graph.nodes[n]["x"]) for n in path]
    return Route(distance_km=segments["length"].sum() / 1000, path=path, coords=coords)
