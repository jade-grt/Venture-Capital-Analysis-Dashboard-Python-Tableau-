"""
Venture Capital Analysis Dashboard
Analyzes startup and VC trends across sectors:
- Investment activity by sector & stage
- Valuation growth over time
- Market concentration (HHI)
- Emerging investment patterns
"""

import json
import random
from datetime import datetime, timedelta
from collections import defaultdict
import math

# ── Reproducible synthetic dataset ──────────────────────────────────────────
random.seed(42)

SECTORS = [
    "AI / ML", "FinTech", "HealthTech", "CleanTech",
    "SaaS", "Web3 / Crypto", "EdTech", "BioTech",
    "CyberSecurity", "SpaceTech",
]

STAGES = ["Pre-Seed", "Seed", "Series A", "Series B", "Series C", "Series D+"]

STAGE_MULTIPLIERS = {
    "Pre-Seed": (0.5, 3),
    "Seed": (2, 8),
    "Series A": (8, 25),
    "Series B": (25, 80),
    "Series C": (80, 250),
    "Series D+": (200, 1000),
}

SECTOR_GROWTH = {
    "AI / ML": 0.45,
    "FinTech": 0.18,
    "HealthTech": 0.22,
    "CleanTech": 0.31,
    "SaaS": 0.15,
    "Web3 / Crypto": 0.08,
    "EdTech": 0.12,
    "BioTech": 0.19,
    "CyberSecurity": 0.27,
    "SpaceTech": 0.38,
}

TOP_VCS = [
    "Sequoia Capital", "Andreessen Horowitz", "Accel Partners",
    "Benchmark Capital", "Kleiner Perkins", "Tiger Global",
    "SoftBank Vision", "General Catalyst", "Lightspeed VP", "Index Ventures",
]

def generate_deals(n=600):
    deals = []
    start = datetime(2019, 1, 1)
    for i in range(n):
        sector = random.choices(SECTORS, weights=[20,15,12,10,14,6,7,8,11,5], k=1)[0]
        stage  = random.choices(STAGES,  weights=[10,20,25,22,15,8], k=1)[0]
        lo, hi = STAGE_MULTIPLIERS[stage]
        amount = round(random.uniform(lo, hi), 1)          # $M invested
        # valuation roughly 8-15× invested at early, tighter at late
        mult   = random.uniform(6, 14) if stage in ("Pre-Seed","Seed","Series A") else random.uniform(4, 9)
        valuation = round(amount * mult, 1)
        date = start + timedelta(days=random.randint(0, 5*365))
        # trend: more activity in later years
        year_boost = (date.year - 2019) * 0.12
        if random.random() < year_boost:
            date = date + timedelta(days=random.randint(200, 400))
            if date > datetime(2024, 12, 31):
                date = datetime(2024, 12, 31)

        lead_vc = random.choice(TOP_VCS)
        deals.append({
            "id": i,
            "sector": sector,
            "stage": stage,
            "amount_m": amount,
            "valuation_m": valuation,
            "date": date.strftime("%Y-%m-%d"),
            "year": date.year,
            "quarter": f"{date.year} Q{(date.month-1)//3+1}",
            "lead_vc": lead_vc,
            "yoy_growth": SECTOR_GROWTH[sector],
        })
    return deals

deals = generate_deals(600)

# ── Analytics helpers ────────────────────────────────────────────────────────

def investment_by_sector():
    """Total $ invested and deal count per sector."""
    totals = defaultdict(lambda: {"amount": 0, "count": 0})
    for d in deals:
        totals[d["sector"]]["amount"] += d["amount_m"]
        totals[d["sector"]]["count"]  += 1
    return dict(totals)

def investment_by_stage():
    totals = defaultdict(lambda: {"amount": 0, "count": 0})
    for d in deals:
        totals[d["stage"]]["amount"] += d["amount_m"]
        totals[d["stage"]]["count"]  += 1
    return dict(totals)

def quarterly_trend():
    """Quarterly deal volume and total investment."""
    q_data = defaultdict(lambda: {"amount": 0, "count": 0})
    for d in deals:
        q_data[d["quarter"]]["amount"] += d["amount_m"]
        q_data[d["quarter"]]["count"]  += 1
    quarters = sorted(q_data.keys())
    return quarters, q_data

def valuation_growth_by_sector_year():
    """Average valuation per sector per year."""
    data = defaultdict(lambda: defaultdict(list))
    for d in deals:
        data[d["sector"]][d["year"]].append(d["valuation_m"])
    result = {}
    for s, years in data.items():
        result[s] = {yr: round(sum(v)/len(v), 1) for yr, v in years.items()}
    return result

