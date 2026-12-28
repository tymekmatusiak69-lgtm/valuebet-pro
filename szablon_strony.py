import json
from karta_meczu import zbuduj_karte_meczu
from skrypty_js import pobierz_js

def _zbuduj_bloki_kuponow(piec_kuponow):
    if not piec_kuponow:
        return "<div class='card' style='border:1px solid #f59e0b;'><b style='color:#fbbf24;'>Brak aktywnych Valuebetow na realnych kursach z API w tym oknie — sprawdz ponizej spadki kursow lub wpisz kurs z Superbetu.</b></div>"
    bloki = []
    kolory_sp = {"nba": "#ea580c", "nhl": "#0284c7", "tenis": "#8b5cf6", "pilka": "#059669"}
    for tytul, zdarzenia in piec_kuponow:
        ako, sz_all, wiersze = 1.0, 1.0, []
        for idx, t in enumerate(zdarzenia, 1):
            ako *= float(t.get("kurs", 1.80))
            sz_all *= (float(t.get("szansa", 60.0)) / 100.0)
            sp = t.get("sport", "pilka")
            badge_sp = f"<span style='background:{kolory_sp.get(sp, '#059669')};color:#fff;padding:1px 5px;border-radius:4px;font-size:10px;'>{sp.upper()}</span>"
            wiersze.append(
                f"<div style='background:#0f172a;padding:8px 10px;border-radius:6px;margin-bottom:6px;border-left:3px solid #10b981;'>"
                f"<div style='font-size:11px;color:#94a3b8;'>#{idx} {badge_sp} <b>{t['mecz']}</b></div>"
                f"<div style='font-size:13px;font-weight:bold;color:#fff;margin-top:2px;'>{t['typ']} <span style='color:#10b981;'>(@{t['kurs']})</span></div>"
                f"</div>"
            )
        ako_r, sz_r = round(ako, 2), round(sz_all * 100, 1)
        safe_json = json.dumps(zdarzenia, ensure_ascii=False).replace("'", "")
        bloki.append(
            f"<div style='background:linear-gradient(135deg,#064e3b,#0f172a);border:1px solid #10b981;border-radius:10px;padding:12px;margin-bottom:12px;'>"
            f"<div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:8px;'>"
            f"<span style='font-size:13px;font-weight:800;color:#34d399;'>{tytul}</span>"
            f"<span style='background:#10b981;color:#064e3b;padding:2px 8px;border-radius:10px;font-weight:800;font-size:11px;'>AKO: {ako_r} | Szansa: {sz_r}%</span>"
            f"</div>{''.join(wiersze)}"
            f"<button class='btn-add' style='width:100%;padding:8px;font-size:13px;' onclick='dodajPakiet({safe_json})'>+ Zaladuj ten kupon do kalkulatora</button>"
            f"</div>"
        )
    return f"<details open style='background:#1e293b;border:2px solid #10b981;border-radius:12px;padding:14px;margin-bottom:20px;'><summary style='cursor:pointer;font-size:16px;font-weight:800;color:#10b981;margin-bottom:10px;'>5 GOTOWYCH KUPONOW VALUEBET PRO (SINGLE & DUBLE) &darr;</summary>{''.join(bloki)}</details>"

