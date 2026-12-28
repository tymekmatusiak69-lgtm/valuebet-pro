from rynki_pro import pobierz_rynki_pro

def _pasek_formy(mecze):
    if not mecze:
        return "<span class='badge draw'>Brak danych</span>"
    out = []
    for m in mecze:
        kl = "win" if m["litera"] == "W" else ("draw" if m["litera"] == "R" else "loss")
        out.append(f"<span class='badge {kl}'>{m.get('opis', m.get('litera', ''))}</span>")
    return "".join(out)

def _w(mecz_c, nazwa, szansa, kurs=1.50):
    if szansa >= 80.0:
        kol, tag = "#10b981", " <span style='background:#10b981;color:#064e3b;padding:1px 5px;border-radius:4px;font-size:10px;font-weight:800;'>80%+</span>"
    elif szansa >= 65.0:
        kol, tag = "#38bdf8", ""
    else:
        kol, tag = "#cbd5e1", ""
    return f"<tr><td>{nazwa}{tag}</td><td><b style='color:{kol};'>{szansa}%</b></td><td><button class='btn-add sec' style='padding:3px 8px;' onclick='dodajDoKuponu(\"{mecz_c}\", \"{nazwa}\", {kurs}, {szansa})'>+ Kupon</button></td></tr>"

def _lista_80_rynkow(m, r, g_c, a_c, k1, kx, k2):
    p1x, px2, p12 = round(m["p1"] + m["px"], 1), round(m["p2"] + m["px"], 1), round(m["p1"] + m["p2"], 1)
    dnb1 = round((m["p1"] / max(1.0, m["p1"] + m["p2"])) * 100, 1)
    dnb2 = round(100.0 - dnb1, 1)
    return [
        (p1x, f"1X ({g_c})", 1.30), (px2, f"X2 ({a_c})", 1.30), (p12, "12 (Bez remisu)", 1.25),
        (dnb1, f"DNB 1 ({g_c})", 1.50), (dnb2, f"DNB 2 ({a_c})", 1.50),
        (m["p1"], f"1 ({g_c})", k1), (m["px"], "Remis X", kx), (m["p2"], f"2 ({a_c})", k2),
        (r["h_g_p25"], f"Handicap {g_c} +2.5", 1.15), (r["h_g_p15"], f"Handicap {g_c} +1.5", 1.30),
        (r["h_g_m15"], f"Handicap {g_c} -1.5", 2.40), (r["h_g_m25"], f"Handicap {g_c} -2.5", 4.20),
        (r["h_a_p25"], f"Handicap {a_c} +2.5", 1.18), (r["h_a_p15"], f"Handicap {a_c} +1.5", 1.35),
        (r["h_a_m15"], f"Handicap {a_c} -1.5", 2.50), (r["h_a_m25"], f"Handicap {a_c} -2.5", 4.50),
        (r["ov05"], "Over 0.5 gola", 1.07), (round(100 - r["ov05"], 1), "Under 0.5 gola (0:0)", 9.50),
        (r["ov15"], "Over 1.5 gola", 1.30), (round(100 - r["ov15"], 1), "Under 1.5 gola", 3.30),
        (r["ov25"], "Over 2.5 gola", 1.85), (round(100 - r["ov25"], 1), "Under 2.5 gola", 1.90),
        (r["ov35"], "Over 3.5 gola", 3.10), (round(100 - r["ov35"], 1), "Under 3.5 gola", 1.35),
        (r["ov45"], "Over 4.5 gola", 5.80), (round(100 - r["ov45"], 1), "Under 4.5 gola", 1.15),
        (r["ov55"], "Over 5.5 gola", 11.0), (round(100 - r["ov55"], 1), "Under 5.5 gola", 1.05),
        (r["g01"], "Przedzial goli: 0-1", 3.20), (r["g23"], "Przedzial goli: 2-3", 1.95),
        (r["g45"], "Przedzial goli: 4-5", 3.50), (r["g6p"], "Przedzial goli: 6+", 11.0),
        (r["parz"], "Liczba goli: Parzysta", 1.88), (r["nieparz"], "Liczba goli: Nieparzysta", 1.92),
    ]

