import json
from karta_meczu import zbuduj_karte_meczu
from skrypty_js import pobierz_js

def generuj_pelny_html(dzis_str, analizy, top3_kupon):
    karty = "".join([zbuduj_karte_meczu(m) for m in analizy]) if analizy else "<div class='card'><p style='text-align:center;'>Brak meczow.</p></div>"
    js = pobierz_js(json.dumps(top3_kupon, ensure_ascii=False))

    css = """
    body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:20px}
    .layout{display:grid;grid-template-columns:1fr 370px;gap:22px;max-width:1420px;margin:0 auto;align-items:start}
    @media(max-width:1050px){.layout{grid-template-columns:1fr}}
    header{text-align:center;margin-bottom:20px;border-bottom:1px solid #1e293b;padding-bottom:15px}
    header h1{margin:0;color:#10b981} header p{color:#94a3b8;font-size:13px}
    .controls{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:20px}
    .search-box{flex:1;min-width:220px;padding:12px 16px;font-size:15px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:#fff}
    .btn-filter{background:#334155;color:#fff;border:none;padding:10px 14px;border-radius:8px;font-weight:bold;cursor:pointer;font-size:13px}
    .card{background:#1e293b;border-radius:12px;padding:20px;margin-bottom:22px;border:1px solid #334155}
    .card-vb{border:2px solid #10b981}
    .vb-banner{background:#10b981;color:#064e3b;padding:3px 10px;border-radius:6px;font-weight:800;font-size:12px;margin-left:8px}
    .vb-tag{background:rgba(16,185,129,0.2);color:#34d399;padding:2px 6px;border-radius:4px;font-size:11px;margin-left:4px}
    .match-header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;border-bottom:1px solid #334155;padding-bottom:12px;margin-bottom:15px;font-size:13px}
    .league-badge{background:#059669;color:#fff;padding:3px 8px;border-radius:6px;font-weight:bold;margin-right:8px}
    .h2h-tag{background:#334155;padding:3px 8px;border-radius:6px;margin-left:8px}
    .verdict{background:#0284c7;padding:5px 14px;border-radius:20px}
    .teams-row{display:flex;justify-content:space-between;align-items:center;text-align:center;margin-bottom:12px}
    .team{width:38%} .draw-box{width:20%;background:#0f172a;padding:10px;border-radius:8px;border:1px solid #334155}
    .draw-lbl{font-size:11px;color:#94a3b8} .draw-prob{font-size:22px;font-weight:bold;color:#cbd5e1}
    .team-name{font-size:20px;font-weight:bold} .team-record{font-size:13px;color:#94a3b8}
    .team-prob{font-size:28px;font-weight:800;color:#10b981;margin-top:4px}
    .tag-warn{background:rgba(239,68,68,0.2);color:#fca5a5;border:1px solid #ef4444;padding:2px 8px;border-radius:12px;font-size:11px}
    .tag-ok{background:rgba(16,185,129,0.15);color:#6ee7b7;border:1px solid rgba(16,185,129,0.3);padding:2px 8px;border-radius:12px;font-size:11px}
    .progress-bar{display:flex;height:10px;border-radius:5px;overflow:hidden;background:#334155;margin-bottom:15px}
    .p-home{background:#10b981} .p-draw{background:#64748b} .p-away{background:#f59e0b}
    .market-box,.lineup-box{background:#0f172a;border:1px solid #334155;border-radius:8px;padding:10px 14px;margin-bottom:12px;font-size:13px}
    .comp-tbl{width:100%;border-collapse:collapse;background:#0f172a;border-radius:8px;overflow:hidden;margin-bottom:15px;font-size:13px}
    .comp-tbl th{background:#162032;color:#94a3b8;text-align:left;padding:8px 12px;border-bottom:1px solid #334155}
    .comp-tbl td{padding:8px 12px;border-bottom:1px solid #1e293b}
    .form-row{display:grid;grid-template-columns:1fr 1fr;gap:15px;margin-bottom:15px}
    .badges{display:flex;flex-wrap:wrap;gap:5px;margin-top:5px}
    .badge{font-size:11px;padding:3px 6px;border-radius:4px;font-weight:600}
    .badge.win{background:rgba(16,185,129,0.2);color:#34d399} .badge.draw{background:rgba(245,158,11,0.2);color:#fbbf24} .badge.loss{background:rgba(239,68,68,0.2);color:#f87171}
    .card-footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;padding-top:12px;border-top:1px solid #334155}
    .add-group{display:flex;flex-wrap:wrap;gap:6px}
    .btn-add{background:#10b981;color:#064e3b;border:none;padding:6px 10px;border-radius:6px;font-size:12px;font-weight:bold;cursor:pointer}
    .btn-add.sec{background:#334155;color:#f8fafc}
    .btn-superbet{background:#dc2626;color:#fff;text-decoration:none;padding:7px 14px;border-radius:6px;font-size:13px;font-weight:bold}
    .coupon-panel{position:sticky;top:20px;background:#1e293b;border:2px solid #0284c7;border-radius:12px;padding:18px}
    .coupon-item{background:#0f172a;padding:10px;border-radius:8px;margin-bottom:10px;border:1px solid #334155;font-size:13px}
    .coupon-input{width:65px;background:#1e293b;color:#fff;border:1px solid #475569;border-radius:4px;padding:3px 6px;font-weight:bold}
    """

    chart_url = "".join(["https://", "cdn.jsdelivr", ".net/npm/chart.js"])
    return f"""<!DOCTYPE html><html lang='pl'><head><meta charset='UTF-8'><title>Centrum Analiz & Valuebet PRO</title><script src='{chart_url}'></script><style>{css}</style></head><body>
    <header><h1>Centrum Analiz Pilkarskich & Valuebet PRO</h1><p>Wygenerowano: {dzis_str} | Mecze: {len(analizy)} | Podatek PL: 12%</p></header>
    <div class='layout'>
        <div>
            <div class='controls'>
                <input type='text' id='szukaj' class='search-box' onkeyup='filtruj()' placeholder='Szukaj ligi lub druzyny...'>
                <button id='btn-vb' class='btn-filter' onclick="ustawFiltr('vb')">Valuebety</button>
                <button id='btn-sklad' class='btn-filter' onclick="ustawFiltr('sklad')">Potwierdzone sklady</button>
                <button id='btn-pewniak' class='btn-filter' onclick="ustawFiltr('pewniak')">Pewniaki &gt;65%</button>
            </div>
            {karty}
        </div>
        <div>
            <div class='coupon-panel'>
                <h3 style='margin-top:0;color:#38bdf8;'>Proponowany Kupon Dnia</h3>
                <div id='kupon-lista'></div>
                <div style='margin-top:10px;display:flex;justify-content:space-between;font-size:12px;'>
                    <span>Stawka: <input type='number' id='stawka-input' class='coupon-input' value='50' onchange='renderujKupon()'></span>
                    <span>Budzet startowy: <input type='number' id='bankroll-input' class='coupon-input' value='1000' onchange='renderujKupon();renderujHistorie();'></span>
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