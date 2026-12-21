import json
import os
import requests

# Wklej tutaj swój skopiowany adres URL webhooka z Discorda
DISCORD_WEBHOOK = "https://discord.com/api/webhooks/1583426986334748812/8HaID8qYngJI5aev5QWpuhCume4o586Itj9-NTbvslHgK2yXh0RHW-Ttjd7cnPiWKhlY"

PLIK_WYSLANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyslane_alerty.json")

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

def wyslij_alerty_na_telefon(analizy):
    if not DISCORD_WEBHOOK.startswith("http"):
        return

    wyslane = _wczytaj_wyslane()
    nowe_wyslane = False

    for m in analizy:
        # Wysyłamy powiadomienie tylko przy wyraźnym Valuebecie (EV >= 4%)
        if not m.get("has_vb") or m.get("best_ev",0) <4.0:
            continue

        klucz = f"{m['event_id']}_{m['werdykt']}"
        if klucz in wyslane:
            continue

        k = m.get("kursy") or {}
        kursy_txt = f"1: **@{k.get('k1','-')}** | X: **@{k.get('kx','-')}** | 2: **@{k.get('k2','-')}**"
        sklad_info = "✅ Potwierdzone składy" if (m.get("sklad_g") or m.get("sklad_a")) else "⏳ Oczekiwanie na składy"

        payload = {
            "username": "System Valuebet PRO",
            "embeds": [{
                "title": f"🔥 VALUEBET +{m['best_ev']}% | {m['gosp']} vs {m['gosc']}",
                "description": f"**Liga:** {m['liga']}\n**Czas:** {m['czas']}\n**Status:** {sklad_info}",
                "color": 1096065,
                "fields": [
                    {"name": "Typ modelu", "value": m["werdykt"], "inline": True},
                    {"name": "Kursy rynkowe", "value": kursy_txt, "inline": True}
                ]
            }]
        }

        try:
            res = requests.post(DISCORD_WEBHOOK, json=payload, timeout=8)
            if res.status_code in (200, 204):
                wyslane.add(klucz)
                nowe_wyslane = True
                print(f"[DISCORD ALERT] {m['gosp']} vs {m['gosc']} (+{m['best_ev']}%)")
        except Exception as e:
            print("Blad Discord:", e)

    if nowe_wyslane:
        _zapisz_wyslane(wyslane)