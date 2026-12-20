import pytest

import app.services.geocoding as geocoding

def test_address_to_coordinates():
    test_coordinates = 48.980344, 2.371872
    assert geocoding.address_to_coordinates(
        "21 boulevard albert camus Sarcelles"
    ) == pytest.approx(test_coordinates, abs=0.002)

def test_address_to_coordinates_invalid_address():
    with pytest.raises(
        ValueError,
        match="No address found for 'This address does not exist'",
    ):
        geocoding.address_to_coordinates("This address does not exist")