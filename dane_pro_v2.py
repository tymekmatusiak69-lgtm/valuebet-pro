import json
import os
import requests

PLIK_KURSY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "historia_kursow.json")
ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "")

def wczytaj_historie_kursow():
    if os.path.exists(PLIK_KURSY):
        try:
            with open(PLIK_KURSY, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def zapisz_historie_kursow(dane):
    try:
        with open(PLIK_KURSY, "w", encoding="utf-8") as f:
            json.dump(dane, f)
    except Exception:
        pass

def sprawdz_spadek_kursu(historia, event_id, k1, k2):
    """Wykrywa spadek kursu > 7% wzgledem kursu otwarcia (Dropping Odds)."""
    eid = str(event_id)
    if not k1 or not k2:
        return "", 0.0
    if eid not in historia:
        historia[eid] = {"k1": k1, "k2": k2}
        return "", 0.0

    stare = historia[eid]
    spadek1 = ((stare.get("k1", k1) - k1) / stare.get("k1", k1)) * 100 if stare.get("k1") else 0.0
    spadek2 = ((stare.get("k2", k2) - k2) / stare.get("k2", k2)) * 100 if stare.get("k2") else 0.0

    if spadek1 >= 7.0:
        return f"SPADEK KURSU NA 1 (-{round(spadek1, 1)}%)", round(spadek1, 1)
    if spadek2 >= 7.0:
        return f"SPADEK KURSU NA 2 (-{round(spadek2, 1)}%)", round(spadek2, 1)
    return "", 0.0

def pobierz_kontuzje_espn(sport_path, team_id):
    """Pobiera liczbe kontuzjowanych graczy (Out/Doubtful) i zwraca kare sily oraz opis."""
       _b = "".join(["https://", "site.api.", "espn", ".com/apis/site/v2/sports"])
    url = f"{_b}/{sport_path}/teams/{team_id}"
    out_gracze = []
    try:
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            injuries = res.json().get("team", {}).get("injuries", [])
            for inj in injuries:
                status = str(inj.get("status", "")).lower()
                if any(s in status for s in ["out", "doubtful", "ir", "suspended"]):
                    naz = inj.get("athlete", {}).get("displayName", "Gracz")
                    out_gracze.append(f"{naz} ({inj.get('status', 'Out')})")
    except Exception:
        pass

    ile = len(out_gracze)
    kara = min(0.14, ile * 0.025)
    opis = f"Absencje ({ile}): " + ", ".join(out_gracze[:4]) if out_gracze else "Brak kluczowych absencji"
    return kara, opis

def pobierz_kursy_the_odds_api(sport_key):
    """Opcjonalnie pobiera prawdziwe kursy z The Odds API jesli ustawiono klucz w Secrets."""
    if not ODDS_API_KEY:
        return {}
    wynik = {}
    try:
        url = f"https://the-odds-api.com{sport_key}/odds"
        params = {"apiKey": ODDS_API_KEY, "regions": "eu", "markets": "h2h,totals", "oddsFormat": "decimal"}
        res = requests.get(url, params=params, timeout=8)
        if res.status_code == 200:
            for ev in res.json():
                klucz = f"{ev.get('home_team', '')}_{ev.get('away_team', '')}".lower()
                buki = ev.get("bookmakers", [])
                if buki:
                    mk = buki[0].get("markets", [])
                    wynik[klucz] = mk
    except Exception:
        pass
    return wynik
