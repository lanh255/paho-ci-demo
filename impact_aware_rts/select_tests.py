"""Impact-Aware RTS-TCP (che do nhanh) cho demo GitHub Actions tren Paho.

Buoc 1  Lay danh sach file bi sua trong commit (git diff).
Buoc 2  Phan tich anh huong: file bi sua + cac file phu thuoc truc tiep vao chung.
Buoc 3  Chon ca kiem thu dung file bi sua / bi anh huong, hoac vua loi gan day.
Buoc 4  Xep cac ca da chon theo diem Random Forest (cao truoc).

Quan he phu thuoc, ty le loi gan day va diem Random Forest duoc tinh san
tai build 763199594 (file paho_763199594.json), vi cong cu Understand
khong cai duoc tren may chu cua GitHub Actions.

Cach dung:
  python select_tests.py <file_bi_sua_1> <file_bi_sua_2> ...
In ra moi dong "<module> <ten_lop_day_du>" theo thu tu se chay,
va ghi bang tom tat vao $GITHUB_STEP_SUMMARY neu co.
"""
import json
import os
import sys
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "paho_763199594.json").read_text(encoding="utf-8"))


def class_name(path):
    module, rest = path.split("/src/test/java/", 1)
    return module, rest[:-len(".java")].replace("/", ".")


def main(changed):
    changed = {c.strip() for c in changed if c.strip().endswith(".java")}
    impacted = set()
    for c in changed:
        impacted.update(DATA["depends"].get(c, []))
    impacted -= changed

    chosen = []
    for path, t in DATA["tests"].items():
        direct = sum(u in changed for u in t["uses"])
        indirect = sum(u in impacted for u in t["uses"])
        recent = t["recent_fail_rate"] > 0
        if direct or indirect or recent:
            reason = "dùng file bị sửa" if direct else ("dùng file bị ảnh hưởng" if indirect else "vừa lỗi gần đây")
            chosen.append((t["score"] if t["score"] is not None else float("-inf"), path, reason))
    chosen.sort(key=lambda x: -x[0])

    for _, path, _ in chosen:
        print(*class_name(path))

    lines = [
        "## Impact-Aware RTS-TCP: chọn và xếp thứ tự ca kiểm thử",
        "",
        f"- File bị sửa ({len(changed)}): " + (", ".join(f"`{Path(c).name}`" for c in sorted(changed)) or "không có file Java"),
        f"- File bị ảnh hưởng: {len(impacted)}",
        f"- **Chọn {len(chosen)}/{len(DATA['tests'])} ca kiểm thử**, xếp theo điểm Random Forest:",
        "",
        "| Thứ tự | Ca kiểm thử | Mô-đun | Điểm | Lý do chọn |",
        "|---|---|---|---|---|",
    ]
    for i, (s, path, reason) in enumerate(chosen, 1):
        module, cls = class_name(path)
        lines.append(f"| {i} | {cls.rsplit('.', 1)[1]} | {'mqttv5' if 'mqttv5' in module else 'mqttv3'} | {s:.2f} | {reason} |")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    else:
        print("\n".join(lines), file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
