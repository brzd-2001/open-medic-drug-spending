"""Where is French outpatient drug spending growing, and why?

Reads the tables made by build_dataset.py and writes:
    outputs/tables/*.csv     every number quoted in the README
    outputs/figures/*.png    static charts for the README

Usage:
    python src/analysis.py
"""
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from codes import AGE, PRESCRIBER_GROUPS, REGION, prescriber_group

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"
FIRST, LAST = 2019, 2025


def load() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    con = duckdb.connect()
    cip = con.execute(f"SELECT * FROM '{PROC / 'cip13_year.parquet'}'").df()
    dim = con.execute(f"SELECT * FROM '{PROC / 'atc2_dimension.parquet'}'").df()
    labels = con.execute(f"SELECT * FROM '{PROC / 'atc_labels.parquet'}'").df()
    label = {(r.level, r.code): r.label for r in labels.itertuples()}
    cip, dim = harmonise_atc(cip, dim)
    return cip, dim, label


def harmonise_atc(cip: pd.DataFrame, dim: pd.DataFrame):
    """Map retired ATC codes to the latest version of the classification.

    WHO revises ATC every year (e.g. palbociclib L01XE33 -> L01EF01 in 2022), which
    would show up as one drug 'disappearing' and another 'appearing'. A retired
    ATC5 code is mapped to the latest-year code carrying the same molecule label,
    when that label points to exactly one current code.
    """
    latest = cip[cip.year == LAST][["ATC5", "L_ATC5", "ATC1", "ATC2", "ATC3", "ATC4"]].drop_duplicates("ATC5")
    current_codes = set(latest.ATC5)
    by_label = latest.groupby("L_ATC5").filter(lambda g: len(g) == 1).set_index("L_ATC5")
    retired = cip.loc[~cip.ATC5.isin(current_codes), ["ATC5", "L_ATC5"]].drop_duplicates("ATC5")
    remap = {r.ATC5: by_label.loc[r.L_ATC5, "ATC5"] for r in retired.itertuples()
             if r.L_ATC5 in by_label.index}

    cip = cip.copy()
    cip["ATC5"] = cip.ATC5.replace(remap)
    hier = latest.set_index("ATC5")
    mask = cip.ATC5.isin(hier.index) & (cip.year < LAST)
    for col in ["ATC1", "ATC2", "ATC3", "ATC4", "L_ATC5"]:
        cip.loc[mask, col] = cip.loc[mask, "ATC5"].map(hier[col])

    # dim is only used for age / sex / region / prescriber totals, so it is left as is
    print(f"ATC harmonisation: {len(remap)} retired ATC5 codes mapped to current codes")
    return cip, dim


def yearly_totals(cip):
    t = cip.groupby("year")[["REM", "BSE", "BOITES"]].sum()
    t["rem_bn"] = t.REM / 1e9
    t["boxes_m"] = t.BOITES / 1e6
    t["rem_per_box_eur"] = t.REM / t.BOITES
    t["growth_pct"] = t.REM.pct_change() * 100
    return t[["rem_bn", "boxes_m", "rem_per_box_eur", "growth_pct"]].round(3)


def growth_by(cip, key, label_level, label):
    g = cip[cip.year.isin([FIRST, LAST])].pivot_table(
        index=key, columns="year", values="REM", aggfunc="sum", fill_value=0)
    g.columns = [f"rem_{c}_m" for c in g.columns]
    g = g / 1e6
    g["delta_m"] = g[f"rem_{LAST}_m"] - g[f"rem_{FIRST}_m"]
    g["share_of_growth_pct"] = g.delta_m / g.delta_m.sum() * 100
    g["label"] = [label.get((label_level, c), c) for c in g.index]
    return g.sort_values("delta_m", ascending=False).round(1)


def molecule_growth(cip):
    g = cip[cip.year.isin([FIRST, LAST])].pivot_table(
        index=["ATC5", "L_ATC5", "ATC2"], columns="year", values="REM", aggfunc="sum", fill_value=0) / 1e6
    g.columns = [f"rem_{c}_m" for c in g.columns]
    g["delta_m"] = g[f"rem_{LAST}_m"] - g[f"rem_{FIRST}_m"]
    return g.sort_values("delta_m", ascending=False).round(1).reset_index()


