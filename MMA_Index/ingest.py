"""Download a small, manageable set of public-domain records from The Met."""
import argparse
import json
import time

import requests

from database import initialize_database, save_artwork

API_ROOT = "https://collectionapi.metmuseum.org/public/collection"
SEARCH_URL = f"{API_ROOT}/v1.1/search"
OBJECT_URL = f"{API_ROOT}/v1/objects"
HEADERS = {"User-Agent": "HistoricalArtMuseumIndex/1.0 (educational project)"}

# The Met object record does not provide a standardized colour-palette field.
# This small keyword heuristic makes the colour filter demonstrable and is
# deliberately labelled as an estimate in the README and UI.
COLOUR_WORDS = (
    "red", "blue", "green", "yellow", "gold", "black", "white",
    "brown", "pink", "purple", "orange", "silver", "gray", "grey"
)


def infer_palette(record):
    text = " ".join([
        record.get("title") or "",
        record.get("medium") or "",
        record.get("objectName") or "",
        " ".join(tag.get("term", "") for tag in (record.get("tags") or []))
    ]).lower()
    found = [word for word in COLOUR_WORDS if word in text]
    return ", ".join(found) if found else "not specified"


def clean_record(record):
    object_id = record.get("objectID")
    if not object_id:
        return None

    return {
        "object_id": object_id,
        "title": record.get("title") or "Untitled",
        "artist": record.get("artistDisplayName") or "Unknown artist",
        "artist_bio": record.get("artistDisplayBio") or "",
        "culture": record.get("culture") or record.get("country") or "",
        "period": record.get("period") or record.get("dynasty") or "",
        "object_date": record.get("objectDate") or "",
        "begin_date": record.get("objectBeginDate"),
        "end_date": record.get("objectEndDate"),
        "medium": record.get("medium") or "",
        "department": record.get("department") or "",
        "image_url": record.get("primaryImageSmall") or "",
        "object_url": f"https://www.metmuseum.org/art/collection/search/{object_id}",
        "is_public_domain": 1 if record.get("isPublicDomain") else 0,
        "color_palette": infer_palette(record),
        "raw_json": json.dumps(record, ensure_ascii=False),
    }


def fetch_json(url, params=None):
    response = requests.get(url, params=params, headers=HEADERS, timeout=25)
    response.raise_for_status()
    return response.json()


def ingest(limit=40, query="painting", pause=0.15):
    initialize_database()

    # v1.1 is the current paginated search endpoint. The query is narrowed
    # to objects with images, then each returned ID is expanded to full metadata.
    search_data = fetch_json(
        SEARCH_URL,
        params={"q": query, "hasImages": "true", "limit": min(limit, 100)}
    )
    object_ids = search_data.get("objectIDs") or []

    saved = 0
    skipped = 0
    failed = 0

    for object_id in object_ids[:limit]:
        try:
            record = fetch_json(f"{OBJECT_URL}/{object_id}")
            # This project intentionally stores public-domain records only.
            if not record.get("isPublicDomain"):
                skipped += 1
                continue

            item = clean_record(record)
            if item:
                save_artwork(item)
                saved += 1
            else:
                skipped += 1
        except requests.RequestException as error:
            failed += 1
            print(f"Could not fetch object {object_id}: {error}")
        except (ValueError, TypeError) as error:
            failed += 1
            print(f"Could not process object {object_id}: {error}")

        time.sleep(pause)

    print(
        f"Finished. Saved/updated: {saved}; skipped: {skipped}; "
        f"failed: {failed}. Search matched {search_data.get('total', 0)} objects."
    )
    return saved


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Import public-domain artworks from The Met Collection API."
    )
    parser.add_argument("--limit", type=int, default=40,
                        help="Maximum number of object records to request (default: 40, max: 100).")
    parser.add_argument("--query", default="painting",
                        help='Met search phrase (default: "painting").')
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be at least 1")
    if args.limit > 100:
        parser.error("--limit cannot exceed 100 in this beginner version")

    try:
        ingest(limit=args.limit, query=args.query)
    except requests.RequestException as error:
        raise SystemExit(
            f"Met API request failed: {error}\n"
            "Check your internet connection and try again."
        )
