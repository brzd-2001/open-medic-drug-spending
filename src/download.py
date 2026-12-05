"""Download the yearly Open Medic files published by the Assurance Maladie.

Open Medic = every outpatient (pharmacie de ville) drug reimbursement in France,
all insurance schemes, aggregated by drug (CIP13 / ATC), patient age group, sex,
region and prescriber specialty.

Source: https://www.data.gouv.fr/datasets/open-medic-base-complete-sur-les-depenses-de-medicaments-interregimes

Usage:
    python src/download.py --years 2019 2020 2021 2022 2023 2024 2025
"""
import argparse
import os
import re
import zipfile
from pathlib import Path

import requests

BASE = "https://open-data-assurance-maladie.ameli.fr/medicaments/"
LANDING = BASE + "download.php?Dir_Rep=Open_MEDIC_Base_Complete&Annee={year}"
# Raw zips are large (not versioned); override the location with OPEN_MEDIC_RAW_DIR
RAW_DIR = Path(os.environ.get("OPEN_MEDIC_RAW_DIR",
                              Path(__file__).resolve().parents[1] / "data" / "raw"))


def download_year(year: int, session: requests.Session) -> Path:
    out = RAW_DIR / f"OPEN_MEDIC_{year}.zip"
    if out.exists() and zipfile.is_zipfile(out):
        print(f"{year}: already downloaded")
        return out

    # The landing page holds a short-lived tokenised link to the zip
    page = session.get(LANDING.format(year=year), timeout=60)
    page.raise_for_status()
    match = re.search(r'href="\./(download_file\.php\?[^"]+\.zip)"', page.text)
    if not match:
        raise RuntimeError(f"{year}: no zip link found on the landing page")

    with session.get(BASE + match.group(1), stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(out, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
    if not zipfile.is_zipfile(out):
        out.unlink()
        raise RuntimeError(f"{year}: downloaded file is not a zip")
    print(f"{year}: {out.stat().st_size / 1e6:.0f} MB")
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=list(range(2019, 2026)))
    args = parser.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with requests.Session() as s:
        for year in args.years:
            download_year(year, s)


if __name__ == "__main__":
    main()
