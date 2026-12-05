"""Build the interactive dashboard (docs/index.html, ready for GitHub Pages).

Usage:
    python src/dashboard.py
"""
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs_version

sys.path.insert(0, str(Path(__file__).resolve().parent))
from labels_en import atc2_en, molecule_en

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
DOCS = ROOT / "docs"

BLUE, ORANGE, AQUA, YELLOW, RED, GRAY = "#257de0", "#f47230", "#00b894", "#f2a600", "#ec4647", "#9c9c9c"
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"


def layout(fig, title, height=420, **kw):
    fig.update_layout(
        title=dict(text=title, x=0, xanchor="left", font=dict(size=16)),
        height=height, margin=dict(l=10, r=20, t=60, b=40),
        font=dict(family=FONT, color="#191919", size=12),
        plot_bgcolor="white", paper_bgcolor="white", hoverlabel=dict(font_family=FONT),
        **kw)
    fig.update_xaxes(showgrid=False, linecolor="#c2c2c2")
    fig.update_yaxes(gridcolor="#e7e7e7", zeroline=False)
    return fig


def class_explorer():
    y = pd.read_csv(TABLES / "atc2_by_year.csv", dtype={"ATC2": str})
    top = (y[y.year == y.year.max()].sort_values("REM", ascending=False).head(20).ATC2.tolist())
    fig = go.Figure()
    for i, code in enumerate(top):
        d = y[y.ATC2 == code].sort_values("year")
        name = atc2_en(code, d.label.iloc[0])
        fig.add_trace(go.Bar(x=d.year, y=d.REM / 1e6, name=name, visible=(i == 0), marker_color=BLUE,
                             hovertemplate="%{x}: %{y:,.0f} M EUR<extra></extra>"))
    buttons = [dict(label=f"{code} · {fig.data[i].name}", method="update",
                    args=[{"visible": [j == i for j in range(len(top))]}])
               for i, code in enumerate(top)]
    fig.update_layout(updatemenus=[dict(buttons=buttons, x=0, y=1.13, xanchor="left", showactive=True,
                                        bgcolor="white", bordercolor="#c2c2c2")])
    return layout(fig, "", yaxis_title="M EUR reimbursed", showlegend=False, height=440)


def molecule_explorer():
    m = pd.read_csv(TABLES / "molecule_by_year.csv", dtype={"ATC5": str, "ATC2": str})
    last = m.year.max()
    top = (m[m.year == last].groupby("L_ATC5").REM.sum().sort_values(ascending=False).head(40).index.tolist())
    years = list(range(m.year.min(), last + 1))
    fig = go.Figure()
    for i, mol in enumerate(top):
        d = m[m.L_ATC5 == mol].groupby("year").REM.sum().reindex(years, fill_value=0)
        fig.add_trace(go.Bar(x=years, y=d / 1e6, name=molecule_en(mol), visible=(i == 0), marker_color=ORANGE,
                             hovertemplate="%{x}: %{y:,.1f} M EUR<extra></extra>"))
    buttons = [dict(label=fig.data[i].name, method="update",
                    args=[{"visible": [j == i for j in range(len(top))]}]) for i in range(len(top))]
    fig.update_layout(updatemenus=[dict(buttons=buttons, x=0, y=1.13, xanchor="left",
                                        bgcolor="white", bordercolor="#c2c2c2")])
    return layout(fig, "", yaxis_title="M EUR reimbursed", showlegend=False, height=440)


def bridge():
    b = pd.read_csv(TABLES / "price_volume_bridge.csv")
    measure = ["absolute", "relative", "relative", "relative", "relative", "total"]
    fig = go.Figure(go.Waterfall(
        x=["2019", "Volume<br>(existing drugs)", "Price & mix<br>(existing drugs)", "Launches<br>since 2019",
           "Withdrawals", "2025"],
        y=b.eur_m / 1e3, measure=measure, text=[f"{v / 1e3:+.1f}" if m == "relative" else f"{v / 1e3:.1f}"
                                                 for v, m in zip(b.eur_m, measure)],
        textposition="outside", increasing=dict(marker_color=BLUE), decreasing=dict(marker_color=RED),
        totals=dict(marker_color=GRAY), connector=dict(line=dict(color="#c2c2c2", width=1)),
        hovertemplate="%{x}: %{y:,.2f} bn EUR<extra></extra>"))
    return layout(fig, "", yaxis_title="bn EUR", yaxis_range=[0, 35], height=400)