def price_volume_bridge(cip):
    """Split the change in spending FIRST -> LAST into four effects, molecule by molecule.

    - new:     molecules not reimbursed in FIRST (launches, new reimbursements)
    - exits:   molecules no longer reimbursed in LAST
    - volume:  more or fewer boxes of molecules present both years
    - price & mix: change in reimbursed cost per box of those molecules (price cuts,
               generics, but also a shift towards stronger or bigger packs)

    Splitting a change in (boxes x cost per box) into a volume part and a price part
    depends on which factor is held at its old value. Each effect is therefore valued
    at the average of the FIRST and LAST values of the other factor (a symmetric,
    Shapley-style split); both one-sided versions are reported as a range.
    """
    key = "ATC5"
    a = cip[cip.year == FIRST].groupby(key)[["REM", "BOITES"]].sum()
    b = cip[cip.year == LAST].groupby(key)[["REM", "BOITES"]].sum()
    both = a.join(b, lsuffix="_0", rsuffix="_1", how="inner")
    both = both[(both.BOITES_0 > 0) & (both.BOITES_1 > 0)]
    p0 = both.REM_0 / both.BOITES_0
    p1 = both.REM_1 / both.BOITES_1
    d_boxes, d_price = both.BOITES_1 - both.BOITES_0, p1 - p0
    volume = (d_boxes * (p0 + p1) / 2).sum()
    price = (d_price * (both.BOITES_0 + both.BOITES_1) / 2).sum()
    # One-sided versions, for the range quoted in the README
    vol_lo, vol_hi = sorted([(d_boxes * p0).sum(), (d_boxes * p1).sum()])
    pr_lo, pr_hi = sorted([(d_price * both.BOITES_0).sum(), (d_price * both.BOITES_1).sum()])
    new = b.loc[~b.index.isin(both.index), "REM"].sum()
    exits = -a.loc[~a.index.isin(both.index), "REM"].sum()
    bridge = pd.DataFrame({
        "effect": [f"Spending {FIRST}", "Volume (existing drugs)", "Price & mix (existing drugs)",
                   f"Drugs launched since {FIRST}", "Drugs withdrawn", f"Spending {LAST}"],
        "eur_m": [a.REM.sum(), volume, price, new, exits, b.REM.sum()],
        "low_eur_m": [None, vol_lo, pr_lo, None, None, None],
        "high_eur_m": [None, vol_hi, pr_hi, None, None, None],
    })
    for col in ["eur_m", "low_eur_m", "high_eur_m"]:
        bridge[col] = (bridge[col].astype(float) / 1e6).round(1)
    check = a.REM.sum() + volume + price + new + exits - b.REM.sum()
    assert abs(check) < 1e3, f"bridge does not close: {check}"
    return bridge


def new_drug_classes(cip, label, top=10):
    """Which ATC2 classes do the molecules launched after FIRST belong to?"""
    first = set(cip.loc[(cip.year == FIRST) & (cip.BOITES > 0), "ATC5"])
    new = cip[(cip.year == LAST) & ~cip.ATC5.isin(first)]
    g = new.groupby("ATC2").REM.sum().sort_values(ascending=False) / 1e6
    out = g.to_frame("new_drugs_rem_m")
    out["label"] = [label.get((2, c), c) for c in out.index]
    return out.head(top).round(1)


def split_by(dim, col, mapping):
    d = dim[dim.year.isin([FIRST, LAST])].copy()
    d["group"] = d[col].map(mapping).fillna("Other / unknown")
    g = d.pivot_table(index="group", columns="year", values="REM", aggfunc="sum") / 1e6
    g.columns = [f"rem_{c}_m" for c in g.columns]
    g["delta_m"] = g[f"rem_{LAST}_m"] - g[f"rem_{FIRST}_m"]
    g["growth_pct"] = g.delta_m / g[f"rem_{FIRST}_m"] * 100
    g[f"share_{LAST}_pct"] = g[f"rem_{LAST}_m"] / g[f"rem_{LAST}_m"].sum() * 100
    g["share_of_growth_pct"] = g.delta_m / g.delta_m.sum() * 100
    return g.sort_values(f"rem_{LAST}_m", ascending=False).round(1)


def prescriber_trend(dim):
    d = dim.copy()
    d["group"] = d.PSP_SPE.map(prescriber_group)
    g = d.pivot_table(index="year", columns="group", values="REM", aggfunc="sum") / 1e9
    return g.round(3)


def concentration(cip):
    d = cip[cip.year == LAST].groupby("L_ATC5").REM.sum().sort_values(ascending=False)
    share = d.cumsum() / d.sum() * 100
    n = len(d)
    rows = []
    for k in [10, 20, 50, 100]:
        rows.append({"top_n_molecules": k, "pct_of_molecules": round(k / n * 100, 1),
                     "pct_of_spending": round(share.iloc[k - 1], 1)})
    return pd.DataFrame(rows), n


