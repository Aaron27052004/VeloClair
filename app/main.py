from flask import Flask, render_template, request

app = Flask(__name__)

@app.get('/')
def accueil():
    return render_template("index.html")

@app.post('/itineraire')
def recevoir_itineraire():
    depart = request.form.get('depart')
    arrivee = request.form.get('arrivee')

    return publier_resultats(depart, arrivee)

def publier_resultats(depart, arrivee):
    return (
        f"Départ : {depart} → Arrivée : {arrivee}<br><br>"
        "Le plus rapide — 17 min · 4,8 km<br>"
        "Le plus calme — 25 min · 4,0 km<br>"
        "Le plus fluide — 21 min · 4,2 km"
    )