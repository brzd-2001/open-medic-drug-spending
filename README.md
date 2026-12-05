# Where is French drug spending growing, and why?

**A consulting-style analysis of every outpatient drug reimbursement in France, 2019–2025**

[**▶ Open the interactive dashboard**](https://brzd-2001.github.io/open-medic-drug-spending/) · Python · DuckDB · pandas · Plotly · Open data (Open Medic, Assurance Maladie)

---

## The question

The French national health insurance (Assurance Maladie) reimbursed **€27.4 bn** of drugs dispensed in community pharmacies in 2025, up from €19.1 bn in 2019. For a payer, a regulator or a pharma company, the questions are the same:

1. **What is driving the growth?** More patients, higher prices or new drugs?
2. **Where is it concentrated?** Which therapeutic areas, molecules and prescribers?
3. **Which levers are left?** How much is still on the table from generics and biosimilars?

## Executive summary

| # | Finding | Evidence |
|---|---|---|
| 1 | **Spending is rising on cost, not on volume.** | +43% spending (6.2% a year) for +1% boxes; the average reimbursed cost per box went from €8.28 to €11.79 |
| 2 | **Price regulation is working but is outpaced.** | Cheaper boxes of existing drugs saved €4.4 bn (€3.7–5.1 bn depending on the method); more volume of existing, increasingly expensive drugs added €7.3 bn and drugs launched since 2019 added €5.8 bn |
| 3 | **Growth is highly concentrated.** | 10 of ~80 therapeutic classes = 92% of the increase; one molecule (tafamidis, cardiac amyloidosis) = 12% of it on its own |
| 4 | **Hospitals drive it.** | Drugs prescribed by hospital doctors and dispensed in community pharmacies: +76% since 2019, **70% of the growth**; GP prescriptions: +12% |
| 5 | **Generics are a mature lever; biosimilars are just starting.** | 87% of boxes are generics where a generic exists (≈ €0.4 bn left). Ustekinumab biosimilars have been sold since 2024, yet the originator still holds 81% of boxes. Aflibercept, omalizumab and denosumab biosimilars only arrived in 2025: that next wave is worth ≈ €0.3 bn a year, an order of magnitude |

All amounts are reimbursements **before the confidential rebates** that manufacturers pay back to the state. These rebates rose from €1.2 bn in 2016 to €9.0 bn in 2024 ([DREES](https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse/les-dossiers-de-la-drees/260701_medicaments-remboursables)), so net growth is markedly lower than the gross figures above.

### Recommendations

1. **Focus cost-containment on a short list.** Fifty molecules (under 5% of the 1,097 reimbursed) make up 48% of spending: monitor and renegotiate these, starting with oncology, immunology, tafamidis and cystic fibrosis.
2. **Manage hospital-initiated prescriptions as a budget of their own.** They are now half of community drug spending and most of its growth. Prescription guidelines and feedback to hospitals have more impact than targeting GPs.
3. **Make the next biosimilar wave count from day one.** Ustekinumab shows the risk: two years after biosimilars arrived, the originator still holds 81% of boxes. Aflibercept, omalizumab and denosumab biosimilars arrived in 2025, and aflibercept alone represents ≈ €220 M of indicative savings. Older markets show what is reachable (originator down to 32% of boxes for adalimumab, 4% for filgrastim): apply the same levers (substitution at the pharmacy, prescriber incentives) from launch.
4. **Plan for paediatric rare-disease therapies.** Spending on under-20s doubled (+104%), driven by cystic fibrosis treatments and vaccines. These high-cost, long-duration treatments need multi-year budgeting.

---

## 1. Spending grew 43% while volume stayed flat

![Spending vs volume](outputs/figures/01_spending_vs_volume.png)

## 2. Cheaper boxes did not offset volume growth and new drugs

![Growth bridge](outputs/figures/02_growth_bridge.png)

The bridge splits the €8.3 bn increase molecule by molecule:
- **Volume**: change in boxes of each molecule sold both years, valued at its average 2019/2025 cost per box. The number of boxes is flat overall, so this effect comes from boxes moving towards expensive molecules (e.g. tafamidis, apixaban, aflibercept).
- **Price & mix**: change in each molecule's reimbursed cost per box (price cuts, generic entry, pack-size changes), valued at its average 2019/2025 boxes.
- The split between volume and price depends on the method. Valuing each effect at the average of both years is the symmetric choice; holding prices or volumes at one year instead moves price & mix between −€3.7 bn and −€5.1 bn.
- **Launches / withdrawals**: molecules reimbursed in 2025 but not in 2019, and the reverse.

## 3. Ten therapeutic classes explain 92% of the growth

![Growth by class](outputs/figures/03_growth_by_class.png)

## 4. A handful of recent drugs drive the increase

![Top molecules](outputs/figures/04_top_molecules.png)

## 5. Hospital prescriptions drive most of the growth

![Prescribers](outputs/figures/05_prescribers.png)

## 6. The next biosimilar wave is just starting

![Biosimilars](outputs/figures/06_biosimilars.png)

---

## Data

**[Open Medic](https://www.data.gouv.fr/datasets/open-medic-base-complete-sur-les-depenses-de-medicaments-interregimes)** (Assurance Maladie, licence Etalab 2.0): every drug reimbursed in community pharmacies by all French health insurance schemes, one file per year. Each row is a drug pack (CIP13 code, ATC class) × patient age group × sex × region × prescriber specialty, with the number of boxes, the reimbursable base and the amount reimbursed. That is ~1.9 million rows and ~500 MB per year, about 13 million rows for 2019–2025.

## Method

| Step | Script | What it does |
|---|---|---|
| 1 | `src/download.py` | Downloads the yearly zips from the Assurance Maladie open-data site |
| 2 | `src/build_dataset.py` | Re-encodes and parses the raw CSVs (French number formats change between years) with DuckDB, then aggregates them into three small Parquet tables (`data/processed/`) |
| 3 | `src/analysis.py` | Harmonises ATC codes to the 2025 version, then computes growth by class and molecule, the growth bridge, prescriber / age / region splits, concentration, and generic and biosimilar uptake. Every number above is in `outputs/tables/` |
| 4 | `src/figures.py` | Static charts for this README |
| 5 | `src/dashboard.py` | Interactive dashboard (`docs/index.html`, served by GitHub Pages) |

```bash
pip install -r requirements.txt
python src/download.py          # ~175 MB of zips, 2019-2025
python src/build_dataset.py     # ~1 min
python src/analysis.py
python src/figures.py
python src/dashboard.py
```

The processed tables are versioned, so steps 3 to 5 run without downloading anything.

### Choices and limitations

- **Gross amounts.** Figures are reimbursements before the confidential rebates that manufacturers pay to the state: €9.0 bn in 2024 according to the [DREES](https://drees.solidarites-sante.gouv.fr/publications-communique-de-presse/les-dossiers-de-la-drees/260701_medicaments-remboursables), concentrated on recent, expensive drugs. Net growth is markedly lower.
- **Community pharmacies only.** Drugs given in hospital are not in Open Medic, so this is not total drug spending.
- **ATC versions.** WHO revises the ATC classification every year. Retired codes are mapped to their 2025 equivalent through the molecule name (76 codes), so a drug that was reclassified is not counted as a launch.
- **Boxes as volume.** A box is a crude unit (pack sizes and strengths vary). The "volume" and "price & mix" effects should be read together.
- **Prescriber codes.** Code 90 is grouped as hospital and salaried doctors, 1 as GPs, the other medical codes as private specialists, and 98 / 99 as other / unknown.
- **Generic and biosimilar savings are indicative.** They value the originator's boxes at the average generic or biosimilar cost per box, without adjusting for pack size or strength. The generic flag was recoded in 2022, so generic uptake is measured on 2025 only. Biosimilar markets are identified by brand name for 14 biologics. Where biosimilars launched only in 2025, savings rest on a few hundred biosimilar boxes and their prices.
- **Regions.** Growth is not adjusted for population change.

## Repository structure

```
├── src/                  # download, build, analysis, figures, dashboard
├── data/processed/       # aggregated Parquet tables (raw files not versioned)
├── outputs/tables/       # every number used in the README (CSV)
├── outputs/figures/      # README charts (PNG)
└── docs/index.html       # interactive dashboard (GitHub Pages)
```

---

*Author: [Baptiste Roizard](https://www.linkedin.com/in/baptiste-roizard-0b3b81266), engineer (Centrale Nantes), data & bioinformatics for health.*