def generic_uptake(cip):
    """Molecules where both generics (TOP_GEN 1) and the reference brand (4) are sold.

    The 2022 recoding of TOP_GEN (0 = not in the generics repertoire, 1 = generic,
    4 = reference brand) is used, so this looks at LAST only.
    Savings are indicative: the brand's boxes valued at the generics' average
    reimbursed cost per box, without adjusting for pack size or strength mix.
    """
    d = cip[(cip.year == LAST) & cip.TOP_GEN.isin(["1", "4"])]
    g = d.pivot_table(index=["L_ATC5", "ATC2"], columns="TOP_GEN",
                      values=["REM", "BOITES"], aggfunc="sum", fill_value=0)
    g.columns = [f"{v}_{'gen' if t == '1' else 'ref'}" for v, t in g.columns]
    g = g[(g.BOITES_gen > 0) & (g.BOITES_ref > 0)].copy()
    g["ref_share_of_boxes_pct"] = g.BOITES_ref / (g.BOITES_ref + g.BOITES_gen) * 100
    g["ref_cost_per_box"] = g.REM_ref / g.BOITES_ref
    g["gen_cost_per_box"] = g.REM_gen / g.BOITES_gen
    g["indicative_savings_m"] = ((g.ref_cost_per_box - g.gen_cost_per_box).clip(lower=0)
                                 * g.BOITES_ref / 1e6)
    g["REM_ref_m"] = g.REM_ref / 1e6
    out = g[["REM_ref_m", "ref_share_of_boxes_pct", "ref_cost_per_box", "gen_cost_per_box",
             "indicative_savings_m"]].sort_values("indicative_savings_m", ascending=False)
    overall = {
        "generic_share_of_boxes_pct": g.BOITES_gen.sum() / (g.BOITES_gen.sum() + g.BOITES_ref.sum()) * 100,
        "molecules": len(g),
        "indicative_savings_m": g.indicative_savings_m.sum(),
    }
    return out.round(2).reset_index(), overall


# Biologics with biosimilars on the French market: originator brand(s) per molecule.
# Brands that are not interchangeable with the biosimilars (different concentration
# or formulation from the originator company) are left out of the comparison.
BIOSIMILAR_MARKETS = {
    "ADALIMUMAB": ["HUMIRA"],
    "ETANERCEPT": ["ENBREL"],
    "USTEKINUMAB": ["STELARA"],
    "DENOSUMAB": ["PROLIA", "XGEVA"],
    "RANIBIZUMAB": ["LUCENTIS"],
    "AFLIBERCEPT": ["EYLEA"],
    "TERIPARATIDE": ["FORSTEO"],
    "ENOXAPARINE": ["LOVENOX"],
    "INSULINE GLARGINE": ["LANTUS"],
    "PEGFILGRASTIM": ["NEULASTA"],
    "FILGRASTIM": ["NEUPOGEN"],
    "FOLLITROPINE ALFA": ["GONAL"],
    "TOCILIZUMAB": ["ROACTEMRA"],
    "OMALIZUMAB": ["XOLAIR"],
}
NOT_INTERCHANGEABLE = ["TOUJEO", "LYUMJEV"]


