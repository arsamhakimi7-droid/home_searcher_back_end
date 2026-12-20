import argparse
import logging
import time
from datetime import datetime, timezone

import httpx
from sqlalchemy import func, select

from .config import settings
from .coordinates import lat_lon_to_utm, validate_lat_lon
from .database import SessionLocal, engine
from .models import Property

logger = logging.getLogger("homefind.geocoding")


class GeocodingProvider:
    def geocode(self, query: str) -> dict | None:
        raise NotImplementedError


class NominatimProvider(GeocodingProvider):
    def __init__(self) -> None:
        self.url = settings.geocoding_url

    def geocode(self, query: str) -> dict | None:
        headers = {"User-Agent": settings.geocoding_user_agent}
        params = {"q": query, "format": "jsonv2", "addressdetails": 1, "limit": 1}
        if settings.geocoding_api_key:
            headers["Authorization"] = f"Bearer {settings.geocoding_api_key}"

        last_error: Exception | None = None
        for attempt in range(max(1, settings.geocoding_retries)):
            try:
                if settings.geocoding_rate_limit_seconds > 0:
                    time.sleep(settings.geocoding_rate_limit_seconds)
                response = httpx.get(self.url, params=params, headers=headers, timeout=settings.geocoding_timeout)
                if response.status_code == 429:
                    time.sleep(min(2 ** attempt, 30))
                    continue
                response.raise_for_status()
                results = response.json()
                if not results:
                    return None
                result = results[0]
                latitude = float(result["lat"])
                longitude = float(result["lon"])
                validate_lat_lon(latitude, longitude)
                category = str(result.get("category", "")).lower()
                result_type = str(result.get("type", "")).lower()
                exact_types = {"house", "building", "residential", "apartments", "yes"}
                accuracy = "precise" if category in {"building", "place"} and result_type in exact_types else "approximate"
                return {"latitude": latitude, "longitude": longitude, "accuracy": accuracy}
            except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
                last_error = exc
                time.sleep(min(2 ** attempt, 5))
        if last_error:
            raise RuntimeError(f"Geocoding failed after retries: {last_error}")
        return None


def build_address(property_: Property) -> str:
    parts = [property_.address, property_.city, property_.state, property_.zip_code, "USA"]
    return ", ".join(part.strip() for part in parts if part and part.strip())


def process_properties(batch_size: int = 100, reprocess: bool = False, limit: int | None = None) -> dict:
    provider = NominatimProvider()
    cache: dict[str, dict | None] = {}
    summary = {"checked": 0, "success": 0, "failed": 0, "skipped": 0, "approximate": 0, "remaining": 0}

    last_id = 0
    checked_limit = 0
    while True:
        if limit is not None and checked_limit >= limit:
            break
        with SessionLocal() as db:
            stmt = select(Property).where(Property.id > last_id).order_by(Property.id).limit(batch_size)
            rows = db.scalars(stmt).all()
            if not rows:
                break

            for property_ in rows:
                last_id = property_.id
                if limit is not None and checked_limit >= limit:
                    break
                checked_limit += 1
                summary["checked"] += 1

                if not reprocess and property_.latitude is not None and property_.longitude is not None:
                    try:
                        validate_lat_lon(property_.latitude, property_.longitude)
                        lat_lon_to_utm(property_.latitude, property_.longitude)
                        summary["skipped"] += 1
                        continue
                    except ValueError:
                        pass

                query = build_address(property_)
                if len(query.split(",")) < 3:
                    property_.geocoding_status = "failed"
                    property_.geocoding_accuracy = None
                    property_.geocoded_at = datetime.now(timezone.utc)
                    summary["failed"] += 1
                    db.commit()
                    continue

                if query not in cache:
                    try:
                        cache[query] = provider.geocode(query)
                    except Exception as exc:
                        logger.exception("Geocoding failed for property %s", property_.id)
                        property_.geocoding_status = "failed"
                        property_.geocoding_accuracy = None
                        property_.geocoded_at = datetime.now(timezone.utc)
                        summary["failed"] += 1
                        db.commit()
                        continue

                result = cache[query]
                if result is None:
                    property_.geocoding_status = "failed"
                    property_.geocoding_accuracy = None
                    property_.geocoded_at = datetime.now(timezone.utc)
                    summary["failed"] += 1
                    db.commit()
                    continue

                try:
                    converted = lat_lon_to_utm(result["latitude"], result["longitude"])
                except ValueError:
                    property_.geocoding_status = "failed"
                    property_.geocoding_accuracy = None
                    property_.geocoded_at = datetime.now(timezone.utc)
                    summary["failed"] += 1
                    db.commit()
                    continue

                property_.latitude = converted["latitude"]
                property_.longitude = converted["longitude"]
                property_.utm_zone = converted["utm_zone"]
                property_.utm_easting = converted["utm_easting"]
                property_.utm_northing = converted["utm_northing"]
                property_.utm_hemisphere = converted["utm_hemisphere"]
                property_.geocoding_status = "success"
                property_.geocoding_accuracy = result["accuracy"]
                property_.geocoded_at = datetime.now(timezone.utc)
                if result["accuracy"] == "approximate":
                    summary["approximate"] += 1
                summary["success"] += 1
                db.commit()
                logger.info("Geocoded property %s as %s", property_.id, result["accuracy"])

    with SessionLocal() as db:
        if reprocess:
            summary["remaining"] = db.scalar(
                select(func.count()).select_from(Property).where(Property.geocoding_status.is_not("success"))
            ) or 0
        else:
            summary["remaining"] = db.scalar(
                select(func.count()).select_from(Property).where(Property.latitude.is_(None))
            ) or 0
    return summary


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Geocode existing HomeFind properties")
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--reprocess", action="store_true")
    args = parser.parse_args()
    print(process_properties(batch_size=args.batch_size, reprocess=args.reprocess, limit=args.limit))
