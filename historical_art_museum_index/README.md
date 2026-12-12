# Historical Art & Museum Collection Index

A beginner-friendly Python project that imports public-domain artwork metadata from **The Metropolitan Museum of Art Collection API**, stores it in SQLite, and serves a small search API with a plain HTML interface.

## What it does

1. Calls The Met's paginated search endpoint to find objects with images.
2. Requests the full metadata record for each returned object ID.
3. Keeps records where `isPublicDomain` is `true`.
4. Stores the artwork, artist biography, culture, period, dates, medium, department and image URL in `artworks.db`.
5. Exposes a local JSON API at `/api/artworks`.
6. Provides a basic web page for searching the local database.

Search filters include:
- Free-text search across title, artist, medium, culture, period and artist biography
- Broad historical era
- Cultural origin
- Medium
- Colour keyword

**Colour note:** The Met API does not provide a standard colour-palette field. This project uses a deliberately simple keyword heuristic against the title, medium, object name and tags. It is only an estimate, not image analysis. If no colour word is found, the record is labelled `not specified`.

## Tech stack

| Technology | Why it is used |
|---|---|
| Python | One language for ingestion and the backend |
| `requests` | Makes HTTP GET requests to The Met API |
| JSON | The Met returns JSON; raw JSON is also retained for reference |
| SQLite / `sqlite3` | A local, serverless database; no database account or setup needed |
| SQL | Inserts, updates, filters and retrieves artwork records |
| Flask | A small, easy-to-understand web API and local web server |
| HTML, CSS, JavaScript | A simple search form and artwork cards |

## Project structure

```text
historical_art_museum_index/
├── app.py                 # Flask web app and JSON API routes
├── database.py            # SQLite setup, inserts and SQL search
├── ingest.py              # Downloads records from The Met API
├── requirements.txt       # Python dependencies
├── artworks.db             # Created automatically after first run
├── templates/
│   └── index.html          # Basic search page
├── static/
│   └── style.css           # Page styling
└── README.md               # Setup and usage guide
```

## Requirements

- Python 3.9 or newer
- Internet connection for the import step
- A terminal / command prompt

No API key or database server is required.

## Run it

Open a terminal in this project folder.

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```bat
py -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Import artwork data

```bash
python ingest.py
```

By default, the script searches for `painting` and tries up to 40 object records. It may save fewer than 40 because the importer skips objects that are not marked public domain.

You can choose another query or a smaller batch:

```bash
python ingest.py --query "Japanese" --limit 20
python ingest.py --query "vase" --limit 15
```

The importer uses The Met's `/public/collection/v1.1/search` endpoint, then fetches each full record from `/public/collection/v1/objects/{objectID}`. It pauses briefly between object requests. The database is created automatically.

If the API temporarily blocks a request or your network is offline, run the import again later. Existing rows are updated rather than duplicated.

### 4. Start the application

```bash
python app.py
```

Open this address in your browser:

```text
http://127.0.0.1:5000
```

Keep the terminal running while using the page. Stop the server with `Ctrl + C`.

## Try the JSON API

Open these URLs in your browser:

```text
http://127.0.0.1:5000/health
http://127.0.0.1:5000/api/stats
http://127.0.0.1:5000/api/artworks
http://127.0.0.1:5000/api/artworks?q=van%20gogh
http://127.0.0.1:5000/api/artworks?culture=Japan
http://127.0.0.1:5000/api/artworks?era=renaissance
http://127.0.0.1:5000/api/artworks?color=gold
http://127.0.0.1:5000/api/artworks?medium=silk
```

Combine filters when needed:

```text
http://127.0.0.1:5000/api/artworks?culture=Japan&medium=silk&era=early-modern
```

The response is JSON with `total`, `limit`, `offset` and a `results` array. Pagination is supported with `limit` and `offset`, for example:

```text
http://127.0.0.1:5000/api/artworks?limit=10&offset=10
```

## A simple demonstration flow

1. Run `python ingest.py --limit 30`.
2. Run `python app.py`.
3. Open the website and show the total number of imported records.
4. Search for an artist or object, such as `Van Gogh` or `vase`.
5. Filter by cultural origin, such as `Japan`.
6. Try a medium such as `silk`.
7. Open `/api/artworks?culture=Japan` to show that the backend returns JSON.
8. Open `artworks.db` with a SQLite viewer (optional) to show the stored rows.

The collection in the database is only the batch you imported. If a search returns no result, import a different query or a larger batch.

## What happens behind the scenes

```text
The Met Collection API
        |
        | requests.get()
        v
     ingest.py
        |
        | JSON response -> clean fields
        v
   database.py
        |
        | SQL INSERT ... ON CONFLICT
        v
    artworks.db
        |
        | SELECT with filters
        v
      app.py  -----> JSON response (/api/artworks)
        |
        v
  index.html + style.css
```

## Notes and limitations

- Only records with `isPublicDomain=true` are saved. This project focuses on the Met's public-domain collection.
- The import is intentionally capped at 100 objects per run to keep a beginner demo quick and polite to the public API. Run it multiple times with different search terms to build a broader local collection.
- Era ranges are broad teaching/demo categories, not official classifications assigned by The Met.
- Colour is a text-based estimate. The Met's object metadata does not supply a normalized palette.
- Artist biographies are stored when supplied in `artistDisplayBio`. The API does not provide a full narrative biography for every artist.
- Search runs against SQLite, not the live Met API. This is what makes repeat searches fast and avoids a network request for every search.
- The artwork images remain hosted by The Met; this application stores their image URLs, not copies of the image files.

## Data source

The Metropolitan Museum of Art Collection API: https://metmuseum.github.io/

The Met describes its Open Access data and public-domain images as available for unrestricted use. The app checks `isPublicDomain` on each record before saving it. Please retain source attribution when presenting the project.
