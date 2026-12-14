from flask import Flask, render_template, request
import requests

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

    longitude, latitude = resultats[0]["geometry"]["coordinates"]
    return latitude, longitude #inverse order for latitude, longitude


def  publier_coordonnees(depart, arrivee):
    coords_depart = trouver_coordonnees(f"{depart}, France")
    coords_arrivee = trouver_coordonnees(f"{arrivee}, France")

    return (
        f"Coordonnées de départ : {coords_depart}<br>"
        f"Coordonnées d'arrivée : {coords_arrivee}"
    )

def publier_resultats(depart, arrivee):
    return (
        f"Départ : {depart} → Arrivée : {arrivee}<br><br>"
        "Le plus rapide — 17 min · 4,8 km<br>"
        "Le plus calme — 25 min · 4,0 km<br>"
        "Le plus fluide — 21 min · 4,2 km"
    )

