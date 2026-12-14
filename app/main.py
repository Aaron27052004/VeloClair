from flask import Flask, render_template, request
import requests
import osmnx as ox
import logging
import time


ox.settings.log_console = True
ox.settings.log_level = logging.INFO
ox.settings.requests_timeout = 60



logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s — %(message)s"
)
logger = logging.getLogger(__name__)

graphe_velo = None
bbox_en_cache = None

def obtenir_graphe_velo(coords_depart, coords_arrivee):
    global graphe_velo, bbox_en_cache

    lat_depart, lon_depart = coords_depart
    lat_arrivee, lon_arrivee = coords_arrivee
    marge = 0.005

    bbox = (
        min(lon_depart, lon_arrivee) - marge,  # gauche
        min(lat_depart, lat_arrivee) - marge,  # bas
        max(lon_depart, lon_arrivee) + marge,  # droite
        max(lat_depart, lat_arrivee) + marge,  # haut
    )

    if graphe_velo is None or bbox != bbox_en_cache:
        print("Téléchargement du réseau vélo…")
        graphe_velo = ox.graph.graph_from_bbox(
            bbox=bbox,
            network_type="bike"
        )
        bbox_en_cache = bbox

    return graphe_velo


app = Flask(__name__)

@app.get('/')
def accueil():
    return render_template("index.html")

@app.post('/itineraire')
def recevoir_itineraire():
    depart = request.form.get('depart')
    arrivee = request.form.get('arrivee')
    return publier_coordonnees(depart, arrivee)

def trouver_coordonnees(adresse):
    reponse = requests.get(
        "https://data.geopf.fr/geocodage/search",
        params={"q": adresse},
        timeout=10
    )
    reponse.raise_for_status()

    resultats = reponse.json()["features"]
    if not resultats:
        return None

    resultat = resultats[0]
    proprietes = resultat.get("properties", {})
    longitude, latitude = resultat["geometry"]["coordinates"]

    logger.info(
        "Adresse retenue : %r ; score=%s ; coordonnées=(%.6f, %.6f)",
        proprietes.get("label"),
        proprietes.get("score"),
        latitude,
        longitude
    )
    return latitude, longitude #inverse order for latitude, longitude

def publier_coordonnees(depart, arrivee):
    debut_total = time.perf_counter()

    try:
        debut = time.perf_counter()
        logger.info("Géocodage départ : début")
        coords_depart = trouver_coordonnees(f"{depart}, France")
        logger.info(
            "Géocodage départ : %.1f s ; trouvé=%s",
            time.perf_counter() - debut,
            coords_depart is not None
        )

        debut = time.perf_counter()
        logger.info("Géocodage arrivée : début")
        coords_arrivee = trouver_coordonnees(f"{arrivee}, France")
        logger.info(
            "Géocodage arrivée : %.1f s ; trouvé=%s",
            time.perf_counter() - debut,
            coords_arrivee is not None
        )

        if coords_depart is None or coords_arrivee is None:
            return "Je n'ai pas trouvé l'une des adresses."

        debut = time.perf_counter()
        logger.info("Réseau vélo : début")
        graphe = obtenir_graphe_velo(coords_depart, coords_arrivee)
        logger.info(
            "Réseau vélo : prêt en %.1f s ; %s nœuds, %s segments",
            time.perf_counter() - debut,
            len(graphe.nodes),
            len(graphe.edges)
        )

        lat_depart, lon_depart = coords_depart
        lat_arrivee, lon_arrivee = coords_arrivee

        noeud_depart = ox.distance.nearest_nodes(
            graphe, X=lon_depart, Y=lat_depart
        )
        noeud_arrivee = ox.distance.nearest_nodes(
            graphe, X=lon_arrivee, Y=lat_arrivee
        )

        debut = time.perf_counter()
        logger.info("Calcul du trajet : début")
        chemin = ox.routing.shortest_path(
            graphe, noeud_depart, noeud_arrivee, weight="length"
        )

        if chemin is None:
            logger.warning("Calcul du trajet : aucun chemin trouvé")
            return "Aucun itinéraire cyclable trouvé."

        segments = ox.routing.route_to_gdf(graphe, chemin)
        distance_km = segments["length"].sum() / 1000

        logger.info(
            "Calcul du trajet : terminé en %.1f s",
            time.perf_counter() - debut
        )
        logger.info(
            "Requête complète : %.1f s",
            time.perf_counter() - debut_total
        )

        return (
            f"Départ : {depart}<br>"
            f"Arrivée : {arrivee}<br>"
            f"Distance : {distance_km:.2f} km"
        )

    except Exception:
        logger.exception("Erreur pendant le calcul de l'itinéraire")
        return "Erreur pendant le calcul. Regarde le terminal.", 500


def  publier_coordonnees_v1(depart, arrivee):
    coords_depart = trouver_coordonnees(f"{depart}, France")
    coords_arrivee = trouver_coordonnees(f"{arrivee}, France")

    if coords_depart is None :
        return "coordinates from departure address not found."
    if coords_arrivee is None:
        return "coordinates from arrival address not found."
    
    # trouver_coordonnees renvoie (latitude, longitude)
    lat_depart, lon_depart = coords_depart
    lat_arrivee, lon_arrivee = coords_arrivee

    graphe = obtenir_graphe_velo(coords_depart, coords_arrivee)

    noeud_depart = ox.distance.nearest_nodes(
        graphe, X=lon_depart, Y=lat_depart
    )
    noeud_arrivee = ox.distance.nearest_nodes(
        graphe, X=lon_arrivee, Y=lat_arrivee
    )

    chemin = ox.routing.shortest_path(
        graphe, noeud_depart, noeud_arrivee, weight="length"
    )

    if chemin is None:
        return "Aucun itinéraire cyclable trouvé entre ces adresses."

    segments = ox.routing.route_to_gdf(graphe, chemin)
    distance_km = segments["length"].sum() / 1000

    return (
        f"Départ : {depart}<br>"
        f"Arrivée : {arrivee}<br>"
        f"Distance du trajet le plus court : {distance_km:.2f} km"
    )


def publier_resultats(depart, arrivee):
    return (
        f"Départ : {depart} → Arrivée : {arrivee}<br><br>"
        "Le plus rapide — 17 min · 4,8 km<br>"
        "Le plus calme — 25 min · 4,0 km<br>"
        "Le plus fluide — 21 min · 4,2 km"
    )

