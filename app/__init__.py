import logging

from flask import Flask

from . import config
from .routes import bp

def create_app():
    """Crée l'application. Le graphe est chargé UNE fois, au démarrage.

    `graph` permet d'injecter un petit graphe dans les tests.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    )

    app = Flask(__name__)
    app.register_blueprint(bp) 
    
    return app
