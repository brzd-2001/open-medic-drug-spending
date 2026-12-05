"""Readable labels for the coded columns of Open Medic.

Source: "Descriptif des variables de la série Open Medic" (Assurance Maladie).
"""

AGE = {0: "0-19", 20: "20-59", 60: "60+", 99: "Unknown"}

SEX = {1: "Male", 2: "Female", 9: "Unknown"}

# Region of residence of the patient (INSEE region codes since 2016)
REGION = {
    5: "Overseas (DROM)",
    11: "Île-de-France",
    24: "Centre-Val de Loire",
    27: "Bourgogne-Franche-Comté",
    28: "Normandie",
    32: "Hauts-de-France",
    44: "Grand Est",
    52: "Pays de la Loire",
    53: "Bretagne",
    75: "Nouvelle-Aquitaine",
    76: "Occitanie",
    84: "Auvergne-Rhône-Alpes",
    93: "Provence-Alpes-Côte d'Azur",
    94: "Corse",
    0: "Unknown",
    99: "Unknown",
}

# Specialty of the prescriber (PSP_SPE), grouped. Codes 1-89 follow the Assurance
# Maladie specialty nomenclature; 90 = salaried prescribers (mostly hospital doctors,
# whose prescriptions are dispensed in community pharmacies); 98 = other health
# professionals (pharmacists, midwives, dentists...); 99 = unknown.
def prescriber_group(code: int) -> str:
    if code == 1:
        return "GPs (private practice)"
    if code == 90:
        return "Hospital & salaried doctors"
    if code == 98:
        return "Other health professionals"
    if code == 99:
        return "Unknown"
    return "Specialists (private practice)"


PRESCRIBER_GROUPS = {code: prescriber_group(code) for code in range(0, 100)}
