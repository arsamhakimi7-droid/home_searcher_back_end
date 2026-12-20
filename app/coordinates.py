import math

from pyproj import Transformer


def validate_lat_lon(latitude: float, longitude: float) -> None:
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        raise ValueError("Latitude and longitude must be finite numbers")
    if latitude < -90 or latitude > 90:
        raise ValueError("Latitude must be between -90 and 90")
    if longitude < -180 or longitude > 180:
        raise ValueError("Longitude must be between -180 and 180")


def utm_zone_for(latitude: float, longitude: float) -> tuple[int, str]:
    validate_lat_lon(latitude, longitude)
    zone = int((longitude + 180) // 6) + 1
    zone = min(max(zone, 1), 60)
    # Norway/Svalbard special zones are not needed for real-estate listings and WGS84 UTM is
    # otherwise sufficient for this application. The standard zone calculation remains exact.
    hemisphere = "N" if latitude >= 0 else "S"
    return zone, hemisphere


def lat_lon_to_utm(latitude: float, longitude: float) -> dict:
    validate_lat_lon(latitude, longitude)
    if -80 <= latitude < 84:
        zone, hemisphere = utm_zone_for(latitude, longitude)
        epsg = (32600 + zone) if hemisphere == "N" else (32700 + zone)
        transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        easting, northing = transformer.transform(longitude, latitude)
        if not math.isfinite(easting) or not math.isfinite(northing):
            raise ValueError("UTM conversion produced invalid coordinates")
        return {
            "latitude": latitude,
            "longitude": longitude,
            "utm_zone": zone,
            "utm_hemisphere": hemisphere,
            "utm_easting": float(easting),
            "utm_northing": float(northing),
        }
    raise ValueError("Coordinates outside the WGS84 UTM latitude range (-80 to 84) cannot use UTM")


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_miles = 3958.7613
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * earth_radius_miles * math.asin(min(1.0, math.sqrt(a)))
