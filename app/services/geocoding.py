"""Transformer une adresse en coordonnées (API de géocodage de l'IGN)."""
import logging
from dataclasses import dataclass

import requests

from .. import config

logger = logging.getLogger(__name__)


class GeocodingError(Exception):
    """Le service de géocodage est injoignable ou a répondu une erreur."""


@dataclass(frozen=True)
class Location:
    lat: float
    lon: float
    label: str
    score: float


def geocode(address):
    """Renvoie une Location, ou None si l'adresse est introuvable ou trop incertaine."""
    try:
        response = requests.get(
            config.GEOCODER_URL,
            params={"q": f"{address}, France", "limit": 1},
            timeout=config.GEOCODER_TIMEOUT,
        )
        response.raise_for_status()
        features = response.json()["features"]
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise GeocodingError(str(exc)) from exc

    if not features:
        return None

    feature = features[0]
    props = feature.get("properties", {})
    lon, lat = feature["geometry"]["coordinates"]  # GeoJSON : longitude d'abord
    score = props.get("score", 0)

    logger.info("Adresse %r -> %r (score=%s)", address, props.get("label"), score)
    if score < config.GEOCODER_MIN_SCORE:
        return None
    return Location(lat=lat, lon=lon, label=props.get("label", address), score=score)
