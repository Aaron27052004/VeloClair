import logging

from flask import Flask

from . import config
from .routes import bp
from .services.network import load_graph


def create_app(graph=None):
    """Crée l'application. Le graphe est chargé UNE fois, au démarrage.

    `graph` permet d'injecter un petit graphe dans les tests.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    )

    app = Flask(__name__)
    app.extensions["bike_graph"] = graph if graph is not None else load_graph()
    app.register_blueprint(bp)
    return app
