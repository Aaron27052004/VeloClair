import requests
from .. import config

def addresse_to_coordinates(adress):
    """
    Convert an adress to coordinates using the IGN geocoding API.
    Args:
        adress (str): The address to geocode.
    Returns:
        tuple: A tuple containing the latitude and longitude of the address.
    """
    params = {
        "q": adress,
        "limit": 1,
    }
    response = requests.get(config.GEOCODER_URL, params=params, timeout=config.GEOCODER_TIMEOUT)
    response.raise_for_status()
    data = response.json()

    if not data or data[0]["score"] < config.GEOCODER_MIN_SCORE:
        raise ValueError(f"Adress '{adress}' has a score too low.")

    coordinates = data[0]["geometry"]["coordinates"]
    return coordinates[1], coordinates[0]  # Return (latitude, longitude)