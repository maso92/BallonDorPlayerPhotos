import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ.get("API_FOOTBALL_KEY", "").strip()
SEASON = os.environ.get("SEASON", "2026").strip()
BASE_URL = "https://v3.football.api-sports.io"

# Remplace 0 par les vrais IDs API-Football v3 (ex: 2 ou 3 joueurs pour tester)
PLAYERS = {
   "bellingham": {"api_id": 129718, "name": "Jude Bellingham"},
    "cubarsi": {"api_id": 0, "name": "Pau Cubarsí"},
    "cucurella": {"api_id": 0, "name": "Marc Cucurella"},
    "dembele": {"api_id": 0, "name": "Ousmane Dembélé"},
    "luis_diaz": {"api_id": 0, "name": "Luis Díaz"},
    "bruno_fernandes": {"api_id": 0, "name": "Bruno Fernandes"},
    "gabriel": {"api_id": 0, "name": "Gabriel Magalhães"},
    "haaland": {"api_id": 0, "name": "Erling Haaland"},
    "hakimi": {"api_id": 0, "name": "Achraf Hakimi"},
    "kane": {"api_id": 0, "name": "Harry Kane"},
    "kvaratskhelia": {"api_id": 0, "name": "Khvicha Kvaratskhelia"},
    "yamal": {"api_id": 0, "name": "Lamine Yamal"},
    "mane": {"api_id": 0, "name": "Sadio Mané"},
    "marquinhos": {"api_id": 0, "name": "Marquinhos"},
    "lautaro_martinez": {"api_id": 0, "name": "Lautaro Martínez"},
    "mbappe": {"api_id": 0, "name": "Kylian Mbappé"},
    "nuno_mendes": {"api_id": 0, "name": "Nuno Mendes"},
    "messi": {"api_id": 0, "name": "Lionel Messi"},
    "joao_neves": {"api_id": 0, "name": "João Neves"},
    "michael_olise": {"api_id": 0, "name": "Michael Olise"},
    "willian_pacho": {"api_id": 0, "name": "Willian Pacho"},
    "julian_quinones": {"api_id": 0, "name": "Julián Quiñones"},
    "declan_rice": {"api_id": 0, "name": "Declan Rice"},
    "rodri": {"api_id": 0, "name": "Rodri"},
    "fabian_ruiz": {"api_id": 0, "name": "Fabián Ruiz"},
    "william_saliba": {"api_id": 0, "name": "William Saliba"},
    "ferran_torres": {"api_id": 0, "name": "Ferran Torres"},
    "upamecano": {"api_id": 0, "name": "Dayot Upamecano"},
    "vinicius": {"api_id": 0, "name": "Vinícius Júnior"},
    "vitinha": {"api_id": 0, "name": "Vitinha"},
}


def fetch_player_season(api_id: int, season: str) -> dict | None:
    query = urllib.parse.urlencode({"id": api_id, "season": season})
    url = f"{BASE_URL}/players?{query}"
    req = urllib.request.Request(
        url,
        headers={
            "x-apisports-key": API_KEY,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"[WARN] Erreur réseau pour id={api_id}: {exc}")
        return None

    errors = data.get("errors")
    if errors:
        print(f"[WARN] API errors pour id={api_id}: {errors}")
        return None

    items = data.get("response") or []
    if not items:
        return None

    entry = items[0]
    player_info = entry.get("player") or {}
    stats_list = entry.get("statistics") or []

    club = ""
    position = player_info.get("position") or ""
    appearances = 0
    goals = 0
    assists = 0
    ratings = []

    for st in stats_list:
        team = (st.get("team") or {}).get("name")
        if team and not club:
            club = team

        games = st.get("games") or {}
        if not position and games.get("position"):
            position = games.get("position")
        appearances += int(games.get("appearences") or 0)

        rating_raw = games.get("rating")
        if rating_raw:
            try:
                ratings.append(float(rating_raw))
            except ValueError:
                pass

        goals_obj = st.get("goals") or {}
        goals += int(goals_obj.get("total") or 0)
        assists += int(goals_obj.get("assists") or 0)

    avg_rating = f"{sum(ratings) / len(ratings):.2f}" if ratings else "-"

    return {
        "club": club,
        "position": position,
        "appearances": appearances,
        "goals": goals,
        "assists": assists,
        "rating": avg_rating,
    }


def main() -> None:
    if not API_KEY:
        raise RuntimeError("API_FOOTBALL_KEY manquante")

    active_players = [(pid, meta) for pid, meta in PLAYERS.items() if meta.get("api_id")]
    output_players = {}
    fetched_count = 0

    for idx, (player_id, meta) in enumerate(active_players):
        api_id = int(meta["api_id"])
        stat = fetch_player_season(api_id, SEASON)
        if stat:
            output_players[player_id] = stat
            fetched_count += 1
            print(f"[OK] {meta['name']} -> {stat}")
        else:
            print(f"[SKIP] Pas de stats pour {meta['name']} (id={api_id})")

        if idx < len(active_players) - 1:
            time.sleep(7)

    if fetched_count == 0:
        print("[ABORT] Aucune stat récupérée, stats.json non modifié.")
        return

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "seasonLabel": SEASON,
        "source": "API-Football v3 (cached via GitHub Actions)",
        "players": output_players,
    }

    with open("stats.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"[DONE] stats.json mis à jour ({fetched_count} joueurs).")


if __name__ == "__main__":
    main()
