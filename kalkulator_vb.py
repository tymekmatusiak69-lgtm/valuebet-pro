from rynki_pro import oblicz_wszystkie_rynki

def buduj_kalkulator_druzyny(m):
    mecz_nazwa = f"{m['gosp']} vs {m['gosc']}".replace("'", "")
    dane_r = oblicz_wszystkie_rynki(m)
    uid = abs(hash(mecz_nazwa + m["czas"])) % 1000000

    html = f"""
    <div style='background:#0f172a;border:1px dashed #475569;border-radius:8px;padding:10px 12px;margin-bottom:12px;font-size:12px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;'>
        <b style='color:#38bdf8;'>Sprawdz kurs z Superbet (Wszystkie rynki):</b>
        <select id='sel-{uid}' style='background:#1e293b;color:#fff;border:1px solid #475569;border-radius:4px;padding:4px;max-width:310px;' onchange='sprawdzVB({uid})'>{dane_r['opcje_html']}</select>
        <span>Kurs: <input type='number' id='kurs-{uid}' step='0.05' placeholder='np. 1.85' style='width:65px;background:#1e293b;color:#fff;border:1px solid #475569;border-radius:4px;padding:4px;' oninput='sprawdzVB({uid})'></span>
        <span id='wynik-{uid}' style='font-weight:bold;color:#94a3b8;'>Wpisz kurs, aby policzyc EV</span>
        <button class='btn-add' style='padding:4px 8px;' onclick="dodajZKalkulatora({uid}, '{mecz_nazwa}')">+ Na kupon</button>
    </div>
    """
    return html, dane_r