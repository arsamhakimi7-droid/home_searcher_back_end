import argparse

from sqlalchemy import text

from .database import engine


COORDINATE_COLUMNS = {
    "latitude": "FLOAT",
    "longitude": "FLOAT",
    "utm_zone": "INTEGER",
    "utm_easting": "FLOAT",
    "utm_northing": "FLOAT",
    "utm_hemisphere": "VARCHAR(1)",
    "geocoding_status": "VARCHAR(20)",
    "geocoding_accuracy": "VARCHAR(20)",
    "geocoded_at": "DATETIME",
}


def ensure_coordinate_columns(db_engine=engine) -> list[str]:
    """Add coordinate columns to an existing SQLite properties table without resetting data."""
    added: list[str] = []
    with db_engine.begin() as conn:
        existing = {row[1] for row in conn.execute(text("PRAGMA table_info(properties)"))}
        if not existing:
            return added
        for name, sql_type in COORDINATE_COLUMNS.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE properties ADD COLUMN {name} {sql_type}"))
                added.append(name)

        indexes = {
            "ix_properties_latitude": "latitude",
            "ix_properties_longitude": "longitude",
            "ix_properties_utm_zone": "utm_zone",
            "ix_properties_utm_easting": "utm_easting",
            "ix_properties_utm_northing": "utm_northing",
            "ix_properties_utm_hemisphere": "utm_hemisphere",
            "ix_properties_geocoding_status": "geocoding_status",
        }
        for index_name, column_name in indexes.items():
            conn.execute(text(f"CREATE INDEX IF NOT EXISTS {index_name} ON properties ({column_name})"))
    return added


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Apply the HomeFind coordinate schema migration")
    parser.parse_args()
    print("Added coordinate columns:", ", ".join(ensure_coordinate_columns()) or "none")
