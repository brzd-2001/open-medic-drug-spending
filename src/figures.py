"""Static charts for the README, drawn from outputs/tables/*.csv.

Usage:
    python src/figures.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from labels_en import atc2_en, molecule_en

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
FIG = ROOT / "outputs" / "figures"

# Palette (validated categorical order) and chart chrome
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
RED, GRAY = "#ec4647", "#9c9c9c"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlesize": 13,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 26,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "figure.dpi": 150, "savefig.bbox": "tight",
    "savefig.facecolor": "white",
})


def subtitle(ax, text):
    ax.text(0, 1.025, text, transform=ax.transAxes, color=INK2, fontsize=9.5, va="bottom")


def source(fig):
    fig.text(0.01, -0.02, "Source: Open Medic (Assurance Maladie), outpatient reimbursements, all schemes. "
             "Analysis: Baptiste Roizard.", color=INK2, fontsize=7.5)


def fig_spending_vs_volume():
    t = pd.read_csv(TABLES / "yearly_totals.csv", index_col="year")
    idx = pd.DataFrame({"Reimbursed spending": t.rem_bn / t.rem_bn.iloc[0] * 100,
                        "Boxes dispensed": t.boxes_m / t.boxes_m.iloc[0] * 100})
    fig, ax = plt.subplots(figsize=(8, 4.2))
    # Methods:
    # 1. Summed reimbursed amounts (REM) and boxes dispensed (BOITES) over all drugs, per year, 2019-2025.
    # 2. Indexed both series to 2019 = 100 so they share one axis.
    for col, color in [("Reimbursed spending", BLUE), ("Boxes dispensed", ORANGE)]:
        ax.plot(idx.index, idx[col], color=color, lw=2, marker="o", ms=4)
        last = idx[col].iloc[-1]
        ax.annotate(f"{col}\n{last:.0f}", (idx.index[-1], last), xytext=(8, 0),
                    textcoords="offset points", va="center", color=INK, fontsize=9)
    ax.set_xlim(2018.7, 2026.3)
    ax.set_xticks(range(2019, 2026))
    ax.set_ylim(90, 150)
    ax.set_ylabel("Index, 2019 = 100")
    ax.grid(axis="x", visible=False)
    ax.set_title("Spending grew 43% while the number of boxes stayed flat")
    subtitle(ax, f"{t.rem_bn.iloc[0]:.1f} to {t.rem_bn.iloc[-1]:.1f} bn EUR reimbursed; "
                 f"average cost per box {t.rem_per_box_eur.iloc[0]:.2f} to {t.rem_per_box_eur.iloc[-1]:.2f} EUR")
    source(fig)
    fig.savefig(FIG / "01_spending_vs_volume.png")
    plt.close(fig)


def fig_bridge():
    b = pd.read_csv(TABLES / "price_volume_bridge.csv")
    b["bn"] = b.eur_m / 1e3
    fig, ax = plt.subplots(figsize=(8, 4.4))
    # Methods:
    # 1. Grouped reimbursed spending by molecule (ATC5, harmonised to the 2025 ATC version) for 2019 and 2025.
    # 2. Molecules sold both years: volume effect = change in boxes x average 2019/2025 cost per box;
    #    price & mix = change in cost per box x average 2019/2025 boxes (symmetric split; one-sided versions give the range).
    # 3. Molecules first reimbursed after 2019 count as launches; molecules gone by 2025 as withdrawals.
    # 4. The five effects add up exactly to the 2025 total (checked in analysis.py).
    running = 0
    labels = ["2019\nspending", "Volume\n(existing drugs)", "Price & mix\n(existing drugs)",
              "Drugs launched\nsince 2019", "Drugs\nwithdrawn", "2025\nspending"]
    for i, v in enumerate(b.bn):
        if i in (0, len(b) - 1):
            ax.bar(i, v, color=GRAY, width=0.6)
            ax.text(i, v + 0.4, f"{v:.1f}", ha="center", fontsize=9.5, fontweight="bold")
            running = v
        else:
            bottom = running if v >= 0 else running + v
            ax.bar(i, abs(v), bottom=bottom, color=BLUE if v >= 0 else RED, width=0.6)
            ax.text(i, running + max(v, 0) + 0.4, f"{v:+.1f}", ha="center", fontsize=9.5)
            running += v
    ax.set_xticks(range(len(b)), labels, fontsize=8.5)
    ax.set_ylabel("bn EUR reimbursed")
    ax.set_ylim(0, 35)
    ax.grid(axis="x", visible=False)
    saved = -b.bn.iloc[2]
    added = b.bn.iloc[1] + b.bn.iloc[3]
    ax.set_title(f"Cheaper boxes saved {saved:.1f} bn EUR; volume and new drugs added {added:.0f} bn")
    subtitle(ax, f"Change in reimbursed spending 2019 to 2025, molecule by molecule "
                 f"(price & mix range: {b.low_eur_m.iloc[2] / 1e3:.1f} to {b.high_eur_m.iloc[2] / 1e3:.1f} bn)")
    source(fig)
    fig.savefig(FIG / "02_growth_bridge.png")
    plt.close(fig)


def hbar(ax, labels, values, color, fmt="{:+,.0f}"):
    y = range(len(values))[::-1]
    ax.barh(list(y), values, color=color, height=0.62)
    for yi, v in zip(y, values):
        ax.text(v + max(values) * 0.01, yi, fmt.format(v), va="center", fontsize=8.5)
    ax.set_yticks(list(y), labels, fontsize=9)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)


def fig_classes():
    g = pd.read_csv(TABLES / "growth_by_atc2.csv").head(10)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    # Methods:
    # 1. Summed reimbursed spending per ATC2 therapeutic class (ATC harmonised to 2025) in 2019 and 2025.
    # 2. Ranked classes by absolute increase; shows the top 10.
    labels = [f"{atc2_en(c, l)}" for c, l in zip(g.ATC2, g.label)]
    hbar(ax, labels, g.delta_m.tolist(), BLUE)
    ax.set_xlabel("Increase in reimbursed spending, 2019 to 2025 (M EUR)")
    ax.set_xlim(0, g.delta_m.max() * 1.15)
    share = g.share_of_growth_pct.sum()
    ax.set_title("Ten therapeutic classes explain most of the growth")
    subtitle(ax, f"Top 10 classes = {share:.0f}% of the 8.3 bn EUR increase, 2019 to 2025")
    source(fig)
    fig.savefig(FIG / "03_growth_by_class.png")
    plt.close(fig)


def fig_molecules():
    m = pd.read_csv(TABLES / "growth_by_molecule.csv").head(12)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    # Methods:
    # 1. Summed reimbursed spending per molecule (ATC5, harmonised to 2025) in 2019 and 2025.
    # 2. Ranked molecules by absolute increase; shows the top 12.
    hbar(ax, [molecule_en(x) for x in m.L_ATC5], m.delta_m.tolist(), BLUE)
    ax.set_xlabel("Increase in reimbursed spending, 2019 to 2025 (M EUR)")
    ax.set_xlim(0, m.delta_m.max() * 1.15)
    ax.set_title("A handful of recent drugs drive the increase")
    subtitle(ax, "Top 12 molecules by increase in reimbursed spending; tafamidis alone added 1 bn EUR")
    source(fig)
    fig.savefig(FIG / "04_top_molecules.png")
    plt.close(fig)


def fig_prescribers():
    t = pd.read_csv(TABLES / "prescriber_trend.csv", index_col="year")
    t["Other / unknown"] = t.pop("Other health professionals") + t.pop("Unknown")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    # Methods:
    # 1. Summed reimbursed spending per year by prescriber specialty (PSP_SPE).
    # 2. Grouped specialties: 90 = hospital and salaried doctors, 1 = GPs, other medical codes = private specialists,
    #    98 (other professionals) and 99 (unknown) together.
    series = [("Hospital & salaried doctors", BLUE), ("GPs (private practice)", ORANGE),
              ("Specialists (private practice)", AQUA), ("Other / unknown", YELLOW)]
    for col, color in series:
        ax.plot(t.index, t[col], color=color, lw=2, marker="o", ms=4)
        ax.annotate(f"{col}  {t[col].iloc[-1]:.1f}", (t.index[-1], t[col].iloc[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=8.5)
    ax.set_xlim(2018.7, 2027.8)
    ax.set_xticks(range(2019, 2026))
    ax.set_ylim(0, 15)
    ax.set_ylabel("bn EUR reimbursed")
    ax.grid(axis="x", visible=False)
    ax.set_title("Hospital prescriptions drive most of the growth")
    subtitle(ax, "Hospital-prescribed drugs dispensed in community pharmacies: 70% of the 2019-2025 growth")
    source(fig)
    fig.savefig(FIG / "05_prescribers.png")
    plt.close(fig)


def fig_biosimilars():
    b = pd.read_csv(TABLES / "biosimilar_uptake.csv").sort_values("originator_share_of_boxes_pct", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    # Methods:
    # 1. 2025 packs of 14 biologic molecules that have biosimilars; each pack classed as originator brand or biosimilar by brand name.
    # 2. Originator share = originator boxes / all boxes of the molecule (non-interchangeable brands Toujeo and Lyumjev left out).
    # 3. Indicative savings = originator boxes x (originator - biosimilar average reimbursed cost per box), not adjusted for strength or pack mix.
    # 4. Biosimilar launch year = first year with biosimilar boxes in Open Medic 2019-2025 (2019 means on sale by 2019).
    y = list(range(len(b)))[::-1]
    new = b.first_biosimilar_year == b.first_biosimilar_year.max()
    ax.barh(y, b.originator_share_of_boxes_pct, color=[YELLOW if n else ORANGE for n in new], height=0.62)
    for yi, s, sav, yr in zip(y, b.originator_share_of_boxes_pct, b.indicative_savings_m, b.first_biosimilar_year):
        since = "by 2019" if yr == b.first_biosimilar_year.min() else f"since {yr:.0f}"
        note = f"{s:.0f}%  ·  biosimilars {since}" + (f"  ·  ~{sav:.0f} M EUR" if sav >= 5 else "")
        ax.text(s + 1, yi, note, va="center", fontsize=8)
    ax.set_yticks(y, [molecule_en(x) for x in b.L_ATC5], fontsize=9)
    ax.set_xlim(0, 160)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Originator brand share of boxes dispensed in 2025 (%)")
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("The next biosimilar wave is just starting")
    subtitle(ax, f"Yellow: biosimilars launched in {b.first_biosimilar_year.max():.0f}. "
                 f"Indicative savings if switched: ~{b.indicative_savings_m.sum():.0f} M EUR in total")
    source(fig)
    fig.savefig(FIG / "06_biosimilars.png")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    fig_spending_vs_volume()
    fig_bridge()
    fig_classes()
    fig_molecules()
    fig_prescribers()
    fig_biosimilars()


if __name__ == "__main__":
    main()