def market_concentration_hhi():
    """HHI per year (by deal count) → 0-10000."""
    year_sector = defaultdict(lambda: defaultdict(int))
    for d in deals:
        year_sector[d["year"]][d["sector"]] += 1
    hhi = {}
    for yr, sectors in year_sector.items():
        total = sum(sectors.values())
        hhi[yr] = round(sum((cnt/total*100)**2 for cnt in sectors.values()), 1)
    return dict(sorted(hhi.items()))

def top_vc_by_deployed_capital():
    vc_cap = defaultdict(float)
    for d in deals:
        vc_cap[d["lead_vc"]] += d["amount_m"]
    return dict(sorted(vc_cap.items(), key=lambda x: -x[1]))

def emerging_sectors(threshold_yoy=0.25):
    """Sectors with YoY growth > threshold and accelerating deal count."""
    sector_by_year = defaultdict(lambda: defaultdict(int))
    for d in deals:
        sector_by_year[d["sector"]][d["year"]] += 1
    emerging = []
    for s, years in sector_by_year.items():
        if 2023 in years and 2022 in years and years[2022] > 0:
            actual_yoy = (years[2023] - years[2022]) / years[2022]
            if actual_yoy > threshold_yoy:
                emerging.append({
                    "sector": s,
                    "yoy_growth_pct": round(actual_yoy * 100, 1),
                    "deals_2023": years[2023],
                    "deals_2022": years[2022],
                    "model_growth_rate": SECTOR_GROWTH[s],
                })
    return sorted(emerging, key=lambda x: -x["yoy_growth_pct"])


# ── Plotly HTML Dashboard ────────────────────────────────────────────────────

def build_dashboard():
    # ---------- gather data ----------
    sec_data   = investment_by_sector()
    stg_data   = investment_by_stage()
    quarters, q_data = quarterly_trend()
    val_growth = valuation_growth_by_sector_year()
    hhi        = market_concentration_hhi()
    vc_caps    = top_vc_by_deployed_capital()
    emerging   = emerging_sectors()

    sectors_sorted = sorted(sec_data, key=lambda s: -sec_data[s]["amount"])
    stages_order   = STAGES

    # ---------- chart data ----------
    # 1. Bar – investment by sector
    bar_sec_x   = sectors_sorted
    bar_sec_amt  = [round(sec_data[s]["amount"], 1) for s in sectors_sorted]
    bar_sec_cnt  = [sec_data[s]["count"] for s in sectors_sorted]

    # 2. Donut – stage distribution (by amount)
    donut_labels = stages_order
    donut_vals   = [round(stg_data.get(s, {}).get("amount", 0), 1) for s in stages_order]

    # 3. Line – quarterly trend
    q_amounts = [round(q_data[q]["amount"], 1) for q in quarters]
    q_counts  = [q_data[q]["count"] for q in quarters]

    # 4. Multi-line – valuation growth top 5 sectors
    top5 = sectors_sorted[:5]
    years_all = sorted({d["year"] for d in deals})
    val_lines = {}
    for s in top5:
        val_lines[s] = [val_growth[s].get(yr, None) for yr in years_all]

    # 5. HHI bar
    hhi_years  = list(hhi.keys())
    hhi_vals   = list(hhi.values())

    # 6. VC bubble (top 10)
    vc_names = list(vc_caps.keys())[:10]
    vc_vals  = [round(vc_caps[v], 1) for v in vc_names]

    # 7. Emerging sectors table rows
    emerg_rows = "".join(
        f"""<tr>
          <td>{e['sector']}</td>
          <td class="num pos">+{e['yoy_growth_pct']}%</td>
          <td class="num">{e['deals_2022']}</td>
          <td class="num">{e['deals_2023']}</td>
        </tr>"""
        for e in emerging
    )

    # ---------- summary KPIs ----------
    total_inv   = round(sum(d["amount_m"] for d in deals))
    total_deals = len(deals)
    avg_val     = round(sum(d["valuation_m"] for d in deals) / total_deals)
    top_sector  = sectors_sorted[0]

    # ---------- colour palette ----------
    PALETTE = [
        "#00d4aa","#7c5cbf","#ff6b6b","#ffd166","#06d6a0",
        "#118ab2","#ef476f","#ffd60a","#80b918","#ff9f1c",
    ]

    # ---------- JSON blobs for JS ----------
    import json as _json
    j = lambda o: _json.dumps(o)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>VC Analysis Dashboard</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet"/>
