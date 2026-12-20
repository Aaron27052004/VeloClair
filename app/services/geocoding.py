import requests
from .. import config

def address_to_coordinates(address):
    """
    Convert an address to coordinates using the IGN geocoding API.
    Args:
        address (str): The address to geocode.
    Returns:
        tuple: A tuple containing the latitude and longitude of the address.
    """
    params = {
        "q": address,
        "limit": 1,
    }
    response = requests.get(config.GEOCODER_URL, params=params, timeout=config.GEOCODER_TIMEOUT)
    response.raise_for_status()
    data = response.json()

    features = data.get("features", [])
    if not features:
        raise ValueError(f"No address found for '{address}'.")

    feature = features[0]
    properties = feature["properties"]
    if properties["score"] < config.GEOCODER_MIN_SCORE:
        raise ValueError(f"Address '{address}' has a score too low.")

    coordinates = feature["geometry"]["coordinates"]
    return coordinates[1], coordinates[0]  # Return (latitude, longitude)

    