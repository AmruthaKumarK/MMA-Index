import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "artworks.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS artworks (
                object_id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                artist TEXT,
                artist_bio TEXT,
                culture TEXT,
                period TEXT,
                object_date TEXT,
                begin_date INTEGER,
                end_date INTEGER,
                medium TEXT,
                department TEXT,
                image_url TEXT,
                object_url TEXT,
                is_public_domain INTEGER NOT NULL DEFAULT 0,
                color_palette TEXT,
                raw_json TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_artworks_culture
            ON artworks(culture)
        """)
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_artworks_dates
            ON artworks(begin_date, end_date)
        """)
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_artworks_medium
            ON artworks(medium)
        """)


def save_artwork(item):
    """Insert or update one artwork. The Met object ID is the stable key."""
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO artworks (
                object_id, title, artist, artist_bio, culture, period,
                object_date, begin_date, end_date, medium, department,
                image_url, object_url, is_public_domain, color_palette,
                raw_json, updated_at
            ) VALUES (
                :object_id, :title, :artist, :artist_bio, :culture, :period,
                :object_date, :begin_date, :end_date, :medium, :department,
                :image_url, :object_url, :is_public_domain, :color_palette,
                :raw_json, CURRENT_TIMESTAMP
            )
            ON CONFLICT(object_id) DO UPDATE SET
                title=excluded.title,
                artist=excluded.artist,
                artist_bio=excluded.artist_bio,
                culture=excluded.culture,
                period=excluded.period,
                object_date=excluded.object_date,
                begin_date=excluded.begin_date,
                end_date=excluded.end_date,
                medium=excluded.medium,
                department=excluded.department,
                image_url=excluded.image_url,
                object_url=excluded.object_url,
                is_public_domain=excluded.is_public_domain,
                color_palette=excluded.color_palette,
                raw_json=excluded.raw_json,
                updated_at=CURRENT_TIMESTAMP
        """, item)


def search_artworks(q="", era="", culture="", color="", medium="", limit=24, offset=0):
    conditions = ["is_public_domain = 1"]
    values = []

    if q:
        conditions.append(
            "(title LIKE ? OR artist LIKE ? OR medium LIKE ? OR culture LIKE ? "
            "OR period LIKE ? OR artist_bio LIKE ?)"
        )
        term = f"%{q}%"
        values.extend([term] * 6)

    # Era filters are broad date ranges. Artworks with no numeric dates are excluded.
    era_ranges = {
        "ancient": (-5000, 500),
        "medieval": (500, 1500),
        "renaissance": (1400, 1600),
        "early-modern": (1600, 1800),
        "modern": (1800, 1950),
        "contemporary": (1950, 2100),
    }
    if era in era_ranges:
        start, end = era_ranges[era]
        conditions.append("begin_date IS NOT NULL AND end_date IS NOT NULL")
        conditions.append("NOT (end_date < ? OR begin_date > ?)")
        values.extend([start, end])

    if culture:
        conditions.append("(culture LIKE ? OR department LIKE ?)")
        values.extend([f"%{culture}%", f"%{culture}%"])

    if color:
        conditions.append("color_palette LIKE ?")
        values.append(f"%{color.lower()}%")

    if medium:
        conditions.append("medium LIKE ?")
        values.append(f"%{medium}%")

    where_clause = " AND ".join(conditions)
    with get_connection() as connection:
        total = connection.execute(
            f"SELECT COUNT(*) FROM artworks WHERE {where_clause}", values
        ).fetchone()[0]
        rows = connection.execute(
            f"""SELECT object_id, title, artist, artist_bio, culture, period,
                       object_date, begin_date, end_date, medium, department,
                       image_url, object_url, is_public_domain, color_palette
                FROM artworks
                WHERE {where_clause}
                ORDER BY COALESCE(begin_date, 999999), title
                LIMIT ? OFFSET ?""",
            values + [limit, offset]
        ).fetchall()

    return total, [dict(row) for row in rows]


def get_stats():
    with get_connection() as connection:
        total = connection.execute(
            "SELECT COUNT(*) FROM artworks WHERE is_public_domain = 1"
        ).fetchone()[0]
        cultures = connection.execute(
            "SELECT COUNT(DISTINCT culture) FROM artworks WHERE culture <> ''"
        ).fetchone()[0]
    return {"artworks": total, "cultures": cultures}