def prescribers():
    t = pd.read_csv(TABLES / "prescriber_trend.csv", index_col="year")
    t["Other / unknown"] = t.pop("Other health professionals") + t.pop("Unknown")
    fig = go.Figure()
    for col, color in [("Hospital & salaried doctors", BLUE), ("GPs (private practice)", ORANGE),
                       ("Specialists (private practice)", AQUA), ("Other / unknown", YELLOW)]:
        fig.add_trace(go.Scatter(x=t.index, y=t[col], name=col, mode="lines+markers",
                                 line=dict(color=color, width=2), marker=dict(size=7),
                                 hovertemplate=f"{col}<br>%{{x}}: %{{y:.2f}} bn EUR<extra></extra>"))
    return layout(fig, "", yaxis_title="bn EUR", hovermode="x unified", height=400,
                  legend=dict(orientation="h", y=-0.15))


def biosimilars():
    b = pd.read_csv(TABLES / "biosimilar_uptake.csv").sort_values("originator_share_of_boxes_pct")
    fig = go.Figure(go.Bar(
        y=[molecule_en(x) for x in b.L_ATC5], x=b.originator_share_of_boxes_pct, orientation="h",
        marker_color=[YELLOW if y == b.first_biosimilar_year.max() else ORANGE for y in b.first_biosimilar_year],
        text=[f"{s:.0f}%" for s in b.originator_share_of_boxes_pct], textposition="outside",
        customdata=b[["total_rem_m", "indicative_savings_m", "first_biosimilar_year"]],
        hovertemplate="%{y}<br>Originator share: %{x:.0f}%<br>2025 spending: %{customdata[0]:,.0f} M EUR"
                      "<br>Biosimilars since: %{customdata[2]:.0f}"
                      "<br>Indicative savings: %{customdata[1]:,.0f} M EUR<extra></extra>"))
    return layout(fig, "", xaxis_title="Originator brand share of boxes, 2025 (%)", xaxis_range=[0, 115], height=480)


def regions():
    r = pd.read_csv(TABLES / "split_region.csv").sort_values("growth_pct")
    fig = go.Figure(go.Bar(
        y=r.group, x=r.growth_pct, orientation="h", marker_color=BLUE,
        text=[f"+{g:.0f}%" for g in r.growth_pct], textposition="outside",
        customdata=r[["rem_2019_m", "rem_2025_m"]],
        hovertemplate="%{y}<br>2019: %{customdata[0]:,.0f} M EUR<br>2025: %{customdata[1]:,.0f} M EUR"
                      "<br>Growth: %{x:.1f}%<extra></extra>"))
    return layout(fig, "", xaxis_title="Growth in reimbursed spending, 2019 to 2025 (%)",
                  xaxis_range=[0, r.growth_pct.max() * 1.2], height=480)


def kpis():
    t = pd.read_csv(TABLES / "yearly_totals.csv", index_col="year")
    presc = pd.read_csv(TABLES / "split_prescriber.csv", index_col="group")
    conc = pd.read_csv(TABLES / "concentration.csv", index_col="top_n_molecules")
    first, last = t.index.min(), t.index.max()
    cagr = ((t.rem_bn.iloc[-1] / t.rem_bn.iloc[0]) ** (1 / (last - first)) - 1) * 100
    return [
        (f"{t.rem_bn.iloc[-1]:.1f} bn €", f"reimbursed in {last}"),
        (f"+{(t.rem_bn.iloc[-1] / t.rem_bn.iloc[0] - 1) * 100:.0f}%", f"since {first} ({cagr:.1f}% a year)"),
        (f"{(t.boxes_m.iloc[-1] / t.boxes_m.iloc[0] - 1) * 100:+.0f}%", "boxes dispensed"),
        (f"{presc.loc['Hospital & salaried doctors', 'share_of_growth_pct']:.0f}%", "of growth from hospital prescribers"),
        (f"{conc.loc[50, 'pct_of_spending']:.0f}%", "of spending on the top 50 molecules"),
    ]