def biosimilar_uptake(cip):
    """Share of the originator brand vs biosimilars, per molecule, in LAST.

    Savings are indicative: originator boxes valued at the biosimilars' average
    reimbursed cost per box, without adjusting for strength or pack-size mix.
    """
    d = cip[(cip.year == LAST) & cip.L_ATC5.isin(BIOSIMILAR_MARKETS)].copy()
    brand = d.l_cip13.str.split().str[0].str.upper()
    d = d[~brand.isin(NOT_INTERCHANGEABLE)]
    brand = brand[d.index]
    d["originator"] = [b in BIOSIMILAR_MARKETS[m] for b, m in zip(brand, d.L_ATC5)]
    g = d.pivot_table(index="L_ATC5", columns="originator", values=["REM", "BOITES"],
                      aggfunc="sum", fill_value=0)
    g.columns = [f"{v}_{'orig' if o else 'bios'}" for v, o in g.columns]
    g = g[g.BOITES_bios > 0].copy()
    g["total_rem_m"] = (g.REM_orig + g.REM_bios) / 1e6
    g["originator_share_of_boxes_pct"] = g.BOITES_orig / (g.BOITES_orig + g.BOITES_bios) * 100
    g["orig_cost_per_box"] = g.REM_orig / g.BOITES_orig.where(g.BOITES_orig > 0)
    g["bios_cost_per_box"] = g.REM_bios / g.BOITES_bios
    g["indicative_savings_m"] = ((g.orig_cost_per_box - g.bios_cost_per_box).clip(lower=0)
                                 * g.BOITES_orig / 1e6).fillna(0)
    # Year biosimilars first appear in the data (FIRST means "on sale by FIRST")
    allyears = cip[cip.L_ATC5.isin(BIOSIMILAR_MARKETS)].copy()
    b_all = allyears.l_cip13.str.split().str[0].str.upper()
    allyears = allyears[~b_all.isin(NOT_INTERCHANGEABLE)]
    b_all = b_all[allyears.index]
    is_bios = [b not in BIOSIMILAR_MARKETS[m] for b, m in zip(b_all, allyears.L_ATC5)]
    bios_rows = allyears[is_bios]
    g["first_biosimilar_year"] = bios_rows[bios_rows.BOITES > 0].groupby("L_ATC5").year.min()
    out = g[["total_rem_m", "originator_share_of_boxes_pct", "orig_cost_per_box",
             "bios_cost_per_box", "indicative_savings_m", "first_biosimilar_year"]]
    return out.sort_values("total_rem_m", ascending=False).round(1).reset_index()


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    cip, dim, label = load()

    totals = yearly_totals(cip)
    totals.to_csv(TABLES / "yearly_totals.csv")
    cagr = (totals.rem_bn.iloc[-1] / totals.rem_bn.iloc[0]) ** (1 / (LAST - FIRST)) - 1
    print(totals, f"\nCAGR {FIRST}-{LAST}: {cagr * 100:.2f}%")

    # Full yearly series for the dashboard
    yearly = cip.groupby(["ATC2", "year"])[["REM", "BOITES"]].sum().reset_index()
    yearly["label"] = [label.get((2, c), c) for c in yearly.ATC2]
    yearly.to_csv(TABLES / "atc2_by_year.csv", index=False)
    mol_year = cip.groupby(["ATC5", "L_ATC5", "ATC2", "year"])[["REM", "BOITES"]].sum().reset_index()
    mol_year.to_csv(TABLES / "molecule_by_year.csv", index=False)

    by_atc2 = growth_by(cip, "ATC2", 2, label)
    by_atc2.to_csv(TABLES / "growth_by_atc2.csv")
    print(by_atc2.head(10))

    mol = molecule_growth(cip)
    mol.to_csv(TABLES / "growth_by_molecule.csv", index=False)
    print(mol.head(15))

    bridge = price_volume_bridge(cip)
    bridge.to_csv(TABLES / "price_volume_bridge.csv", index=False)
    print(bridge)

    newc = new_drug_classes(cip, label)
    newc.to_csv(TABLES / "new_drugs_by_atc2.csv")
    print(newc)

    presc = split_by(dim, "PSP_SPE", PRESCRIBER_GROUPS)
    presc.to_csv(TABLES / "split_prescriber.csv")
    prescriber_trend(dim).to_csv(TABLES / "prescriber_trend.csv")
    age = split_by(dim, "age", AGE)
    age.to_csv(TABLES / "split_age.csv")
    region = split_by(dim[~dim.BEN_REG.isin([0, 99])], "BEN_REG", REGION)
    region.to_csv(TABLES / "split_region.csv")
    print(presc, age, region, sep="\n\n")

    conc, n_mol = concentration(cip)
    conc.to_csv(TABLES / "concentration.csv", index=False)
    print(f"{n_mol} molecules in {LAST}\n", conc)

    gen, overall = generic_uptake(cip)
    gen.to_csv(TABLES / "generic_uptake.csv", index=False)
    print(overall, gen.head(10), sep="\n")
    pd.Series(overall).round(2).to_csv(TABLES / "generic_uptake_summary.csv", header=["value"])

    bios = biosimilar_uptake(cip)
    bios.to_csv(TABLES / "biosimilar_uptake.csv", index=False)
    new_markets = bios.first_biosimilar_year == LAST
    print(bios.to_string(),
          f"\nTotal indicative biosimilar savings: {bios.indicative_savings_m.sum():.1f} M EUR",
          f"\n  of which markets opened in {LAST}: {bios.loc[new_markets, 'indicative_savings_m'].sum():.1f} M EUR")


if __name__ == "__main__":
    main()
