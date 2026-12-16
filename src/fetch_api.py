import json
import os
import time
from datetime import date
from pathlib import Path
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
REFERENCE_PATH = BASE_DIR / "data" / "reference" / "manual_metadata.csv"
RAW_SNAPSHOT_PATH = BASE_DIR / "data" / "raw" / "api_snapshot.json"
TIMEOUT = 15


def fetch_steam_metrics(app_id):
    result = {}
    details_url = "https://store.steampowered.com/api/appdetails"
    reviews_url = f"https://store.steampowered.com/appreviews/{app_id}"

    try:
        resp = requests.get(details_url, params={"appids": app_id, "l": "english"}, timeout=TIMEOUT)
        resp.raise_for_status()
        payload = resp.json().get(str(app_id), {})
        if payload.get("success"):
            data = payload.get("data", {})
            mc = data.get("metacritic", {}).get("score")
            if mc is not None:
                result["metacritic_score"] = int(mc)
    except requests.RequestException:
        pass

    try:
        resp = requests.get(
            reviews_url,
            params={"json": 1, "language": "all", "purchase_type": "all", "num_per_page": 0},
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        summary = resp.json().get("query_summary", {})
        total = summary.get("total_reviews", 0)
        positive = summary.get("total_positive", 0)
        if total > 0:
            result["ratings_count"] = int(total)
            result["user_rating"] = round((positive / total) * 10, 1)
    except requests.RequestException:
        pass

    return result


def fetch_rawg_metrics(slug, api_key):
    if not api_key or not slug:
        return {}
    url = f"https://api.rawg.io/api/games/{slug}"
    try:
        resp = requests.get(url, params={"key": api_key}, timeout=TIMEOUT)
        if resp.status_code != 200:
            return {}
        data = resp.json()
        metrics = {}
        if data.get("metacritic") is not None:
            metrics["metacritic_score"] = int(data["metacritic"])
        if data.get("rating") is not None and data.get("rating") > 0:
            metrics["user_rating"] = round(float(data["rating"]) * 2, 1)
        if data.get("ratings_count"):
            metrics["ratings_count"] = int(data["ratings_count"])
        if data.get("playtime"):
            metrics["playtime_hours"] = float(data["playtime"])
        return metrics
    except requests.RequestException:
        return {}


def fetch_wikidata_series():
    endpoint = "https://query.wikidata.org/sparql"
    query = """
    SELECT ?item ?itemLabel ?pubDate WHERE {
      ?item wdt:P179 wd:Q220260 .
      OPTIONAL { ?item wdt:P577 ?pubDate . }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
    }
    """
    headers = {"User-Agent": "ResidentEvilDatasetBot/1.0", "Accept": "application/sparql-results+json"}
    try:
        resp = requests.get(endpoint, params={"query": query}, headers=headers, timeout=TIMEOUT)
        resp.raise_for_status()
        bindings = resp.json().get("results", {}).get("bindings", [])
        records = {}
        for row in bindings:
            qid = row["item"]["value"].rsplit("/", 1)[-1]
            pub = row.get("pubDate", {}).get("value", "")[:10]
            if qid not in records or (pub and pub < records[qid]):
                records[qid] = pub
        return records
    except requests.RequestException:
        return {}


def fetch_igdb_metrics(title, client_id, access_token):
    if not client_id or not access_token:
        return {}
    url = "https://api.igdb.com/v4/games"
    headers = {
        "Client-ID": client_id,
        "Authorization": f"Bearer {access_token}",
    }
    escaped = title.replace('"', "")
    body = f'search "{escaped}"; fields name,aggregated_rating,rating,total_rating_count; limit 1;'
    try:
        resp = requests.post(url, headers=headers, data=body, timeout=TIMEOUT)
        if resp.status_code != 200:
            return {}
        items = resp.json()
        if not items:
            return {}
        item = items[0]
        metrics = {}
        if item.get("aggregated_rating") is not None:
            metrics["metacritic_score"] = int(round(item["aggregated_rating"]))
        if item.get("rating") is not None:
            metrics["user_rating"] = round(float(item["rating"]) / 10, 1)
        if item.get("total_rating_count"):
            metrics["ratings_count"] = int(item["total_rating_count"])
        return metrics
    except requests.RequestException:
        return {}


def collect_all(delay=0.35):
    ref_df = pd.read_csv(REFERENCE_PATH)
    existing = {}
    if RAW_SNAPSHOT_PATH.exists():
        with open(RAW_SNAPSHOT_PATH, "r", encoding="utf-8") as f:
            existing = json.load(f).get("games", {})

    rawg_key = os.getenv("RAWG_API_KEY", "").strip()
    igdb_client_id = os.getenv("IGDB_CLIENT_ID", "").strip()
    igdb_token = os.getenv("IGDB_ACCESS_TOKEN", "").strip()

    wikidata_dates = fetch_wikidata_series()
    updated = {}

    for _, row in ref_df.iterrows():
        gid = row["game_id"]
        entry = dict(existing.get(gid, {}))

        if pd.notna(row["steam_app_id"]):
            steam_data = fetch_steam_metrics(int(row["steam_app_id"]))
            entry.update({k: v for k, v in steam_data.items() if v is not None})
            time.sleep(delay)

        if rawg_key and pd.notna(row["rawg_slug"]):
            rawg_data = fetch_rawg_metrics(str(row["rawg_slug"]), rawg_key)
            for k, v in rawg_data.items():
                if entry.get(k) is None and v is not None:
                    entry[k] = v
            time.sleep(delay)

        if igdb_client_id and igdb_token:
            igdb_data = fetch_igdb_metrics(str(row["title"]), igdb_client_id, igdb_token)
            for k, v in igdb_data.items():
                if entry.get(k) is None and v is not None:
                    entry[k] = v
            time.sleep(delay)

        qid = row["wikidata_qid"]
        if pd.notna(qid) and str(qid) in wikidata_dates:
            entry["wikidata_release_date"] = wikidata_dates[str(qid)]

        updated[gid] = entry

    payload = {
        "collected_at": date.today().isoformat(),
        "sources": ["Steam Store API", "RAWG API", "Wikidata SPARQL", "IGDB API"],
        "games": updated,
    }
    RAW_SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(RAW_SNAPSHOT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return payload
