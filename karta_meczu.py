from matematyka import poisson_over
from rynki_pro import pobierz_rynki_pro

def _pasek_formy(mecze):
    if not mecze:
        return "<span class='badge draw'>Brak danych</span>"
    out = []
    for m in mecze:
        kl = "win" if m["litera"] == "W" else ("draw" if m["litera"] == "R" else "loss")
        out.append(f"<span class='badge {kl}'>{m.get('opis', m.get('litera', ''))}</span>")
    return "".join(out)

def _opcje_kalkulatora(m, rynki):
    g, a = m["gosp"].replace("'", ""), m["gosc"].replace("'", "")
    p1x, px2 = round(m["p1"] + m["px"], 1), round(m["p2"] + m["px"], 1)
    pov15 = poisson_over(m["xg_g"] + m["xg_a"], 1.5) or 0.0
    un35 = round(100.0 - (poisson_over(m["xg_g"] + m["xg_a"], 3.5) or 0.0), 1)
    lista = [
        (p1x, f"Podwojna szansa 1X ({g})"),
        (px2, f"Podwojna szansa X2 ({a})"),
        (pov15, "Over 1.5 gola w meczu"),
        (un35, "Under 3.5 gola w meczu"),
        (m["p1"], f"Wygrana 1: {g}"),
        (m["p2"], f"Wygrana 2: {a}"),
        (rynki["btts_tak"], "BTTS: Tak"),
        (rynki["roz_over95"], "Rzuty rozne: Over 9.5"),
        (rynki["kar_over35"], "Kartki: Over 3.5"),
    ]
    return "".join([f"<option value='{sz}|{et}'>{et} ({sz}%)</option>" for sz, et in lista if sz])

