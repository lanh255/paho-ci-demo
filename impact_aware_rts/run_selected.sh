#!/usr/bin/env bash
# Chay lan luot cac ca kiem thu da chon theo dung thu tu, ghi lai thoi diem loi dau tien.
# Dau vao: file danh sach, moi dong "<module> <ten_lop_day_du>".
set -u
LIST="$1"
START=$(date +%s)
FIRST_FAIL=""
STATUS=0
N=$(wc -l < "$LIST")
I=0
ROWS=""
while read -r MODULE CLS; do
  [ -z "$MODULE" ] && continue
  I=$((I+1))
  SHORT="${CLS##*.}"
  echo "::group::[$I/$N] $SHORT"
  T0=$(date +%s)
  if mvn -B -pl "$MODULE" test -Dtest="$SHORT" -DfailIfNoTests=false; then
    RES="✅ PASS"
  else
    RES="❌ FAIL"; STATUS=1
    if [ -z "$FIRST_FAIL" ]; then FIRST_FAIL=$(( $(date +%s) - START )); FIRST_NAME="$SHORT"; fi
  fi
  T1=$(date +%s)
  echo "::endgroup::"
  echo "[$I/$N] $SHORT: $RES ($((T1-T0)) s, tính từ đầu: $((T1-START)) s)"
  ROWS="$ROWS| $I | $SHORT | $RES | $((T1-T0)) s | $((T1-START)) s |"$'\n'
done < "$LIST"
TOTAL=$(( $(date +%s) - START ))
{
  echo "## Kết quả chạy các ca kiểm thử đã chọn"
  echo ""
  echo "| Thứ tự | Ca kiểm thử | Kết quả | Thời gian | Tính từ đầu |"
  echo "|---|---|---|---|---|"
  printf "%s" "$ROWS"
  echo ""
  echo "- Tổng thời gian chạy test: **${TOTAL} s**"
  if [ -n "$FIRST_FAIL" ]; then echo "- Lỗi đầu tiên (**$FIRST_NAME**) lộ ra sau **${FIRST_FAIL} s**"; else echo "- Không có ca kiểm thử nào lỗi"; fi
} >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
exit $STATUS
