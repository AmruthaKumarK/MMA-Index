from flask import Flask, jsonify, render_template, request

from database import get_stats, initialize_database, search_artworks

app = Flask(__name__)
initialize_database()


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok", "message": "Historical Art Index is running"})


@app.get("/api/stats")
def stats():
    return jsonify(get_stats())


@app.get("/api/artworks")
def artworks():
    q = request.args.get("q", "").strip()
    era = request.args.get("era", "").strip().lower()
    culture = request.args.get("culture", "").strip()
    color = request.args.get("color", "").strip().lower()
    medium = request.args.get("medium", "").strip()

    try:
        limit = min(max(int(request.args.get("limit", 24)), 1), 100)
        offset = max(int(request.args.get("offset", 0)), 0)
    except ValueError:
        return jsonify({"error": "limit and offset must be whole numbers"}), 400

    total, results = search_artworks(
        q=q, era=era, culture=culture, color=color, medium=medium,
        limit=limit, offset=offset
    )
    return jsonify({
        "total": total,
        "limit": limit,
        "offset": offset,
        "results": results
    })


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
