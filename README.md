# VeloClair

Application web qui calcule un itinéraire à vélo à Paris, à partir d'OpenStreetMap (OSMnx)
et du géocodage de l'IGN.

## Installation

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Lancer

```bash
python run.py
```

Au **premier** lancement, le réseau vélo de Paris est téléchargé puis sauvegardé dans
`data/paris_velo.graphml` (quelques minutes). Ensuite, le démarrage ne prend que quelques secondes.
Pour forcer une mise à jour du réseau : `python -m scripts.build_graph`.

## Tests

```bash
pytest
```

## Structure

```
app/
  __init__.py        création de l'application (charge le graphe une fois)
  config.py          réglages
  routes.py          routes HTTP
  services/
    geocoding.py     adresse -> coordonnées
    network.py       chargement / cache du graphe
    routing.py       calcul d'itinéraire
  templates/ static/ interface
data/                graphe en cache (non versionné)
scripts/             outils en ligne de commande
tests/
```
