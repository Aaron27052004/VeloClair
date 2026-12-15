"""Algorithmes de plus court chemin implémentés explicitement sur le graphe."""
import heapq
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ShortestPathResult:
    """Résultat d'une recherche de plus court chemin."""

    path: list
    distance: float
    visited_order: list


def _reconstruct_path(previous, start_node, end_node):
    path = []
    current = end_node
    while current is not None:
        path.append(current)
        if current == start_node:
            break
        current = previous.get(current)
    path.reverse()
    return path


def _edge_weight(edge_dict, weight):
    """Poids minimal parmi les éventuelles arêtes parallèles u -> v."""
    return min(float(data.get(weight, 1.0)) for data in edge_dict.values())


def dijkstra(graph, start_node, end_node, weight="length"):
    """Algorithme de Dijkstra entre start_node et end_node.

    Renvoie un ShortestPathResult, ou None si aucun chemin n'existe.
    """
    if start_node not in graph or end_node not in graph:
        return None
    if start_node == end_node:
        return ShortestPathResult(path=[start_node], distance=0.0, visited_order=[start_node])

    distances = {start_node: 0.0}
    previous = {start_node: None}
    visited = set()
    visited_order = []
    heap = [(0.0, start_node)]

    while heap:
        current_dist, current = heapq.heappop(heap)
        if current in visited:
            continue

        visited.add(current)
        visited_order.append(current)

        if current == end_node:
            return ShortestPathResult(
                path=_reconstruct_path(previous, start_node, end_node),
                distance=current_dist,
                visited_order=visited_order,
            )

        for neighbor, edge_dict in graph[current].items():
            if neighbor in visited:
                continue
            new_dist = current_dist + _edge_weight(edge_dict, weight)
            if new_dist < distances.get(neighbor, math.inf):
                distances[neighbor] = new_dist
                previous[neighbor] = current
                heapq.heappush(heap, (new_dist, neighbor))

    return None


def _haversine_m(graph, u, v):
    """Distance à vol d'oiseau en mètres (heuristique admissible pour A*)."""
    node_u = graph.nodes[u]
    node_v = graph.nodes[v]
    lat1 = math.radians(node_u["y"])
    lon1 = math.radians(node_u["x"])
    lat2 = math.radians(node_v["y"])
    lon2 = math.radians(node_v["x"])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6_371_008.8 * math.asin(math.sqrt(a))


def astar(graph, start_node, end_node, weight="length"):
    """Algorithme A* utilisant la distance à vol d'oiseau comme heuristique."""
    if start_node not in graph or end_node not in graph:
        return None
    if start_node == end_node:
        return ShortestPathResult(path=[start_node], distance=0.0, visited_order=[start_node])

    g_scores = {start_node: 0.0}
    previous = {start_node: None}
    visited = set()
    visited_order = []
    heap = [(_haversine_m(graph, start_node, end_node), 0.0, start_node)]

    while heap:
        _, current_g, current = heapq.heappop(heap)
        if current in visited:
            continue

        visited.add(current)
        visited_order.append(current)

        if current == end_node:
            return ShortestPathResult(
                path=_reconstruct_path(previous, start_node, end_node),
                distance=current_g,
                visited_order=visited_order,
            )

        for neighbor, edge_dict in graph[current].items():
            if neighbor in visited:
                continue
            tentative_g = current_g + _edge_weight(edge_dict, weight)
            if tentative_g < g_scores.get(neighbor, math.inf):
                g_scores[neighbor] = tentative_g
                previous[neighbor] = current
                f_score = tentative_g + _haversine_m(graph, neighbor, end_node)
                heapq.heappush(heap, (f_score, tentative_g, neighbor))

    return None


ALGORITHMS = {
    "dijkstra": dijkstra,
    "astar": astar,
}
