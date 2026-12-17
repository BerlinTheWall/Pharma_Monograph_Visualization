"""Update the app data with the nine fields of the improved version (full-corpus rerun, 2026-11-30).

* reads the released dataset (pharma_extractor ____/paper_draft/release/monograph_extractions_release.csv),
  whose nine evaluated fields come from the improved version and the 14 others from the original one;
* replaces the nine fields in final__monograph_extractions.xlsx (matched by monograph ID);
* recomputes severity_score_percent and severity_category with the unchanged functions of
  online-pdf-reader/calculating_measurements/severity.ipynb, since they depend on those fields;
* keeps the previous file as final__monograph_extractions_before_v3.xlsx.

Usage: python update_data_v3.py
"""
import json
import os
import shutil

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
APP_FILE = os.path.join(HERE, "final__monograph_extractions.xlsx")
BACKUP = os.path.join(HERE, "final__monograph_extractions_before_v3.xlsx")
RELEASE = os.path.join(PROJECT, "pharma_extractor ____", "paper_draft", "release", "monograph_extractions_release.csv")
SEVERITY_NB = os.path.join(PROJECT, "online-pdf-reader", "calculating_measurements", "severity.ipynb")
NINE = ["Indication of Use", "Contraindications", "Serious warning and precautions", "Adverse Events",
        "Drug Interactions", "Kidney Function Dose Adjustment", "Liver Function Dose Adjustment",
        "Pregnancy Recommendation", "Breastfeeding Recommendation"]


def severity_functions():
    """The scoring functions of the notebook, unchanged (code up to add_severity_columns)."""
    nb = json.load(open(SEVERITY_NB, encoding="utf-8"))
    src = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    src = src[:src.index("def add_severity_columns")]
    ns = {}
    exec(src, ns)  # noqa: S102  (our own notebook: imports and function definitions only)
    return ns["calculate_severity"], ns["get_severity_category"]


def main():
    df = pd.read_excel(APP_FILE)
    rel = pd.read_csv(RELEASE).set_index("Monograph ID")
    ids = df["ID"].astype(str).str.strip().str.lower()
    assert ids.is_unique and set(ids) == set(rel.index), "the app rows and the release rows differ"
    if not os.path.exists(BACKUP):
        shutil.copy2(APP_FILE, BACKUP)
    for f in NINE:
        df[f] = ids.map(rel[f]).values
    calc, cat = severity_functions()
    pct = [calc(r)[1] for _, r in df.iterrows()]
    df["severity_score_percent"] = pct
    df["severity_category"] = [cat(p) for p in pct]
    df.to_excel(APP_FILE + ".tmp.xlsx", index=False)
    os.replace(APP_FILE + ".tmp.xlsx", APP_FILE)
    print(len(df), "rows updated; severity categories:", df["severity_category"].value_counts().to_dict())


if __name__ == "__main__":
    main()