def zbuduj_karte_meczu(m):
    g, a = m["gosp"], m["gosc"]
    g_c, a_c = g.replace("'", ""), a.replace("'", "")
    mecz_c = f"{g_c} vs {a_c}"
    uid = abs(hash(mecz_c + m["czas"])) % 1000000
    st_g, st_a = m["st_g"], m["st_a"]
    rynki = pobierz_rynki_pro(m["xg_g"], m["xg_a"], st_g, st_a, m["sedzia"])

    p1x = round(m["p1"] + m["px"], 1)
    px2 = round(m["p2"] + m["px"], 1)
    pov15 = poisson_over(m["xg_g"] + m["xg_a"], 1.5) or 0.0
    un35 = round(100.0 - (poisson_over(m["xg_g"] + m["xg_a"], 3.5) or 0.0), 1)
    suma_xg = round(m["xg_g"] + m["xg_a"], 2)

    grac = m["has_vb"]
    kolor_ramki = "#10b981" if grac else "#475569"
    tlo_werd = "rgba(16,185,129,0.14)" if grac else "rgba(71,85,105,0.2)"
    ikona_werd = "ZALECANY TYP PRO" if grac else "MECZ RYZYKOWNY - LEPIEJ POMINAC"

    powody = []
    if suma_xg >= 2.6:
        powody.append(f"Wysoki potencjal bramkowy (xG: {suma_xg})")
    if st_g.get("zmeczenie"):
        powody.append(f"Zmeczenie gospodarzy ({g})")
    if st_a.get("zmeczenie"):
        powody.append(f"Zmeczenie gosci ({a})")
    if m["sklad_g"] or m["sklad_a"]:
        powody.append("Oficjalne sklady potwierdzone")
    if not powody:
        powody.append(f"Srednia goli: {g} ({st_g['sez_dom_zd']} dom) vs {a} ({st_a['sez_wyj_zd']} wyj)")
    opis_powod = " | ".join(powody)

    k = m.get("kursy") or {}
    k1, kx, k2 = k.get("k1") or 1.85, k.get("kx") or 3.30, k.get("k2") or 1.85
    sk_g_txt = ", ".join(m["sklad_g"][:11]) if m["sklad_g"] else "Oczekiwanie na sklady (ok. 60 min przed meczem)"
    sk_a_txt = ", ".join(m["sklad_a"][:11]) if m["sklad_a"] else "Oczekiwanie na sklady"
    ma_sklad = "1" if (m["sklad_g"] or m["sklad_a"]) else "0"
    pewniak = "1" if max(p1x, px2, pov15) >= 75.0 else "0"
    szukaj = f"{m['liga']} {g} {a} {'value pewniak' if grac else ''}".lower()

    nag = f"<div class='match-header'><div><span class='league-badge'>{m['liga']}</span><b>{m['czas']}</b><span class='h2h-tag'>{m['h2h']}</span></div><span style='color:#94a3b8;'>Sedzia: <b>{m['sedzia']}</b></span></div>"
    werdykt_box = f"<div style='background:{tlo_werd};border:1px solid {kolor_ramki};border-radius:10px;padding:12px;margin-bottom:14px;'><div style='font-size:11px;font-weight:bold;color:{kolor_ramki};'>{ikona_werd}</div><div style='font-size:16px;font-weight:800;margin:4px 0;color:#fff;'>{m['werdykt']}</div><div style='font-size:12px;color:#cbd5e1;'>{opis_powod}</div></div>"
    druzyny = f"<div class='teams-row'><div class='team'><div class='team-name'>{g}</div><div class='team-record'>Bilans: {m['bil_g']} | xG: <b>{m['xg_g']}</b></div><div class='team-prob'>{m['p1']}%</div></div><div class='draw-box'><div class='draw-lbl'>REMIS (X)</div><div class='draw-prob'>{m['px']}%</div></div><div class='team'><div class='team-name'>{a}</div><div class='team-record'>Bilans: {m['bil_a']} | xG: <b>{m['xg_a']}</b></div><div class='team-prob'>{m['p2']}%</div></div></div><div class='progress-bar'><div class='p-home' style='width:{m['p1']}%;'></div><div class='p-draw' style='width:{m['px']}%;'></div><div class='p-away' style='width:{m['p2']}%;'></div></div>"
    bezpieczne_tbl = f"<div style='font-size:12px;font-weight:bold;color:#38bdf8;margin-bottom:6px;'>BEZPIECZNE RYNKI (WYSOKA SKUTECZNOSC):</div><table class='comp-tbl'><tr><th>Rynek</th><th>Szansa modelu</th><th>Szybka akcja</th></tr><tr><td><b>1X</b> ({g_c} lub remis)</td><td><b style='color:#10b981;font-size:14px;'>{p1x}%</b></td><td><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"1X: {g_c}\", 1.35, {p1x})'>+ Kupon</button></td></tr><tr><td><b>X2</b> ({a_c} lub remis)</td><td><b style='color:#10b981;font-size:14px;'>{px2}%</b></td><td><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"X2: {a_c}\", 1.35, {px2})'>+ Kupon</button></td></tr><tr><td><b>Over 1.5 gola</b> w meczu</td><td><b style='color:#10b981;font-size:14px;'>{pov15}%</b></td><td><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"Over 1.5 gola\", 1.32, {pov15})'>+ Kupon</button></td></tr><tr><td><b>Under 3.5 gola</b> w meczu</td><td><b>{un35}%</b></td><td><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"Under 3.5 gola\", 1.35, {un35})'>+ Kupon</button></td></tr></table>"
    detale_tbl = f"<table class='comp-tbl'><tr><th>Statystyka</th><th>{g}</th><th>{a}</th></tr><tr><td>Srednia goli (Dom / Wyj)</td><td>Zd: <b>{st_g['sez_dom_zd']}</b> | Str: <b>{st_g['sez_dom_st']}</b></td><td>Zd: <b>{st_a['sez_wyj_zd']}</b> | Str: <b>{st_a['sez_wyj_st']}</b></td></tr><tr><td>BTTS / Rozne / Kartki</td><td colspan='2'>BTTS Tak: <b>{rynki['btts_tak']}%</b> | Rozne Ov 9.5: <b>{rynki['roz_over95']}%</b> | Kartki Ov 3.5: <b>{rynki['kar_over35']}%</b></td></tr><tr><td>Forma (ost. 5)</td><td>{_pasek_formy(st_g['mecze'])}</td><td>{_pasek_formy(st_a['mecze'])}</td></tr></table><div class='lineup-box'><b>Sklady:</b><br><span style='color:#94a3b8;'>{g}:</span> {sk_g_txt}<br><span style='color:#94a3b8;'>{a}:</span> {sk_a_txt}</div>"
    kalkulator = f"<div class='market-box'><b style='color:#38bdf8;'>Sprawdz kurs z Superbet:</b> <select id='sel-{uid}' style='background:#1e293b;color:#fff;max-width:210px;' onchange='sprawdzVB({uid})'>{_opcje_kalkulatora(m, rynki)}</select> Kurs: <input type='number' id='kurs-{uid}' step='0.05' placeholder='1.40' style='width:60px;background:#1e293b;color:#fff;' oninput='sprawdzVB({uid})'> <span id='wynik-{uid}' style='font-weight:bold;'></span> <button class='btn-add' onclick='dodajZKalkulatora({uid}, \"{mecz_c}\")'>+ Na kupon</button></div>"
    stopka = f"<div class='card-footer'><div class='add-group'><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"1: {g_c}\", {k1}, {m['p1']})'>+ 1 (@{k1})</button><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"X\", {kx}, {m['px']})'>+ X (@{kx})</button><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"2: {a_c}\", {k2}, {m['p2']})'>+ 2 (@{k2})</button></div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet &nearr;</a></div>"

    return f"<div class='card {'card-vb' if grac else ''}' data-sport='pilka' data-search='{szukaj}' data-vb='{'1' if grac else '0'}' data-sklad='{ma_sklad}' data-pewniak='{pewniak}'>{nag}{werdykt_box}{druzyny}{bezpieczne_tbl}{detale_tbl}{kalkulator}{stopka}</div>"
