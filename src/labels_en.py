"""English names for the ATC classes and molecules shown in the charts.

Open Medic labels are in French, upper case and without accents; these are the
WHO ATC English names for the codes that appear in the charts. Anything not
listed falls back to the French label in title case.
"""

ATC2_EN = {
    "A10": "Diabetes drugs",
    "B01": "Antithrombotics",
    "B02": "Antihaemorrhagics (haemophilia)",
    "C09": "Renin-angiotensin drugs",
    "C10": "Lipid-lowering drugs",
    "D11": "Other dermatologicals (e.g. dupilumab)",
    "J05": "Antivirals (HIV, hepatitis)",
    "J07": "Vaccines",
    "L01": "Cancer drugs (antineoplastics)",
    "L02": "Hormone therapy for cancer",
    "L04": "Immunosuppressants",
    "M09": "Other musculoskeletal drugs",
    "N02": "Analgesics",
    "N07": "Other nervous system drugs (incl. tafamidis)",
    "R03": "Asthma & COPD drugs",
    "R07": "Other respiratory drugs (cystic fibrosis)",
    "S01": "Ophthalmologicals",
}

MOLECULE_EN = {
    "TAFAMIDIS": "Tafamidis (cardiac amyloidosis)",
    "APIXABAN": "Apixaban (anticoagulant)",
    "IVACAFTOR + TEZACAFTOR + ELEXACAFTOR": "Elexacaftor/tezacaftor/ivacaftor (cystic fibrosis)",
    "DUPILUMAB": "Dupilumab (atopic dermatitis, asthma)",
    "DAPAGLIFLOZINE": "Dapagliflozin (diabetes, heart failure)",
    "SEMAGLUTIDE": "Semaglutide (diabetes)",
    "APALUTAMIDE": "Apalutamide (prostate cancer)",
    "ANTIGENE PURIFIE DE VIRUS DU ZONA": "Recombinant shingles vaccine",
    "EMICIZUMAB": "Emicizumab (haemophilia A)",
    "OSIMERTINIB": "Osimertinib (lung cancer)",
    "VALSARTAN + SACUBITRIL": "Sacubitril/valsartan (heart failure)",
    "AFLIBERCEPT": "Aflibercept (eye disease)",
    "IVACAFTOR": "Ivacaftor (cystic fibrosis)",
    "RUXOLITINIB": "Ruxolitinib (blood cancers)",
    "ABEMACICLIB": "Abemaciclib (breast cancer)",
    "ADALIMUMAB": "Adalimumab",
    "ETANERCEPT": "Etanercept",
    "USTEKINUMAB": "Ustekinumab",
    "DENOSUMAB": "Denosumab",
    "RANIBIZUMAB": "Ranibizumab",
    "TERIPARATIDE": "Teriparatide",
    "ENOXAPARINE": "Enoxaparin",
    "INSULINE GLARGINE": "Insulin glargine",
    "PEGFILGRASTIM": "Pegfilgrastim",
    "FILGRASTIM": "Filgrastim",
    "FOLLITROPINE ALFA": "Follitropin alfa",
    "TOCILIZUMAB": "Tocilizumab",
    "OMALIZUMAB": "Omalizumab",
}


def atc2_en(code: str, fr_label: str = "") -> str:
    return ATC2_EN.get(code, (fr_label or code).capitalize())


def molecule_en(fr_label: str) -> str:
    return MOLECULE_EN.get(fr_label, fr_label.capitalize())