<style>
  :root{{
    --bg:#0a0e1a;--panel:#111827;--border:#1f2d45;
    --accent:#00d4aa;--accent2:#7c5cbf;--accent3:#ff6b6b;
    --text:#e2e8f0;--muted:#64748b;--pos:#00d4aa;--neg:#ff6b6b;
  }}
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:var(--bg);color:var(--text);font-family:'Space Grotesk',sans-serif;min-height:100vh}}
  .header{{padding:32px 40px 20px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between}}
  .header h1{{font-size:1.6rem;font-weight:700;letter-spacing:-.5px}}
  .header h1 span{{color:var(--accent)}}
  .header .sub{{font-size:.8rem;color:var(--muted);margin-top:4px;font-family:'JetBrains Mono',monospace}}
  .badge{{background:var(--accent);color:#000;font-size:.7rem;font-weight:700;padding:3px 10px;border-radius:20px;letter-spacing:.5px}}
  .kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;padding:24px 40px}}
  .kpi{{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:20px 24px;position:relative;overflow:hidden}}
  .kpi::before{{content:'';position:absolute;top:0;left:0;width:3px;height:100%;background:var(--accent)}}
  .kpi .label{{font-size:.72rem;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-bottom:8px}}
  .kpi .value{{font-size:1.9rem;font-weight:700;font-family:'JetBrains Mono',monospace;color:var(--accent)}}
  .kpi .detail{{font-size:.75rem;color:var(--muted);margin-top:4px}}
  .grid{{display:grid;gap:20px;padding:0 40px 40px}}
  .grid-2{{grid-template-columns:1fr 1fr}}
  .grid-3{{grid-template-columns:2fr 1fr}}
  .card{{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:24px}}
  .card h2{{font-size:.8rem;font-weight:600;text-transform:uppercase;letter-spacing:1.5px;color:var(--muted);margin-bottom:16px}}
  .plot{{width:100%;height:300px}}
  .plot-lg{{width:100%;height:340px}}
  table{{width:100%;border-collapse:collapse;font-size:.82rem}}
  thead tr{{border-bottom:1px solid var(--border)}}
  th{{color:var(--muted);font-weight:600;text-transform:uppercase;font-size:.7rem;letter-spacing:.8px;padding:8px 12px;text-align:left}}
  td{{padding:9px 12px;border-bottom:1px solid #1a2433}}
  td.num{{font-family:'JetBrains Mono',monospace;text-align:right}}
  td.pos{{color:var(--pos);font-weight:700}}
  tr:last-child td{{border:none}}
  tr:hover td{{background:#151f30}}
  @media(max-width:900px){{
    .kpis{{grid-template-columns:repeat(2,1fr);padding:16px 20px}}
    .grid{{padding:0 20px 32px}}
    .grid-2,.grid-3{{grid-template-columns:1fr}}
    .header{{padding:20px}}
  }}
</style>
</head>
<body>

<div class="header">
  <div>
    <h1>Venture Capital <span>Analysis Dashboard</span></h1>
    <div class="sub">2019 – 2024 · {total_deals} deals · Synthetic dataset</div>
  </div>
  <div class="badge">LIVE ANALYTICS</div>
</div>

<!-- KPIs -->
<div class="kpis">
  <div class="kpi">
    <div class="label">Total Deployed Capital</div>
    <div class="value">${total_inv:,}M</div>
    <div class="detail">Across all stages & sectors</div>
  </div>
  <div class="kpi" style="--accent:var(--accent2)">
    <div class="label">Total Deals</div>
    <div class="value" style="color:var(--accent2)">{total_deals}</div>
    <div class="detail">2019 – 2024</div>
  </div>
  <div class="kpi" style="--accent:var(--accent3)">
    <div class="label">Avg. Valuation</div>
    <div class="value" style="color:var(--accent3)">${avg_val}M</div>
    <div class="detail">Median at deal close</div>
  </div>
  <div class="kpi" style="--accent:#ffd166">
    <div class="label">Top Sector</div>
    <div class="value" style="color:#ffd166;font-size:1.1rem;margin-top:6px">{top_sector}</div>
    <div class="detail">${round(sec_data[top_sector]['amount']):,}M deployed</div>
  </div>
</div>

<!-- Row 1: sector bar + stage donut -->
<div class="grid grid-2">
  <div class="card">
    <h2>Investment by Sector ($M)</h2>
    <div id="barSec" class="plot"></div>
  </div>
  <div class="card">
    <h2>Stage Distribution by Capital</h2>
    <div id="donutStage" class="plot"></div>
  </div>
</div>

<!-- Row 2: quarterly trend (full width) -->
<div class="grid">
  <div class="card">
    <h2>Quarterly Investment Activity</h2>
    <div id="qtrLine" class="plot-lg"></div>
  </div>
</div>

<!-- Row 3: valuation growth + HHI -->
<div class="grid grid-2">
  <div class="card">
    <h2>Avg. Valuation Growth — Top 5 Sectors ($M)</h2>
    <div id="valLine" class="plot"></div>
  </div>
  <div class="card">
    <h2>Market Concentration (HHI)</h2>
    <div id="hhiBar" class="plot"></div>
  </div>
</div>

<!-- Row 4: VC capital + emerging table -->
<div class="grid grid-3">
  <div class="card">
    <h2>Top VCs by Deployed Capital ($M)</h2>
    <div id="vcBar" class="plot"></div>
  </div>
  <div class="card">
    <h2>Emerging Sectors (YoY Deal Growth)</h2>
    <table>
      <thead><tr><th>Sector</th><th>YoY Δ</th><th>2022</th><th>2023</th></tr></thead>
      <tbody>{emerg_rows}</tbody>
    </table>
  </div>
</div>

<script>
const PALETTE = {j(PALETTE)};
const layout_base = {{
  paper_bgcolor:'rgba(0,0,0,0)',
  plot_bgcolor:'rgba(0,0,0,0)',
  font:{{family:'Space Grotesk',color:'#e2e8f0',size:11}},
  margin:{{t:10,b:40,l:50,r:10}},
  xaxis:{{gridcolor:'#1f2d45',zerolinecolor:'#1f2d45'}},
  yaxis:{{gridcolor:'#1f2d45',zerolinecolor:'#1f2d45'}},
  showlegend:false,
  hoverlabel:{{bgcolor:'#1f2d45',bordercolor:'#00d4aa',font:{{family:'JetBrains Mono',size:12}}}},
}};
const cfg = {{displayModeBar:false,responsive:true}};

// 1. Investment by Sector
Plotly.newPlot('barSec',[{{
  type:'bar', orientation:'h',
  x:{j(bar_sec_amt[::-1])},
  y:{j(bar_sec_x[::-1])},
  text:{j([f"${a}M" for a in bar_sec_amt[::-1]])},
  textposition:'outside',
  marker:{{color:{j(PALETTE[:len(bar_sec_x)])[::-1] if True else j(PALETTE)},opacity:.9}},
  hovertemplate:'<b>%{{y}}</b><br>$%{{x}}M<extra></extra>',
}}],{{...layout_base,margin:{{t:10,b:40,l:110,r:70}},xaxis:{{...layout_base.xaxis,title:'$M'}}}},cfg);

// 2. Stage donut
Plotly.newPlot('donutStage',[{{
  type:'pie', hole:.55,
  labels:{j(donut_labels)},
  values:{j(donut_vals)},
  marker:{{colors:PALETTE}},
  textinfo:'label+percent',
  hovertemplate:'<b>%{{label}}</b><br>$%{{value}}M<extra></extra>',
}}],{{
  ...layout_base,
  showlegend:false,
  margin:{{t:20,b:20,l:20,r:20}},
  annotations:[{{text:'Capital<br>Mix',x:0.5,y:0.5,font:{{size:12,color:'#64748b'}},showarrow:false}}],
}},cfg);

// 3. Quarterly trend
const qtrs={j(quarters)};
const qAmts={j(q_amounts)};
const qCnts={j(q_counts)};
Plotly.newPlot('qtrLine',[
  {{type:'scatter',mode:'lines+markers',name:'Capital ($M)',x:qtrs,y:qAmts,
    line:{{color:'#00d4aa',width:2.5}},marker:{{size:5}},
    hovertemplate:'%{{x}}<br><b>$%{{y}}M</b><extra></extra>',
    fill:'tozeroy',fillcolor:'rgba(0,212,170,.07)',
  }},
  {{type:'scatter',mode:'lines+markers',name:'Deal Count',x:qtrs,y:qCnts,
    yaxis:'y2',line:{{color:'#ffd166',width:2,dash:'dot'}},marker:{{size:5}},
    hovertemplate:'%{{x}}<br><b>%{{y}} deals</b><extra></extra>',
  }},
],{{
  ...layout_base,showlegend:true,
  legend:{{x:.01,y:.95,bgcolor:'rgba(0,0,0,0)',font:{{size:11}}}},
  yaxis:{{...layout_base.yaxis,title:'Capital ($M)'}},
  yaxis2:{{overlaying:'y',side:'right',gridcolor:'rgba(0,0,0,0)',title:'Deals',color:'#ffd166'}},
}},cfg);

// 4. Valuation growth multi-line
const valYears={j(years_all)};
const valData={j(val_lines)};
const valTraces=Object.entries(valData).map(([s,vals],i)=>{{
  return{{type:'scatter',mode:'lines+markers',name:s,x:valYears,y:vals,
    line:{{color:PALETTE[i],width:2}},marker:{{size:5}},
    hovertemplate:`${{s}}<br>%{{x}}: <b>$%{{y}}M</b><extra></extra>`,
  }};
}});
Plotly.newPlot('valLine',valTraces,{{...layout_base,showlegend:true,
  legend:{{x:.01,y:.99,bgcolor:'rgba(0,0,0,0)',font:{{size:10}}}},
  yaxis:{{...layout_base.yaxis,title:'Avg Valuation ($M)'}},
  margin:{{t:10,b:40,l:65,r:10}},
}},cfg);

// 5. HHI
Plotly.newPlot('hhiBar',[{{
  type:'bar',x:{j(hhi_years)},y:{j(hhi_vals)},
  marker:{{color:{j(hhi_vals)},colorscale:[['0','#1f2d45'],['1','#7c5cbf']],showscale:false}},
  hovertemplate:'%{{x}}<br>HHI: <b>%{{y}}</b><extra></extra>',
  text:{j(hhi_vals)},textposition:'outside',
}}],{{
  ...layout_base,
  yaxis:{{...layout_base.yaxis,title:'HHI Score'}},
  margin:{{t:10,b:40,l:55,r:10}},
  shapes:[{{type:'line',x0:{j(hhi_years)}[0],x1:{j(hhi_years)}[-1],y0:1500,y1:1500,
    line:{{color:'#ff6b6b',dash:'dash',width:1.5}}}}],
  annotations:[{{x:{j(hhi_years)}[-1],y:1500,text:'Moderate concentration',
    showarrow:false,font:{{size:10,color:'#ff6b6b'}},xanchor:'right',yanchor:'bottom'}}],
}},cfg);

// 6. VC bar
Plotly.newPlot('vcBar',[{{
  type:'bar',
  x:{j(vc_vals)},y:{j(vc_names)},
  orientation:'h',
  marker:{{color:'#7c5cbf',opacity:.85}},
  text:{j([f"${v}M" for v in vc_vals])},textposition:'outside',
  hovertemplate:'<b>%{{y}}</b><br>$%{{x}}M<extra></extra>',
}}],{{
  ...layout_base,
  margin:{{t:10,b:40,l:140,r:65}},
  xaxis:{{...layout_base.xaxis,title:'Capital Deployed ($M)'}},
}},cfg);
</script>
</body>
</html>"""
    return html


# ── CLI analytics report ─────────────────────────────────────────────────────

def print_report():
    print("\n" + "═"*60)
    print("  VENTURE CAPITAL ANALYSIS — SUMMARY REPORT")
    print("═"*60)

    sec = investment_by_sector()
    print("\n📊 INVESTMENT BY SECTOR (Top 5)")
    for s in sorted(sec, key=lambda x: -sec[x]["amount"])[:5]:
        bar = "█" * int(sec[s]["amount"] / 60)
        print(f"  {s:<20} ${sec[s]['amount']:>7,.0f}M  {bar}")

    stg = investment_by_stage()
    print("\n🎯 INVESTMENT BY STAGE")
    for stage in STAGES:
        d = stg.get(stage, {"amount": 0, "count": 0})
        print(f"  {stage:<12} ${d['amount']:>7,.0f}M   ({d['count']} deals)")

    hhi = market_concentration_hhi()
    print("\n📈 MARKET CONCENTRATION (HHI)")
    for yr, score in hhi.items():
        label = "High" if score > 2500 else "Moderate" if score > 1500 else "Low"
        print(f"  {yr}: {score:,.0f}  [{label}]")

    print("\n🚀 EMERGING SECTORS (>25% YoY deal growth)")
    for e in emerging_sectors():
        print(f"  {e['sector']:<20} +{e['yoy_growth_pct']}%  "
              f"({e['deals_2022']}→{e['deals_2023']} deals)")

    print("\n💼 TOP VCs BY DEPLOYED CAPITAL")
    for vc, cap in list(top_vc_by_deployed_capital().items())[:5]:
        print(f"  {vc:<25} ${cap:,.0f}M")

    print("\n" + "═"*60)


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print_report()
    html = build_dashboard()
    out = "vc_dashboard.html"
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\n✅ Dashboard saved → {out}")
    print("   Open it in any browser — no server needed.\n")