def _lista_80_rynkow_cz2(r, g_c, a_c):
    return [
        (r["g_ov05"], f"{g_c}: Over 0.5 gola", 1.25), (round(100 - r["g_ov05"], 1), f"{g_c}: Under 0.5 gola", 3.60),
        (r["g_ov15"], f"{g_c}: Over 1.5 gola", 2.10), (round(100 - r["g_ov15"], 1), f"{g_c}: Under 1.5 gola", 1.65),
        (r["g_ov25"], f"{g_c}: Over 2.5 gola", 4.30), (r["g_cs"], f"{g_c}: Czyste konto TAK", 2.50),
        (r["a_ov05"], f"{a_c}: Over 0.5 gola", 1.30), (round(100 - r["a_ov05"], 1), f"{a_c}: Under 0.5 gola", 3.20),
        (r["a_ov15"], f"{a_c}: Over 1.5 gola", 2.30), (round(100 - r["a_ov15"], 1), f"{a_c}: Under 1.5 gola", 1.55),
        (r["a_ov25"], f"{a_c}: Over 2.5 gola", 4.80), (r["a_cs"], f"{a_c}: Czyste konto TAK", 2.80),
        (r["btts_tak"], "BTTS: Tak", 1.80), (r["btts_nie"], "BTTS: Nie", 1.90),
        (r["p1x_ov15"], "1X + Over 1.5 gola", 1.65), (r["px2_ov15"], "X2 + Over 1.5 gola", 1.65),
        (r["p1x_un35"], "1X + Under 3.5 gola", 1.70), (r["px2_un35"], "X2 + Under 3.5 gola", 1.75),
        (r["p1_ov15"], "1 + Over 1.5 gola", 2.15), (r["p2_ov15"], "2 + Over 1.5 gola", 2.25),
        (r["p1_btts"], "1 + BTTS Tak", 3.60), (r["p2_btts"], "2 + BTTS Tak", 3.80),
        (r["p1x_btts"], "1X + BTTS Tak", 2.20), (r["px2_btts"], "X2 + BTTS Tak", 2.30),
        (r["ov25_btts"], "Over 2.5 + BTTS Tak", 2.25),
        (r["p1_ht"], f"1. Polowa: 1 ({g_c})", 2.40), (r["px_ht"], "1. Polowa: Remis X", 2.15),
        (r["p2_ht"], f"1. Polowa: 2 ({a_c})", 2.60), (r["p1x_ht"], "1. Polowa: 1X", 1.25),
        (r["px2_ht"], "1. Polowa: X2", 1.30), (r["ov05_ht"], "1. Polowa: Over 0.5 gola", 1.40),
        (r["ov15_ht"], "1. Polowa: Over 1.5 gola", 2.75), (r["btts_ht"], "1. Polowa: BTTS Tak", 4.30),
        (r["p1_2h"], f"2. Polowa: 1 ({g_c})", 2.25), (r["px_2h"], "2. Polowa: Remis X", 2.40),
        (r["p2_2h"], f"2. Polowa: 2 ({a_c})", 2.45),
        (r["roz_ov75"], "Rozne: Over 7.5", 1.32), (r["roz_ov85"], "Rozne: Over 8.5", 1.50),
        (r["roz_ov95"], "Rozne: Over 9.5", 1.80), (r["roz_ov105"], "Rozne: Over 10.5", 2.25),
        (r["roz_ov115"], "Rozne: Over 11.5", 2.85),
        (r["kar_ov25"], "Kartki: Over 2.5", 1.35), (r["kar_ov35"], "Kartki: Over 3.5", 1.65),
        (r["kar_ov45"], "Kartki: Over 4.5", 2.15), (r["kar_ov55"], "Kartki: Over 5.5", 2.95),
        (r["strz_ov75"], "Strzaly celne: Over 7.5", 1.55), (r["strz_ov95"], "Strzaly celne: Over 9.5", 2.10)
    ]

