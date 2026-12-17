"""Impact-Aware RTS-TCP chay truc tiep trong mot buoc cua CI (GitHub Actions).

Dau vao la danh sach file bi sua trong commit (git diff). He thong:
  1. Phan tich anh huong: file bi sua va cac file phu thuoc vao chung (Understand).
  2. Tinh cac dac trung COV_ChnCount, COV_ImpCount cho tung ca kiem thu,
     REC_RecentFailRate va diem Random Forest lay tu du lieu tinh san.
  3. Che do nhanh: chon bang rts_eval.STRATEGIES["IMP+REC"], xep theo diem (nhu rts_eval).
     Che do day du: giu toan bo, xep bang ia_extensions.ORDERINGS[<cach ONLINE chon>].
Moi quy tac chon va xep deu goi lai ham cua rts_eval.py va ia_extensions.py.

Cach dung:
  python chon_test.py fast|full <du_lieu.json> <file_bi_sua> ...
In ra moi dong "<module> <ten_lop_day_du>" theo thu tu se chay; bang tom tat ghi vao
$GITHUB_STEP_SUMMARY neu co.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rts_eval import STRATEGIES, EXPORTED  # noqa: E402
from ia_extensions import ORDERINGS  # noqa: E402

PICK = {"TCP-CI": "theo điểm Random Forest", "SOFT": "Random Forest + ưu tiên ca liên quan",
        "COST": "ưu tiên ca dễ lỗi và chạy nhanh"}


def class_name(path):
    module, rest = path.split("/src/test/java/", 1)
    return module, rest[: -len(".java")].replace("/", ".")


def main(mode, data_file, changed):
    data = json.loads(Path(data_file).read_text(encoding="utf-8"))
    changed = {c.strip() for c in changed if c.strip().endswith(".java")}
    impacted = set()
    for c in changed:
        impacted.update(data["depends"].get(c, []))
    impacted -= changed

    df = pd.DataFrame([{"Test": p, "Duration": t["duration"], "Verdict": 0,
                        "COV_ChnCount": sum(u in changed for u in t["uses"]),
                        "COV_ImpCount": sum(u in impacted for u in t["uses"]),
                        "REC_RecentFailRate": t["recent_fail_rate"],
                        "score": t["score"] if t["score"] is not None else -np.inf}
                       for p, t in data["tests"].items()])
    if mode == "fast":
        out = df[STRATEGIES[EXPORTED](df)].sort_values("score", ascending=False, kind="mergesort")
        title = f"Chế độ nhanh: chọn {len(out)}/{len(df)} ca kiểm thử (IMP+REC), xếp theo điểm Random Forest"
    else:
        df["r"] = df["score"].replace(-np.inf, np.nan).rank(pct=True).fillna(0)
        out = ORDERINGS[data["online_pick"]](df, False)
        title = (f"Chế độ đầy đủ: chạy đủ {len(out)} ca kiểm thử, ONLINE chọn cách xếp "
                 f"**{data['online_pick']}** ({PICK.get(data['online_pick'], '')})")

    for p in out.Test:
        print(*class_name(p))

    def reason(r):
        if r.COV_ChnCount > 0:
            return "dùng file bị sửa"
        if r.COV_ImpCount > 0:
            return "dùng file bị ảnh hưởng"
        return "vừa lỗi gần đây" if r.REC_RecentFailRate > 0 else "–"
    lines = [f"## {title}", "",
             "- File bị sửa: " + (", ".join(f"`{Path(c).name}`" for c in sorted(changed)) or "không có file Java"),
             f"- File bị ảnh hưởng: {len(impacted)}", "",
             "| Thứ tự | Ca kiểm thử | Điểm Random Forest | Liên quan đến thay đổi |", "|---|---|---|---|"]
    for i, r in enumerate(out.itertuples(), 1):
        s = f"{r.score:.2f}" if np.isfinite(r.score) else "–"
        lines.append(f"| {i} | {class_name(r.Test)[1].rsplit('.', 1)[1]} | {s} | {reason(r)} |")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    text = "\n".join(lines) + "\n"
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stderr.write(text)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
