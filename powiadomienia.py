import json
import os
import requests

DISCORD_WEBHOOK = "https://discord.com/api/webhooks/1583426986334748812/8HaID8qYngJI5aev5QWpuhCume4o586Itj9-NTbvslHgK2yXh0RHW-Ttjd7cnPiWKhlY"

PLIK_WYSLANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyslane_alerty.json")
LINK_PANEL = "https://github.io"

def _wczytaj_wyslane():
    if os.path.exists(PLIK_WYSLANE):
        try:
            with open(PLIK_WYSLANE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            pass
    return set()

def _zapisz_wyslane(zbior):
    try:
        with open(PLIK_WYSLANE, "w", encoding="utf-8") as f:
            json.dump(list(zbior), f)
    except Exception:
        pass

def wyslij_alerty_na_telefon(analizy, piec_kuponow=None):
    if not DISCORD_WEBHOOK.startswith("http") or not piec_kuponow:
        return

    wyslane = _wczytaj_wyslane()
    podpis_kuponow = "_".join([t["mecz"] + t["typ"] for _, zd in piec_kuponow[:2] for t in zd])
    if podpis_kuponow in wyslane:
        return

    pola = []
    for tytul, zdarzenia in piec_kuponow:
        ako, sz_all, linie = 1.0, 1.0, []
        for idx, t in enumerate(zdarzenia, 1):
            ako *= float(t.get("kurs", 1.30))
            sz_all *= (float(t.get("szansa", 80.0)) / 100.0)
            ik = "🏀" if t.get("sport") == "nba" else "⚽"
            linie.append(f"**{idx}. {ik} {t['mecz']}**\n└ {t['typ']} (@{t['kurs']})")
        ako_r, sz_r = round(ako, 2), round(sz_all * 100, 1)
        pola.append({
            "name": f"🎫 {tytul} | AKO: {ako_r} (Szansa: {sz_r}%)",
            "value": "\n".join(linie),
            "inline": False
        })

    payload = {
        "username": "Snajper 80%+ PRO",
        "embeds": [{
            "title": "🎯 5 GOTOWYCH KUPONÓW SNAJPER PRO (80%+)",
            "url": LINK_PANEL,
            "description": f"👉 **[OTWÓRZ PEŁNY PANEL I KALKULATOR NA TELEFONIE]({LINK_PANEL})**",
            "color": 1096065,
            "fields": pola
        }]
    }

    try:
        res = requests.post(DISCORD_WEBHOOK, json=payload, timeout=10)
        if res.status_code in (200, 204):
            wyslane.add(podpis_kuponow)
            _zapisz_wyslane(wyslane)
    except Exception:
        pass
