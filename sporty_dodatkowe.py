import math
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from matematyka import poisson_over, oblicz_ev
from dane_pro_v2 import pobierz_kontuzje_espn, sprawdz_spadek_kursu

STREFACZASOWA_PL = ZoneInfo("Europe/Warsaw")
_BASE = "".join(["https://", "site.api.", "espn", ".com/apis/site/v2/sports"])
NHL_URL = f"{_BASE}/hockey/nhl"
TENIS_URLS = [("ATP", f"{_BASE}/tennis/atp"), ("WTA", f"{_BASE}/tennis/wta")]

def _dane_nhl_druzyna(team_id, dt_meczu):
    zd, st, ost5, b2b = [], [], [], False
    try:
        res = requests.get(f"{NHL_URL}/teams/{team_id}/schedule", timeout=6)
        if res.status_code == 200:
            for ev in res.json().get("events", []):
                komp = ev.get("competitions", [{}])[0]
                if not komp.get("status", {}).get("type", {}).get("completed", False):
                    continue
                dr = komp.get("competitors", [])
                if len(dr) != 2:
                    continue
                m = next((d for d in dr if str(d["team"]["id"]) == str(team_id)), None)
                r = next((d for d in dr if str(d["team"]["id"]) != str(team_id)), None)
                if m and r:
                    gm = int(float(m.get("score", {}).get("value", 0) if isinstance(m.get("score"), dict) else (m.get("score") or 0)))
                    gr = int(float(r.get("score", {}).get("value", 0) if isinstance(r.get("score"), dict) else (r.get("score") or 0)))
                    zd.append(gm); st.append(gr)
                    lit = "W" if gm > gr else "P"
                    ost5.append({"lit": lit, "date": ev.get("date", ""), "opis": f"{lit} {gm}:{gr} vs {r['team'].get('abbreviation', 'NHL')}"})
    except Exception:
        pass

    ost5 = ost5[-5:]
    if ost5 and dt_meczu:
        try:
            last_dt = datetime.fromisoformat(ost5[-1]["date"].replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
            if (dt_meczu - last_dt).total_seconds() <= 90000:
                b2b = True
        except Exception:
            pass
    sr_zd = round(sum(zd[-12:]) / len(zd[-12:]), 2) if zd else 3.05
    sr_st = round(sum(st[-12:]) / len(st[-12:]), 2) if st else 3.05
    return {"sr_zd": sr_zd, "sr_st": sr_st, "mecze": ost5, "b2b": b2b}

def pobierz_nhl(dzis_dt, historia_kursow):
    karty, typy_nhl, licznik = [], [], 0
    dni = [(dzis_dt + timedelta(days=i)).strftime("%Y%m%d") for i in range(3)]
    widziane = set()

    for d_str in dni:
        try:
            res = requests.get(f"{NHL_URL}/scoreboard", params={"dates": d_str}, timeout=8)
            if res.status_code != 200:
                continue
            for ev in res.json().get("events", []):
                eid = ev.get("id", "")
                if eid in widziane or ev.get("status", {}).get("type", {}).get("state", "") != "pre":
                    continue
                widziane.add(eid)
                dt_pl = datetime.fromisoformat(ev.get("date", "").replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
                c_str = dt_pl.strftime("%d.%m.%Y godz. %H:%M")
                komp = ev.get("competitions", [{}])[0]
                dr = komp.get("competitors", [])
                if len(dr) != 2:
                    continue
                gosp = next((d for d in dr if d.get("homeAway") == "home"), dr[0])
                gosc = next((d for d in dr if d.get("homeAway") == "away"), dr[1])
                g_id, g_naz = gosp["team"]["id"], gosp["team"]["displayName"]
                a_id, a_naz = gosc["team"]["id"], gosc["team"]["displayName"]
                bil_g = gosp.get("records", [{}])[0].get("summary", "-")
                bil_a = gosc.get("records", [{}])[0].get("summary", "-")

                sg, sa = _dane_nhl_druzyna(g_id, dt_pl), _dane_nhl_druzyna(a_id, dt_pl)
                kara_g, abs_g = pobierz_kontuzje_espn("hockey/nhl", g_id)
                kara_a, abs_a = pobierz_kontuzje_espn("hockey/nhl", a_id)

                xg_g = round(((sg["sr_zd"] + sa["sr_st"]) / 2.0) * 1.05 * (1.0 - kara_g) * (0.93 if sg["b2b"] else 1.0), 2)
                xg_a = round(((sa["sr_zd"] + sg["sr_st"]) / 2.0) * 0.95 * (1.0 - kara_a) * (0.93 if sa["b2b"] else 1.0), 2)

                p1_reg, px_reg, p2_reg, h_g_m15, h_a_m15 = 0.0, 0.0, 0.0, 0.0, 0.0
                for g in range(10):
                    pg = (xg_g**g * math.exp(-xg_g)) / math.factorial(g)
                    for a in range(10):
                        pa = (xg_a**a * math.exp(-xg_a)) / math.factorial(a)
                        pr = pg * pa
                        if g > a: p1_reg += pr
                        elif g == a: px_reg += pr
                        else: p2_reg += pr
                        if (g - a) >= 2: h_g_m15 += pr
                        if (a - g) >= 2: h_a_m15 += pr
                                            p1_60, px_60, p2_60 = round(p1_reg * 100, 1), round(px_reg * 100, 1), round(p2_reg * 100, 1)
                p1x_60, px2_60 = round(p1_60 + px_60, 1), round(p2_60 + px_60, 1)
                p1_ml = round((p1_reg + px_reg * 0.52) * 100, 1)
                p2_ml = round(100.0 - p1_ml, 1)
                h_g_m15_p, h_a_m15_p = round(h_g_m15 * 100, 1), round(h_a_m15 * 100, 1)
                h_g_p15_p, h_a_p15_p = round(100.0 - h_a_m15_p, 1), round(100.0 - h_g_m15_p, 1)
                ov45 = poisson_over(xg_g + xg_a, 4.5) or 70.0
                ov55 = poisson_over(xg_g + xg_a, 5.5) or 52.0
                ov65 = poisson_over(xg_g + xg_a, 6.5) or 36.0
                btts2 = round((1.0 - math.exp(-xg_g) * (1.0 + xg_g)) * (1.0 - math.exp(-xg_a) * (1.0 + xg_a)) * 100, 1)

                k1, k2 = None, None
                odds = komp.get("odds", [])
                if odds:
                    for key_o, tgt in [("homeTeamOdds", "k1"), ("awayTeamOdds", "k2")]:
                        ml = odds[0].get(key_o, {}).get("moneyLine")
                        if ml:
                            ml = float(ml)
                            dec = round((ml / 100.0) + 1.0, 2) if ml > 0 else round((100.0 / abs(ml)) + 1.0, 2)
                            if tgt == "k1": k1 = dec
                            else: k2 = dec

                spadek_txt, spadek_val = sprawdz_spadek_kursu(historia_kursow, eid, k1, k2)
                ev1, ev2 = oblicz_ev(p1_ml, k1), oblicz_ev(p2_ml, k2)
                best_ev = max([x for x in [ev1, ev2] if x is not None] or [0.0])
                has_vb = (best_ev >= 3.0) or (spadek_val >= 7.0)

                g_c, a_c = g_naz.replace("'", ""), a_naz.replace("'", "")
                mecz_c = f"{g_c} vs {a_c}"
                uid = abs(hash(mecz_c + c_str)) % 1000000

                if has_vb:
                    wyb_typ = f"NHL ML 1: {g_c} ({p1_ml}%)" if (ev1 or 0) >= (ev2 or 0) else f"NHL ML 2: {a_c} ({p2_ml}%)"
                    wyb_k = k1 if (ev1 or 0) >= (ev2 or 0) else k2
                    wyb_sz = p1_ml if (ev1 or 0) >= (ev2 or 0) else p2_ml
                    if wyb_k:
                        typy_nhl.append({"mecz": mecz_c, "typ": wyb_typ, "kurs": wyb_k, "szansa": wyb_sz, "ev": best_ev, "sport": "nhl"})

                rynki_nhl = [
                    (p1_ml, f"NHL ML 1 (z dogr.): {g_c}", k1 or 1.85),
                    (p2_ml, f"NHL ML 2 (z dogr.): {a_c}", k2 or 1.85),
                    (p1_60, f"NHL 60' 1: {g_c}", 2.25), (px_60, "NHL 60' Remis X", 4.10), (p2_60, f"NHL 60' 2: {a_c}", 2.40),
                    (p1x_60, f"NHL 60' 1X ({g_c})", 1.48), (px2_60, f"NHL 60' X2 ({a_c})", 1.55),
                    (h_g_p15_p, f"NHL Handicap {g_c} +1.5", 1.38), (h_a_p15_p, f"NHL Handicap {a_c} +1.5", 1.42),
                    (h_g_m15_p, f"NHL Handicap {g_c} -1.5", 2.75), (h_a_m15_p, f"NHL Handicap {a_c} -1.5", 2.90),
                    (ov45, "NHL Over 4.5 gola", 1.42), (ov55, "NHL Over 5.5 gola", 1.80),
                    (round(100 - ov55, 1), "NHL Under 5.5 gola", 1.95), (ov65, "NHL Over 6.5 gola", 2.35),
                    (round(100 - ov65, 1), "NHL Under 6.5 gola", 1.55), (btts2, "NHL Obie strzela min. 2 gole", 1.65)
                ]
                opcje = "".join([f"<option value='{sz}|{et}'>{et} ({sz}%)</option>" for sz, et, _ in rynki_nhl])
                wiersze = "".join([f"<tr><td>{et}</td><td><b>{sz}%</b></td><td><button class='btn-add sec' style='padding:3px 8px;' onclick='dodajDoKuponu(\"{mecz_c}\", \"{et}\", {kr}, {sz})'>+ Kupon</button></td></tr>" for sz, et, kr in rynki_nhl])
                pelna_nhl = f"<details style='background:#0f172a;border:1px solid #0284c7;border-radius:8px;padding:10px;margin-bottom:10px;'><summary style='cursor:pointer;font-weight:bold;color:#38bdf8;font-size:13px;'>PELNA OFERTA NHL (ML, 60', HANDICAPY, LINIE GOLI) &darr;</summary><table class='comp-tbl' style='margin-top:8px;'><tr><th>Rynek NHL</th><th>Szansa</th><th>Akcja</th></tr>{wiersze}</table></details>"

                kaf_g = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sg["mecze"]])
                kaf_a = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sa["mecze"]])
                werd = f"ML 1 ({p1_ml}% | EV +{ev1}%)" if (ev1 and ev1 >= 3.0) else (f"ML 2 ({p2_ml}% | EV +{ev2}%)" if (ev2 and ev2 >= 3.0) else f"Analiza: {p1_ml}% vs {p2_ml}%")
                sp_badge = f"<span class='vb-banner' style='background:#f59e0b;color:#000;'>{spadek_txt}</span>" if spadek_txt else ""

                nag = f"<div class='match-header'><div><span class='league-badge' style='background:#0284c7;'>NHL</span><b>{c_str}</b>{sp_badge}</div><span class='verdict'>{werd}</span></div>"
                dru = f"<div class='teams-row'><div class='team'><div class='team-name'>{g_naz}</div><div class='team-record'>{bil_g} | xG: <b>{xg_g}</b></div><div class='team-prob'>{p1_ml}%</div></div><div class='draw-box'><div class='draw-lbl'>REMIS 60'</div><div class='draw-prob'>{px_60}%</div></div><div class='team'><div class='team-name'>{a_naz}</div><div class='team-record'>{bil_a} | xG: <b>{xg_a}</b></div><div class='team-prob'>{p2_ml}%</div></div></div>"
                abs_b = f"<div class='lineup-box'><span style='color:#94a3b8;'>{g_naz}:</span> {abs_g}<br><span style='color:#94a3b8;'>{a_naz}:</span> {abs_a}</div>"
                kal = f"<div class='market-box'><b style='color:#38bdf8;'>Sprawdz kurs z Superbet:</b> <select id='sel-{uid}' style='background:#1e293b;color:#fff;max-width:210px;' onchange='sprawdzVB({uid})'>{opcje}</select> Kurs: <input type='number' id='kurs-{uid}' step='0.05' style='width:60px;background:#1e293b;color:#fff;' oninput='sprawdzVB({uid})'> <span id='wynik-{uid}'></span> <button class='btn-add' onclick='dodajZKalkulatora({uid}, \"{mecz_c}\")'>+ Kupon</button></div>"
                for_b = f"<div class='form-row'><div><div class='badges'>{kaf_g}</div></div><div><div class='badges'>{kaf_a}</div></div></div>"
                sto = f"<div class='card-footer'><div class='add-group'><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"NHL ML 1: {g_c}\", {k1 or 1.85}, {p1_ml})'>+ 1 (@{k1 or '-'})</button><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"NHL ML 2: {a_c}\", {k2 or 1.85}, {p2_ml})'>+ 2 (@{k2 or '-'})</button><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"NHL Over 5.5\", 1.80, {ov55})'>+ Ov 5.5</button></div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet NHL &nearr;</a></div>"

                karty.append(f"<div class='card {'card-vb' if has_vb else ''}' data-sport='nhl' data-search='nhl hokej {g_naz.lower()} {a_naz.lower()}' data-vb='{'1' if has_vb else '0'}' data-sklad='1'>{nag}{dru}{abs_b}{pelna_nhl}{kal}{for_b}{sto}</div>")
                licznik += 1
        except Exception:
            pass
    return "".join(karty), typy_nhl, licznik
    def pobierz_tenis(dzis_dt, historia_kursow):
    karty, typy_tenis, licznik = [], [], 0
    widziane = set()

    for cykl, base_t in TENIS_URLS:
        try:
            res = requests.get(f"{base_t}/scoreboard", timeout=8)
            if res.status_code != 200:
                continue
            for ev in res.json().get("events", []):
                turniej = ev.get("name", cykl)
                for grp in ev.get("groupings", [{}]):
                    for komp in grp.get("competitions", []):
                        cid = komp.get("id", "")
                        if cid in widziane or komp.get("status", {}).get("type", {}).get("state", "") != "pre":
                            continue
                        widziane.add(cid)
                        dr = komp.get("competitors", [])
                        if len(dr) != 2:
                            continue
                        z1, z2 = dr[0], dr[1]
                        n1 = z1.get("athlete", {}).get("displayName", "Zawodnik 1")
                        n2 = z2.get("athlete", {}).get("displayName", "Zawodnik 2")
                        r1 = int(z1.get("curatedRank", {}).get("current", 120) or 120)
                        r2 = int(z2.get("curatedRank", {}).get("current", 120) or 120)
                        dt_pl = datetime.fromisoformat(komp.get("date", ev.get("date", "")).replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
                        c_str = dt_pl.strftime("%d.%m.%Y godz. %H:%M")

                        roznica_log = math.log(max(1, r2) / max(1, r1))
                        p1_raw = (1.0 / (1.0 + math.exp(-roznica_log * 0.65))) * 100

                        k1, k2 = None, None
                        odds = komp.get("odds", [])
                        if odds:
                            for key_o, tgt in [("homeTeamOdds", "k1"), ("awayTeamOdds", "k2")]:
                                ml = odds[0].get(key_o, {}).get("moneyLine")
                                if ml:
                                    ml = float(ml)
                                    dec = round((ml / 100.0) + 1.0, 2) if ml > 0 else round((100.0 / abs(ml)) + 1.0, 2)
                                    if tgt == "k1": k1 = dec
                                    else: k2 = dec

                        if k1 and k2:
                            imp1, imp2 = 1.0 / k1, 1.0 / k2
                            p1_raw = (p1_raw * 0.45) + ((imp1 / (imp1 + imp2)) * 100 * 0.55)

                        p1 = round(max(10.0, min(90.0, p1_raw)), 1)
                        p2 = round(100.0 - p1, 1)

                        ps = p1 / 100.0
                        cs_20 = round((ps ** 2) * 100, 1)
                        cs_21 = round((2 * (ps ** 2) * (1 - ps)) * 100, 1)
                        cs_02 = round(((1 - ps) ** 2) * 100, 1)
                        cs_12 = round((2 * ((1 - ps) ** 2) * ps) * 100, 1)
                        ov25_set = round(cs_21 + cs_12, 1)

                        spadek_txt, spadek_val = sprawdz_spadek_kursu(historia_kursow, cid, k1, k2)
                        ev1, ev2 = oblicz_ev(p1, k1), oblicz_ev(p2, k2)
                        best_ev = max([x for x in [ev1, ev2] if x is not None] or [0.0])
                        has_vb = (best_ev >= 3.0) or (spadek_val >= 7.0)

                        n1_c, n2_c = n1.replace("'", ""), n2.replace("'", "")
                        mecz_c = f"{n1_c} vs {n2_c}"
                        uid = abs(hash(mecz_c + c_str)) % 1000000

                        if has_vb:
                            wyb_typ = f"Tenis 1: {n1_c} ({p1}%)" if (ev1 or 0) >= (ev2 or 0) else f"Tenis 2: {n2_c} ({p2}%)"
                            wyb_k = k1 if (ev1 or 0) >= (ev2 or 0) else k2
                            wyb_sz = p1 if (ev1 or 0) >= (ev2 or 0) else p2
                            if wyb_k:
                                typy_tenis.append({"mecz": mecz_c, "typ": wyb_typ, "kurs": wyb_k, "szansa": wyb_sz, "ev": best_ev, "sport": "tenis"})

                        rynki_tenis = [
                            (p1, f"Tenis 1: {n1_c}", k1 or 1.85), (p2, f"Tenis 2: {n2_c}", k2 or 1.85),
                            (cs_20, f"Dokladny wynik 2:0 ({n1_c})", 2.40), (cs_21, f"Dokladny wynik 2:1 ({n1_c})", 3.90),
                            (cs_02, f"Dokladny wynik 0:2 ({n2_c})", 2.60), (cs_12, f"Dokladny wynik 1:2 ({n2_c})", 4.10),
                            (round(100 - cs_02, 1), f"Handicap setowy {n1_c} +1.5 seta", 1.32),
                            (round(100 - cs_20, 1), f"Handicap setowy {n2_c} +1.5 seta", 1.35),
                            (ov25_set, "Liczba setow: Over 2.5 seta", 2.25),
                            (round(100 - ov25_set, 1), "Liczba setow: Under 2.5 seta", 1.58)
                        ]
                        opcje = "".join([f"<option value='{sz}|{et}'>{et} ({sz}%)</option>" for sz, et, _ in rynki_tenis])
                        wiersze = "".join([f"<tr><td>{et}</td><td><b>{sz}%</b></td><td><button class='btn-add sec' style='padding:3px 8px;' onclick='dodajDoKuponu(\"{mecz_c}\", \"{et}\", {kr}, {sz})'>+ Kupon</button></td></tr>" for sz, et, kr in rynki_tenis])
                        pelna_tenis = f"<details style='background:#0f172a;border:1px solid #8b5cf6;border-radius:8px;padding:10px;margin-bottom:10px;'><summary style='cursor:pointer;font-weight:bold;color:#c084fc;font-size:13px;'>PELNA OFERTA TENIS (SETY, HANDICAPY, DOKLADNE WYNIKI) &darr;</summary><table class='comp-tbl' style='margin-top:8px;'><tr><th>Rynek Tenis</th><th>Szansa</th><th>Akcja</th></tr>{wiersze}</table></details>"

                        werd = f"1 ({p1}% | EV +{ev1}%)" if (ev1 and ev1 >= 3.0) else (f"2 ({p2}% | EV +{ev2}%)" if (ev2 and ev2 >= 3.0) else f"Model: {p1}% vs {p2}%")
                        sp_badge = f"<span class='vb-banner' style='background:#f59e0b;color:#000;'>{spadek_txt}</span>" if spadek_txt else ""

                        nag = f"<div class='match-header'><div><span class='league-badge' style='background:#8b5cf6;'>{cykl} | {turniej}</span><b>{c_str}</b>{sp_badge}</div><span class='verdict'>{werd}</span></div>"
                        dru = f"<div class='teams-row'><div class='team'><div class='team-name'>{n1}</div><div class='team-record'>Ranking {cykl}: #{r1}</div><div class='team-prob'>{p1}%</div></div><div class='draw-box'><div class='draw-lbl'>KURSY</div><div class='draw-prob' style='font-size:14px;'>{k1 or '-'} / {k2 or '-'}</div></div><div class='team'><div class='team-name'>{n2}</div><div class='team-record'>Ranking {cykl}: #{r2}</div><div class='team-prob'>{p2}%</div></div></div>"
                        kal = f"<div class='market-box'><b style='color:#c084fc;'>Sprawdz kurs z Superbet:</b> <select id='sel-{uid}' style='background:#1e293b;color:#fff;max-width:210px;' onchange='sprawdzVB({uid})'>{opcje}</select> Kurs: <input type='number' id='kurs-{uid}' step='0.05' style='width:60px;background:#1e293b;color:#fff;' oninput='sprawdzVB({uid})'> <span id='wynik-{uid}'></span> <button class='btn-add' onclick='dodajZKalkulatora({uid}, \"{mecz_c}\")'>+ Kupon</button></div>"
                        sto = f"<div class='card-footer'><div class='add-group'><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"Tenis 1: {n1_c}\", {k1 or 1.85}, {p1})'>+ 1 (@{k1 or '-'})</button><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"Tenis 2: {n2_c}\", {k2 or 1.85}, {p2})'>+ 2 (@{k2 or '-'})</button></div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet Tenis &nearr;</a></div>"

                        karty.append(f"<div class='card {'card-vb' if has_vb else ''}' data-sport='tenis' data-search='tenis {cykl.lower()} {n1.lower()} {n2.lower()} {turniej.lower()}' data-vb='{'1' if has_vb else '0'}' data-sklad='1'>{nag}{dru}{pelna_tenis}{kal}{sto}</div>")
                        licznik += 1
        except Exception:
            pass
    return "".join(karty), typy_tenis, licznik
