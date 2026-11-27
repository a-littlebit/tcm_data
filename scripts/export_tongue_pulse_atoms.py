"""从知识图谱构建产物中导出全部舌象、脉象原子。"""

from __future__ import annotations

import csv

from kg_common import BUILD_DIR, ROOT, write_csv

CATEGORIES = ("舌象", "脉象")
FIELDNAMES = ["原子ID", "原子名称", "类别", "来源分层"]
OUTPUT_PATH = ROOT / "data" / "generated" / "symptom" / "tongue_pulse_atoms.csv"


def main() -> None:
    source = BUILD_DIR / "nodes_bsymptom.csv"
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["category"] in CATEGORIES]

    rows.sort(key=lambda row: (CATEGORIES.index(row["category"]), row["id"]))
    output_rows = [
        {
            "原子ID": row["id"],
            "原子名称": row["name"],
            "类别": row["category"],
            "来源分层": row["source_layer"],
        }
        for row in rows
    ]
    write_csv(OUTPUT_PATH, output_rows, FIELDNAMES)


if __name__ == "__main__":
    main()