def zbuduj_karte_meczu(m):
    g, a = m["gosp"], m["gosc"]
    g_c, a_c = g.replace("'", ""), a.replace("'", "")
    mecz_c = f"{g_c} vs {a_c}"
    uid = abs(hash(mecz_c + m["czas"])) % 1000000
    st_g, st_a = m["st_g"], m["st_a"]
    r = pobierz_rynki_pro(m["xg_g"], m["xg_a"], st_g, st_a, m["sedzia"])

    p1x, px2 = round(m["p1"] + m["px"], 1), round(m["p2"] + m["px"], 1)
    grac = m["has_vb"]
    kolor_ramki = "#10b981" if grac else "#475569"
    tlo_werd = "rgba(16,185,129,0.14)" if grac else "rgba(71,85,105,0.2)"
    ikona_werd = "ZALECANY TYP SNAJPER PRO (80%+)" if grac else "PONIZEJ PROGU 80% - LEPIEJ POMINAC"

    k = m.get("kursy") or {}
    k1, kx, k2 = k.get("k1") or 1.85, k.get("kx") or 3.30, k.get("k2") or 1.85
    sk_g_txt = ", ".join(m["sklad_g"][:11]) if m["sklad_g"] else "Oczekiwanie na sklady (ok. 60 min przed meczem)"
    sk_a_txt = ", ".join(m["sklad_a"][:11]) if m["sklad_a"] else "Oczekiwanie na sklady"
    ma_sklad = "1" if (m["sklad_g"] or m["sklad_a"]) else "0"
    pewniak = "1" if grac else "0"
    szukaj = f"{m['liga']} {g} {a} {'value pewniak' if grac else ''}".lower()

    pozycje = _lista_80_rynkow(m, r, g_c, a_c, k1, kx, k2) + _lista_80_rynkow_cz2(r, g_c, a_c)
    opcje_html = "".join([f"<option value='{sz}|{et}'>{et} ({sz}%)</option>" for sz, et, _ in pozycje])
    wiersze_all = "".join([_w(mecz_c, et, sz, kr) for sz, et, kr in pozycje])

    pelna_oferta = f"<details style='background:#0f172a;border:1px solid #38bdf8;border-radius:8px;padding:10px;margin-bottom:12px;'><summary style='cursor:pointer;font-weight:bold;color:#38bdf8;font-size:13px;'>PELNA OFERTA BUKMACHERSKA (80+ RYNKOW I DOKLADNE WYNIKI) &darr;</summary><div style='margin-top:10px;'><div style='font-size:11px;color:#cbd5e1;margin-bottom:8px;line-height:1.5;'><b>Top 8 Dokladnych Wynikow:</b> {r['cs_str']}</div><table class='comp-tbl'><tr><th>Rynek bukmacherski</th><th>Szansa</th><th>Akcja</th></tr>{wiersze_all}</table></div></details>"
    nag = f"<div class='match-header'><div><span class='league-badge'>{m['liga']}</span><b>{m['czas']}</b><span class='h2h-tag'>{m['h2h']}</span></div><span style='color:#94a3b8;'>Sedzia: <b>{m['sedzia']}</b></span></div>"
    werdykt_box = f"<div style='background:{tlo_werd};border:1px solid {kolor_ramki};border-radius:10px;padding:12px;margin-bottom:14px;'><div style='font-size:11px;font-weight:bold;color:{kolor_ramki};'>{ikona_werd}</div><div style='font-size:16px;font-weight:800;margin:4px 0;color:#fff;'>{m['werdykt']}</div></div>"
    druzyny = f"<div class='teams-row'><div class='team'><div class='team-name'>{g}</div><div class='team-record'>Bilans: {m['bil_g']} | xG: <b>{m['xg_g']}</b></div><div class='team-prob'>{m['p1']}%</div></div><div class='draw-box'><div class='draw-lbl'>REMIS (X)</div><div class='draw-prob'>{m['px']}%</div></div><div class='team'><div class='team-name'>{a}</div><div class='team-record'>Bilans: {m['bil_a']} | xG: <b>{m['xg_a']}</b></div><div class='team-prob'>{m['p2']}%</div></div></div><div class='progress-bar'><div class='p-home' style='width:{m['p1']}%;'></div><div class='p-draw' style='width:{m['px']}%;'></div><div class='p-away' style='width:{m['p2']}%;'></div></div>"
    detale_tbl = f"<table class='comp-tbl'><tr><th>Statystyka</th><th>{g}</th><th>{a}</th></tr><tr><td>Srednia goli (Dom / Wyj)</td><td>Zd: <b>{st_g['sez_dom_zd']}</b> | Str: <b>{st_g['sez_dom_st']}</b></td><td>Zd: <b>{st_a['sez_wyj_zd']}</b> | Str: <b>{st_a['sez_wyj_st']}</b></td></tr><tr><td>Forma (ost. 5)</td><td>{_pasek_formy(st_g['mecze'])}</td><td>{_pasek_formy(st_a['mecze'])}</td></tr></table><div class='lineup-box'><b>Sklady:</b><br><span style='color:#94a3b8;'>{g}:</span> {sk_g_txt}<br><span style='color:#94a3b8;'>{a}:</span> {sk_a_txt}</div>"
    kalkulator = f"<div class='market-box'><b style='color:#38bdf8;'>Sprawdz kurs z Superbet:</b> <select id='sel-{uid}' style='background:#1e293b;color:#fff;max-width:210px;' onchange='sprawdzVB({uid})'>{opcje_html}</select> Kurs: <input type='number' id='kurs-{uid}' step='0.05' placeholder='1.50' style='width:60px;background:#1e293b;color:#fff;' oninput='sprawdzVB({uid})'> <span id='wynik-{uid}' style='font-weight:bold;'></span> <button class='btn-add' onclick='dodajZKalkulatora({uid}, \"{mecz_c}\")'>+ Na kupon</button></div>"
    stopka = f"<div class='card-footer'><div class='add-group'><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"1X: {g_c}\", 1.30, {p1x})'>+ 1X ({p1x}%)</button><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"X2: {a_c}\", 1.30, {px2})'>+ X2 ({px2}%)</button><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"Over 1.5\", 1.30, {r['ov15']})'>+ Ov 1.5 ({r['ov15']}%)</button></div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet &nearr;</a></div>"

    return f"<div class='card {'card-vb' if grac else ''}' data-sport='pilka' data-search='{szukaj}' data-vb='{'1' if grac else '0'}' data-sklad='{ma_sklad}' data-pewniak='{pewniak}'>{nag}{werdykt_box}{druzyny}{pelna_oferta}{detale_tbl}{kalkulator}{stopka}</div>"
