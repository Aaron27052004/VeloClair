"""Force le re-téléchargement du réseau vélo : python -m scripts.build_graph"""
import logging

from app.services.network import load_graph

logging.basicConfig(level=logging.INFO)
load_graph(force_rebuild=True)
