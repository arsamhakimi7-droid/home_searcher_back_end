from app.coordinates import haversine_miles, lat_lon_to_utm, utm_zone_for


def test_utm_northern_zone():
    result = lat_lon_to_utm(33.640, -117.690)
    assert result["utm_zone"] == 11
    assert result["utm_hemisphere"] == "N"
    assert result["utm_easting"] > 0
    assert result["utm_northing"] > 0


def test_utm_southern_zone():
    result = lat_lon_to_utm(-33.8688, 151.2093)
    assert result["utm_zone"] == 56
    assert result["utm_hemisphere"] == "S"


def test_invalid_coordinates():
    import pytest
    with pytest.raises(ValueError):
        lat_lon_to_utm(91, 0)


def test_haversine_distance():
    distance = haversine_miles(33.640, -117.690, 33.640, -117.691)
    assert 0 < distance < 0.1


def test_utmm_zone_selection():
    assert utm_zone_for(40.7128, -74.0060) == (18, "N")


def test_api_radius_filter(client):
    from app.database import SessionLocal
    with SessionLocal() as db:
        from app.models import Property
        p = db.query(Property).first()
        p.latitude = 33.640
        p.longitude = -117.690
        p.utm_zone = 11
        p.utm_hemisphere = "N"
        p.utm_easting = 455000
        p.utm_northing = 3720000
        db.commit()

    result = client.get("/api/properties", params={
        "center_latitude": 33.640,
        "center_longitude": -117.690,
        "radius_miles": 1,
        "page_size": 50,
    }).json()
    assert result["total"] >= 1
    assert any(item["id"] == p.id for item in result["items"])


def test_api_bbox_requires_complete_values(client):
    result = client.get("/api/properties", params={"utm_zone": 11, "utm_hemisphere": "N"})
    assert result.status_code == 422
