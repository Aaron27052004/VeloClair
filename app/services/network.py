"""Chargement du réseau cyclable : téléchargé une fois, puis lu depuis le disque."""
import logging
import time

import osmnx as ox

from .. import config

logger = logging.getLogger(__name__)


def build_graph():
    """Télécharge le réseau vélo de Paris depuis OpenStreetMap (long : quelques minutes)."""
    logger.info("Téléchargement du réseau vélo de %s…", config.PLACE_NAME)
    graph = ox.graph.graph_from_place(config.PLACE_NAME, network_type="bike")
    # On garde la plus grande zone connectée : évite les « îlots » sans chemin possible.
    return ox.truncate.largest_component(graph, strongly=True)


def save_graph(graph):
    config.DATA_DIR.mkdir(exist_ok=True)
    ox.save_graphml(graph, config.GRAPH_FILE)
    logger.info("Graphe sauvegardé dans %s", config.GRAPH_FILE)


def load_graph(force_rebuild=False):
    """Charge le graphe depuis le fichier ; le construit si besoin."""
    start = time.perf_counter()
    if config.GRAPH_FILE.exists() and not force_rebuild:
        graph = ox.load_graphml(config.GRAPH_FILE)
    else:
        graph = build_graph()
        save_graph(graph)
    logger.info(
        "Graphe prêt en %.1f s : %s nœuds, %s segments",
        time.perf_counter() - start,
        len(graph.nodes),
        len(graph.edges),
    )
    return graph