def main():
    DOCS.mkdir(exist_ok=True)
    cfg = dict(full_html=False, include_plotlyjs=False, config={"displaylogo": False, "responsive": True})
    charts = {
        "bridge": bridge().to_html(**cfg),
        "classes": class_explorer().to_html(**cfg),
        "molecules": molecule_explorer().to_html(**cfg),
        "prescribers": prescribers().to_html(**cfg),
        "biosimilars": biosimilars().to_html(**cfg),
        "regions": regions().to_html(**cfg),
    }
    tiles = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in kpis())
    html = TEMPLATE.format(plotly=get_plotlyjs_version(), tiles=tiles, **charts)
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    print("wrote", DOCS / "index.html", f"{len(html) / 1e3:.0f} kB")


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>French outpatient drug spending 2019–2025 · Open Medic analysis</title>
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@{plotly}/plotly.min.js"></script>
<style>
  :root {{ --ink:#191919; --ink2:#666; --line:#e7e7e7; --page:#f9f9f9; --blue:#257de0; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--page); color:var(--ink); font-family:system-ui,-apple-system,"Segoe UI",sans-serif; line-height:1.5; }}
  main {{ max-width:1000px; margin:0 auto; padding:40px 20px 60px; }}
  h1 {{ font-size:30px; margin:0 0 6px; }}
  h2 {{ font-size:20px; margin:0 0 4px; }}
  .lede {{ color:var(--ink2); font-size:17px; margin:0 0 28px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin-bottom:28px; }}
  .kpi {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:16px; }}
  .kpi .v {{ font-size:28px; font-weight:700; }}
  .kpi .l {{ color:var(--ink2); font-size:13px; }}
  section {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:22px; margin-bottom:20px; }}
  section p {{ color:var(--ink2); margin:0 0 8px; }}
  .note {{ font-size:13px; color:var(--ink2); }}
  ol li {{ margin-bottom:6px; }}
  a {{ color:var(--blue); }}
</style>
</head>
<body>
<main>
<h1>Where is French drug spending growing, and why?</h1>
<p class="lede">An analysis of every outpatient drug reimbursement in France, 2019–2025 (Open Medic, Assurance Maladie), written as a consulting case.</p>

<div class="kpis">{tiles}</div>

<section>
<h2>Executive summary</h2>
<ol>
<li><b>Spending is rising on cost, not on volume.</b> The number of boxes dispensed is flat, but the average reimbursed cost per box rose by 42%.</li>
<li><b>Growth is concentrated.</b> Ten therapeutic classes, led by cancer drugs, immunology, tafamidis and cystic-fibrosis treatments, account for over 90% of the increase.</li>
<li><b>Hospitals drive it.</b> Drugs prescribed by hospital doctors and dispensed in community pharmacies make up 70% of the growth.</li>
<li><b>Generics are a mature lever; biosimilars are just starting.</b> Where both exist, 87% of boxes are generics. Ustekinumab biosimilars have been sold since 2024, yet the originator still holds 81% of boxes; aflibercept, omalizumab and denosumab biosimilars only arrived in 2025.</li>
</ol>
<p class="note">All amounts are reimbursements before the confidential rebates that manufacturers pay back to the state. These rebates rose from €1.2 bn in 2016 to €9.0 bn in 2024 (<a href="https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse/les-dossiers-de-la-drees/260701_medicaments-remboursables">DREES</a>), so net growth is markedly lower. See the <a href="https://github.com/brzd-2001/open-medic-drug-spending">repository</a> for methods and limitations.</p>
</section>

<section><h2>What changed between 2019 and 2025</h2>
<p>Molecule by molecule: more boxes of existing drugs, cheaper boxes (price cuts, generics), and drugs launched since 2019. Volume and price are split symmetrically; depending on the method, cheaper boxes saved €3.7–5.1 bn.</p>{bridge}</section>

<section><h2>Explore a therapeutic class</h2><p>Reimbursed spending per year, top 20 ATC2 classes. Pick a class from the menu.</p>{classes}</section>

<section><h2>Explore a molecule</h2><p>Top 40 molecules by 2025 spending.</p>{molecules}</section>

<section><h2>Who prescribes</h2><p>Hospital doctors' prescriptions filled in community pharmacies grew by 76%; GPs' by 12%.</p>{prescribers}</section>

<section><h2>Biosimilar uptake</h2><p>Share of boxes still dispensed as the originator brand, 2025. Yellow: biosimilars launched only in 2025. Hover for spending, launch year and indicative savings.</p>{biosimilars}</section>

<section><h2>Regions</h2><p>Growth by region of residence of the patient (not adjusted for population change).</p>{regions}</section>

<p class="note">Source: Open Medic, Assurance Maladie (data.gouv.fr), licence Etalab 2.0. Analysis and dashboard: Baptiste Roizard.</p>
</main>
</body>
</html>
"""

if __name__ == "__main__":
    main()
