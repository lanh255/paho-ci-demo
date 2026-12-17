"""Gom ket qua Maven Surefire (target/surefire-reports/TEST-*.xml) thanh CSV cung dinh dang
du lieu CI ma TCP-CI doc (RTP-Torrent *-full.csv): testName, duration (giay), count,
failures, errors, skipped. Moi lop kiem thu mot dong.

Cach dung: python gom_ket_qua.py <thu_muc_goc_kho> <file_csv_ra>
"""
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main(root, out):
    rows = {}
    for f in sorted(Path(root).glob("*/target/surefire-reports/TEST-*.xml")):
        s = ET.parse(f).getroot()
        name = s.get("name")
        r = rows.setdefault(name, [name, 0.0, 0, 0, 0, 0])
        r[1] += float(s.get("time", 0) or 0)
        for i, k in enumerate(("tests", "failures", "errors", "skipped"), 2):
            r[i] += int(s.get(k, 0) or 0)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["testName", "duration", "count", "failures", "errors", "skipped"])
        for r in rows.values():
            w.writerow([r[0], round(r[1], 3), *r[2:]])
    bad = sum(1 for r in rows.values() if r[3] + r[4] > 0)
    print(f"{len(rows)} lop kiem thu, {bad} lop loi -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
