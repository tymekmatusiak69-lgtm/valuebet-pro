import json
from matematyka import poisson_over, oblicz_ev
from kalkulator_vb import buduj_kalkulator_druzyny

def zbuduj_karte_meczu(m):
    def kaf(mecze):
        return "".join([f"<span class='badge {'win' if x['litera']=='W' else ('draw' if x['litera']=='R' else 'loss')}'>{x['opis']}</span>" for x in mecze])

    zm_g = f"<span class='tag-warn'>Zmeczenie ({m['st_g']['odpoczynek']} dni)</span>" if m["st_g"]["zmeczenie"] else f"<span class='tag-ok'>Odpoczynek: {m['st_g']['odpoczynek']} dni</span>"
    zm_a = f"<span class='tag-warn'>Zmeczenie ({m['st_a']['odpoczynek']} dni)</span>" if m["st_a"]["zmeczenie"] else f"<span class='tag-ok'>Odpoczynek: {m['st_a']['odpoczynek']} dni</span>"
    mecz_nazwa = f"{m['gosp']} vs {m['gosc']}".replace("'", "")

    ostrzezenia = []
    if m["st_g"]["realna_proba"] < 5 or m["st_a"]["realna_proba"] < 5:
        ostrzezenia.append(f"Mala proba meczow ({m['st_g']['realna_proba']} vs {m['st_a']['realna_proba']})")
    if m["st_g"].get("jest_puchar"):
        ostrzezenia.append("Mecz pucharowy (ryzyko rotacji skladem)")
    ostrzezenia_html = f"<div style='background:rgba(245,158,11,0.15);border:1px solid #f59e0b;color:#fcd34d;padding:6px 12px;border-radius:6px;font-size:12px;margin-bottom:12px;'>{' | '.join(ostrzezenia)}</div>" if ostrzezenia else ""

    kalk_html, r = buduj_kalkulator_druzyny(m)
    sklady_html = f"<div class='lineup-box'><b>Potwierdzone sklady:</b><br><b>{m['gosp']}:</b> {', '.join(m['sklad_g']) or 'Brak'}<br><b>{m['gosc']}:</b> {', '.join(m['sklad_a']) or 'Brak'}</div>" if (m["sklad_g"] or m["sklad_a"]) else ""

    prog_gole = round(m.get("xg_g", 1.35) + m.get("xg_a", 1.15), 2)
    p_ov15, p_ov25 = poisson_over(prog_gole, 1.5), poisson_over(prog_gole, 2.5)

    k = m["kursy"]
    if k and k["k1"] and k["k2"]:
        czesci = []
        for kod, sz, kr in [("1", m["p1"], k["k1"]), ("X", m["px"], k["kx"]), ("2", m["p2"], k["k2"])]:
            if kr:
                ev = oblicz_ev(sz, kr)
                vb = f"<span class='vb-tag'>VALUE +{ev}%</span>" if (ev and ev > 0) else ""
                czesci.append(f"{kod}: <b>@{kr}</b> ({sz}%){vb}")
        rynek = f"<div class='market-box'>{' | '.join(czesci)}</div>"
    else:
        rynek = "<div class='market-box' style='color:#94a3b8;'>Brak kursow 1X2 w API. Wybierz dowolny rynek z listy ponizej i wpisz kurs z Superbet:</div>"

    # Sugerowany przez model gotowy kupon dla tego meczu
    top3_opis = " &nbsp;+&nbsp; ".join([f"<b>{t[1]}</b> ({t[0]}%)" for t in r["top3_mecz"]])
    top3_json = json.dumps([{"mecz": mecz_nazwa, "typ": t[1], "kurs": t[2], "szansa": t[0]} for t in r["top3_mecz"]], ensure_ascii=False).replace("'", "")
    auto_box = f"""
    <div style='background:rgba(16,185,129,0.12);border:1px solid #10b981;border-radius:8px;padding:10px 12px;margin-top:10px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;font-size:12px;'>
        <div><b style='color:#10b981;'>Propozycja kuponu na ten mecz:</b> {top3_opis}</div>
        <button class='btn-add' onclick='dodajPakiet({top3_json})'>+ Wrzuć propozycje na kupon</button>
    </div>
    """

    sb_url = f"https://superbet.pl{m['gosp'].split()[0]}"
    szukaj = f"{m['liga']} {m['gosp']} {m['gosc']} {'value' if m['has_vb'] else ''}".lower()
    vb_ban = f"<span class='vb-banner'>VALUEBET (+{m['best_ev']}%)</span>" if m["has_vb"] else ""
    ma_sklad = "1" if (m["sklad_g"] or m["sklad_a"]) else "0"
    pewniak = "1" if max(m["p1"], m["px"], m["p2"]) >= 65.0 else "0"

    return f"""<div class='card {'card-vb' if m['has_vb'] else ''}' data-search='{szukaj}' data-vb='{'1' if m['has_vb'] else '0'}' data-sklad='{ma_sklad}' data-pewniak='{pewniak}'>
        <div class='match-header'><div><span class='league-badge'>{m['liga']}</span><span>{m['czas']}</span><span class='h2h-tag'>{m['h2h']}</span>{vb_ban}</div><span class='verdict'>Model: <b>{m['werdykt']}</b></span></div>
        {ostrzezenia_html}
        <div class='teams-row'>
            <div class='team'><div class='team-name'>{m['gosp']}</div><div class='team-record'>{m['bil_g']} | Proba: {m['st_g']['realna_proba']} m.</div><div>{zm_g}</div><div class='team-prob'>{m['p1']}%</div></div>
            <div class='draw-box'><div class='draw-lbl'>REMIS</div><div class='draw-prob'>{m['px']}%</div></div>
            <div class='team'><div class='team-name'>{m['gosc']}</div><div class='team-record'>{m['bil_a']} | Proba: {m['st_a']['realna_proba']} m.</div><div>{zm_a}</div><div class='team-prob'>{m['p2']}%</div></div>
        </div>
        <div class='progress-bar'><div class='p-home' style='width:{m['p1']}%;'></div><div class='p-draw' style='width:{m['px']}%;'></div><div class='p-away' style='width:{m['p2']}%;'></div></div>
        {rynek}{kalk_html}{sklady_html}
        <table class='comp-tbl'>
            <tr><th>Rynek / Statystyka</th><th colspan='2'>Wyliczenia modelu PRO (Poisson)</th></tr>
            <tr><td>BTTS &amp; Dokladny wynik</td><td>BTTS: {r['btts']}</td><td>Top DW: {r['dw_top']}</td></tr>
            <tr><td>Handicap 3-drogowy 1X2</td><td>H(0:1): {r['h01']}</td><td>H(1:0): {r['h10']}</td></tr>
            <tr><td>Gole (0-5) {m['gosp']}</td><td colspan='2' style='font-size:12px;'>{r['gole_g_0_5']}</td></tr>
            <tr><td>Gole (0-5) {m['gosc']}</td><td colspan='2' style='font-size:12px;'>{r['gole_a_0_5']}</td></tr>
            <tr><td>Rzuty rozne (przedzialy)</td><td>Sr: <b>{m['st_g']['sr_rozne'] or '-'}</b> vs <b>{m['st_a']['sr_rozne'] or '-'}</b></td><td>{r['rozne_prz']}</td></tr>
            <tr><td>Zolte kartki (przedzialy)</td><td>Sr: <b>{m['st_g']['sr_kartki'] or '-'}</b> vs <b>{m['st_a']['sr_kartki'] or '-'}</b></td><td>{r['kartki_prz']}</td></tr>
            <tr><td>Faule (mecz i druzyny)</td><td>Sr: <b>{m['st_g'].get('sr_faule') or '-'}</b> vs <b>{m['st_a'].get('sr_faule') or '-'}</b></td><td>{r['faule']}</td></tr>
            <tr><td>Celne strzaly (mecz/druzyny)</td><td colspan='2'>{r['strzaly']}</td></tr>
            <tr><td>Zawodnicy (strzaly / celne)</td><td style='font-size:12px;'>{r['zaw_g']}</td><td style='font-size:12px;'>{r['zaw_a']}</td></tr>
        </table>
        <div class='form-row'><div><small>{m['gosp']} (ost. 5):</small><div class='badges'>{kaf(m['st_g']['mecze'])}</div></div><div><small>{m['gosc']} (ost. 5):</small><div class='badges'>{kaf(m['st_a']['mecze'])}</div></div></div>
        {auto_box}
        <div class='card-footer' style='margin-top:10px;'>
            <span style='font-size:12px;color:#94a3b8;'>Ov 1.5 G: <b>{p_ov15}%</b> | Ov 2.5 G: <b>{p_ov25}%</b></span>
            <a href='{sb_url}' target='_blank' class='btn-superbet'>Sprawdz na Superbet &nearr;</a>
        </div>
    </div>"""