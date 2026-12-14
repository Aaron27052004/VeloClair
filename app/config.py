"""Configuration centrale : tous les réglages au même endroit."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Réseau cyclable
PLACE_NAME = "Paris, France"
GRAPH_FILE = DATA_DIR / "paris_velo.graphml"

# Géocodage (API IGN / Géoplateforme)
GEOCODER_URL = "https://data.geopf.fr/geocodage/search"
GEOCODER_TIMEOUT = 10  # secondes
GEOCODER_MIN_SCORE = 0.4  # en dessous, l'adresse est jugée trop incertaine