def generuj_pelny_html(dzis_str, analizy, piec_kuponow, dodatki=None):
    dodatki = dodatki or {}
    karty = "".join([zbuduj_karte_meczu(m) for m in analizy]) if analizy else ""
    nba_html, ile_nba = dodatki.get("nba_html", ""), dodatki.get("ile_nba", 0)
    nhl_html, ile_nhl = dodatki.get("nhl_html", ""), dodatki.get("ile_nhl", 0)
    tenis_html, ile_tenis = dodatki.get("tenis_html", ""), dodatki.get("ile_tenis", 0)

    pierwszy_kupon = piec_kuponow[0][1] if piec_kuponow else []
    js = pobierz_js(json.dumps(pierwszy_kupon, ensure_ascii=False))
    kupony_html = _zbuduj_bloki_kuponow(piec_kuponow)

    css = """
    body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:15px}
    .layout{display:grid;grid-template-columns:1fr 370px;gap:22px;max-width:1420px;margin:0 auto;align-items:start}
    @media(max-width:1050px){.layout{grid-template-columns:1fr}}
    header{text-align:center;margin-bottom:18px;border-bottom:1px solid #1e293b;padding-bottom:12px}
    header h1{margin:0;color:#10b981;font-size:22px} header p{color:#94a3b8;font-size:12px}
    .controls{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px}
    .search-box{flex:1;min-width:200px;padding:10px 14px;font-size:14px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:#fff}
    .btn-filter{background:#334155;color:#fff;border:none;padding:9px 11px;border-radius:8px;font-weight:bold;cursor:pointer;font-size:12px}
    .card{background:#1e293b;border-radius:12px;padding:18px;margin-bottom:20px;border:1px solid #334155}
    .card-vb{border:2px solid #10b981}
    .vb-banner{background:#10b981;color:#064e3b;padding:3px 8px;border-radius:6px;font-weight:800;font-size:11px;margin-left:6px}
    .match-header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;border-bottom:1px solid #334155;padding-bottom:10px;margin-bottom:12px;font-size:12px}
    .league-badge{background:#059669;color:#fff;padding:3px 8px;border-radius:6px;font-weight:bold;margin-right:6px}
    .h2h-tag{background:#334155;padding:3px 8px;border-radius:6px;margin-left:6px}
    .verdict{background:#0284c7;padding:4px 12px;border-radius:20px}
    .teams-row{display:flex;justify-content:space-between;align-items:center;text-align:center;margin-bottom:10px}
    .team{width:38%} .draw-box{width:20%;background:#0f172a;padding:8px;border-radius:8px;border:1px solid #334155}
    .draw-lbl{font-size:10px;color:#94a3b8} .draw-prob{font-size:20px;font-weight:bold;color:#cbd5e1}
    .team-name{font-size:18px;font-weight:bold} .team-record{font-size:12px;color:#94a3b8}
    .team-prob{font-size:26px;font-weight:800;color:#10b981;margin-top:4px}
    .tag-warn{background:rgba(239,68,68,0.2);color:#fca5a5;border:1px solid #ef4444;padding:2px 8px;border-radius:12px;font-size:11px}
    .tag-ok{background:rgba(16,185,129,0.15);color:#6ee7b7;border:1px solid rgba(16,185,129,0.3);padding:2px 8px;border-radius:12px;font-size:11px}
    .progress-bar{display:flex;height:9px;border-radius:5px;overflow:hidden;background:#334155;margin-bottom:12px}
    .p-home{background:#10b981} .p-draw{background:#64748b} .p-away{background:#f59e0b}
    .market-box,.lineup-box{background:#0f172a;border:1px solid #334155;border-radius:8px;padding:9px 12px;margin-bottom:10px;font-size:12px}
    .comp-tbl{width:100%;border-collapse:collapse;background:#0f172a;border-radius:8px;overflow:hidden;margin-bottom:12px;font-size:12px}
    .comp-tbl th{background:#162032;color:#94a3b8;text-align:left;padding:7px 10px;border-bottom:1px solid #334155}
    .comp-tbl td{padding:7px 10px;border-bottom:1px solid #1e293b}
    .form-row{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px}
    .badges{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}
    .badge{font-size:10px;padding:2px 5px;border-radius:4px;font-weight:600}
    .badge.win{background:rgba(16,185,129,0.2);color:#34d399} .badge.draw{background:rgba(245,158,11,0.2);color:#fbbf24} .badge.loss{background:rgba(239,68,68,0.2);color:#f87171}
    .card-footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;padding-top:10px;border-top:1px solid #334155}
    .add-group{display:flex;flex-wrap:wrap;gap:6px}
    .btn-add{background:#10b981;color:#064e3b;border:none;padding:6px 10px;border-radius:6px;font-size:12px;font-weight:bold;cursor:pointer}
    .btn-add.sec{background:#334155;color:#f8fafc}
    .btn-superbet{background:#dc2626;color:#fff;text-decoration:none;padding:6px 12px;border-radius:6px;font-size:12px;font-weight:bold}
    .coupon-panel{position:sticky;top:15px;background:#1e293b;border:2px solid #0284c7;border-radius:12px;padding:16px}
    .coupon-item{background:#0f172a;padding:9px;border-radius:8px;margin-bottom:8px;border:1px solid #334155;font-size:12px}
    .coupon-input{width:62px;background:#1e293b;color:#fff;border:1px solid #475569;border-radius:4px;padding:3px 6px;font-weight:bold}
    """

    chart_url = "".join(["https://", "cdn.jsdelivr", ".net/npm/chart.js"])
    return f"""<!DOCTYPE html><html lang='pl'><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width, initial-scale=1.0'><title>Valuebet V3 Multi-Sport PRO</title><script src='{chart_url}'></script><style>{css}</style></head><body>
    <header><h1>Valuebet V3 Multi-Sport & Dropping Odds PRO</h1><p>Aktualizacja: {dzis_str} | Pilka: {len(analizy)} | NBA: {ile_nba} | NHL: {ile_nhl} | Tenis: {ile_tenis}</p></header>
    <div class='layout'>
        <div>
            {kupony_html}
            <div class='controls'>
                <input type='text' id='szukaj' class='search-box' onkeyup='filtruj()' placeholder='Szukaj druzyny, zawodnika lub ligi...'>
                <button class='btn-filter' style='background:#059669;' onclick="document.querySelectorAll('.card').forEach(c=>c.style.display=c.dataset.sport==='pilka'?'block':'none')">Pilka ({len(analizy)})</button>
                <button class='btn-filter' style='background:#ea580c;' onclick="document.querySelectorAll('.card').forEach(c=>c.style.display=c.dataset.sport==='nba'?'block':'none')">NBA ({ile_nba})</button>
                <button class='btn-filter' style='background:#0284c7;' onclick="document.querySelectorAll('.card').forEach(c=>c.style.display=c.dataset.sport==='nhl'?'block':'none')">NHL ({ile_nhl})</button>
                <button class='btn-filter' style='background:#8b5cf6;' onclick="document.querySelectorAll('.card').forEach(c=>c.style.display=c.dataset.sport==='tenis'?'block':'none')">Tenis ({ile_tenis})</button>
                <button class='btn-filter' onclick="document.querySelectorAll('.card').forEach(c=>c.style.display='block')">Wszystkie</button>
                <button id='btn-vb' class='btn-filter' onclick="ustawFiltr('vb')">Tylko Valuebety</button>
            </div>
            {karty}{nba_html}{nhl_html}{tenis_html}
        </div>
        <div>
            <div class='coupon-panel'>
                <h3 style='margin-top:0;color:#38bdf8;'>Twoj Kupon (4 Dyscypliny)</h3>
                <div id='kupon-lista'></div>
                <div style='margin-top:10px;display:flex;justify-content:space-between;font-size:12px;'>
                    <span>Stawka: <input type='number' id='stawka-input' class='coupon-input' value='50' onchange='renderujKupon()'></span>
                    <span>Budzet: <input type='number' id='bankroll-input' class='coupon-input' value='1000' onchange='renderujKupon();renderujHistorie();'></span>
                </div>
                <div id='kupon-podsumowanie'></div>
            </div>
            <div class='card' style='margin-top:20px;border:1px solid #10b981;'>
                <h3 style='margin-top:0;color:#10b981;'>Dziennik Kuponow & Wykres Budzetu</h3>
                <div id='statystyki-budzetu' style='font-size:13px;margin-bottom:12px;'></div>
                <canvas id='wykresBudzetu' height='150' style='margin-bottom:15px;'></canvas>
                <div id='lista-historii'></div>
            </div>
        </div>
    </div><script>{js}</script></body></html>"""
