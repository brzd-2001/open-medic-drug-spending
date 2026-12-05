"""Turn the raw yearly Open Medic CSVs (~500 MB each) into small analysis tables.

Each raw row is one combination of drug pack (CIP13) x age group x sex x region
x prescriber specialty, with:
    BOITES  number of packs dispensed
    REM     amount reimbursed by the Assurance Maladie (EUR)
    BSE     reimbursable base, i.e. the list price basis (EUR)

Outputs (data/processed/, a few MB in total):
    cip13_year.parquet        one row per pack and year (drug-level view)
    atc2_dimension.parquet    ATC2 class x year x age / sex / region / prescriber
    atc_labels.parquet        ATC code -> label, levels 1 to 5

Usage:
    python src/build_dataset.py
"""
import io
import os
import tempfile
import zipfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = Path(os.environ.get("OPEN_MEDIC_RAW_DIR", ROOT / "data" / "raw"))
OUT_DIR = ROOT / "data" / "processed"

COLUMNS = {
    "ATC1": "VARCHAR", "l_ATC1": "VARCHAR", "ATC2": "VARCHAR", "L_ATC2": "VARCHAR",
    "ATC3": "VARCHAR", "L_ATC3": "VARCHAR", "ATC4": "VARCHAR", "L_ATC4": "VARCHAR",
    "ATC5": "VARCHAR", "L_ATC5": "VARCHAR", "CIP13": "VARCHAR", "l_cip13": "VARCHAR",
    "TOP_GEN": "VARCHAR", "GEN_NUM": "INTEGER", "age": "INTEGER", "sexe": "INTEGER",
    "BEN_REG": "INTEGER", "PSP_SPE": "INTEGER",
    "BOITES": "DOUBLE", "REM": "DOUBLE", "BSE": "DOUBLE",
}


def read_year(con, csv_path: Path, year: int) -> None:
    """Load one raw CSV into a typed DuckDB table named raw_<year>.

    Numbers are written the French way and the format changes between years
    (e.g. "1.239,01" in 2019, "135,06" in 2025), so every column is read as text
    and amounts are parsed explicitly: "." = thousands separator, "," = decimals.
    """
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE txt AS
        SELECT * FROM read_csv('{csv_path}', delim=';', header=true, all_varchar=true,
                               names={list(COLUMNS)})
    """)
    # Guard: refuse a file that uses "." as the decimal mark
    dot_decimals = con.execute(
        r"SELECT count(*) FROM txt WHERE regexp_matches(REM, '\.\d{1,2}$')").fetchone()[0]
    if dot_decimals:
        raise ValueError(f"{year}: {dot_decimals} amounts use '.' as decimal mark")

    def num(col):
        return f"CAST(replace(replace(trim({col}), '.', ''), ',', '.') AS DOUBLE) AS {col}"

    casts = []
    for col, typ in COLUMNS.items():
        if typ == "DOUBLE":
            casts.append(num(col))
        elif typ == "INTEGER":
            casts.append(f"CAST(trim({col}) AS INTEGER) AS {col}")
        else:
            casts.append(f"trim({col}) AS {col}")
    con.execute(f"CREATE OR REPLACE TABLE raw_{year} AS SELECT {year} AS year, {', '.join(casts)} FROM txt")
    con.execute("DROP TABLE txt")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    zips = sorted(RAW_DIR.glob("OPEN_MEDIC_*.zip"))
    if not zips:
        raise SystemExit(f"No OPEN_MEDIC_*.zip in {RAW_DIR}: run src/download.py first")

    con = duckdb.connect()
    con.execute("SET memory_limit='3GB'")
    cip_parts, dim_parts, label_parts = [], [], []

    for zpath in zips:
        year = int(zpath.stem.split("_")[-1])
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(zpath) as z:
            member = next(m for m in z.namelist() if m.upper().endswith(".CSV"))
            csv_path = Path(tmp) / "open_medic.csv"
            # Source files are in a legacy single-byte encoding: re-encode to UTF-8
            with z.open(member) as src, open(csv_path, "w", encoding="utf-8") as dst:
                for line in io.TextIOWrapper(src, encoding="latin-1", newline=""):
                    dst.write(line)
            read_year(con, csv_path, year)

        # Drug-level table: one row per pack and year
        con.execute(f"""
            CREATE OR REPLACE TABLE cip_{year} AS
            SELECT year, ATC1, ATC2, ATC3, ATC4, ATC5, CIP13,
                   any_value(l_cip13) AS l_cip13, any_value(L_ATC5) AS L_ATC5,
                   max(TOP_GEN) AS TOP_GEN, max(GEN_NUM) AS GEN_NUM,
                   sum(BOITES) AS BOITES, sum(REM) AS REM, sum(BSE) AS BSE
            FROM raw_{year}
            GROUP BY ALL
        """)
        # Class-level table with every descriptive dimension
        con.execute(f"""
            CREATE OR REPLACE TABLE dim_{year} AS
            SELECT year, ATC1, ATC2, age, sexe, BEN_REG, PSP_SPE, TOP_GEN,
                   sum(BOITES) AS BOITES, sum(REM) AS REM, sum(BSE) AS BSE
            FROM raw_{year}
            GROUP BY ALL
        """)
        # ATC labels at every level
        con.execute(f"""
            CREATE OR REPLACE TABLE lab_{year} AS
            SELECT DISTINCT {year} AS year, 1 AS level, ATC1 AS code, l_ATC1 AS label FROM raw_{year}
            UNION ALL SELECT DISTINCT {year}, 2, ATC2, L_ATC2 FROM raw_{year}
            UNION ALL SELECT DISTINCT {year}, 3, ATC3, L_ATC3 FROM raw_{year}
            UNION ALL SELECT DISTINCT {year}, 4, ATC4, L_ATC4 FROM raw_{year}
            UNION ALL SELECT DISTINCT {year}, 5, ATC5, L_ATC5 FROM raw_{year}
        """)
        label_parts.append(f"SELECT * FROM lab_{year}")
        total = con.execute(f"SELECT sum(REM)/1e9, count(*) FROM raw_{year}").fetchone()
        print(f"{year}: {total[1]:,} raw rows, {total[0]:.2f} bn EUR reimbursed")
        con.execute(f"DROP TABLE raw_{year}")
        cip_parts.append(f"SELECT * FROM cip_{year}")
        dim_parts.append(f"SELECT * FROM dim_{year}")

    # ATC labels (one per code, latest year wins)
    con.execute(f"""
        COPY (SELECT DISTINCT ON (level, code) level, code, label
              FROM ({' UNION ALL '.join(label_parts)})
              ORDER BY level, code, year DESC)
        TO '{OUT_DIR / 'atc_labels.parquet'}' (FORMAT parquet)
    """)
    con.execute(f"COPY ({' UNION ALL '.join(cip_parts)}) TO '{OUT_DIR / 'cip13_year.parquet'}' (FORMAT parquet)")
    con.execute(f"COPY ({' UNION ALL '.join(dim_parts)}) TO '{OUT_DIR / 'atc2_dimension.parquet'}' (FORMAT parquet)")
    for f in sorted(OUT_DIR.glob("*.parquet")):
        print(f.name, f"{f.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
