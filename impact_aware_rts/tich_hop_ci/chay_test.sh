#!/usr/bin/env bash
# Chay lan luot cac ca kiem thu theo dung thu tu he thong dua ra, ghi lai thoi diem loi dau tien.
# Cach dung: bash chay_test.sh <danh_sach.txt> "<tieu de>"
#   danh_sach.txt: moi dong "<module> <ten_lop_day_du>" (dau ra cua chon_test.py)
set -u
LIST="$1"; TITLE="${2:-Kết quả chạy ca kiểm thử}"
START=$(date +%s); FIRST_FAIL=""; STATUS=0; I=0; ROWS=""; echo "thu_tu,ca_kiem_thu,ket_qua,thoi_gian,tinh_tu_dau" > thu_tu_chay.csv
N=$(grep -c . "$LIST")
while read -r MODULE CLS; do
  MODULE="${MODULE%$'\r'}"; CLS="${CLS%$'\r'}"
  [ -z "$MODULE" ] && continue
  I=$((I+1)); SHORT="${CLS##*.}"
  if [ ! -f "$MODULE/src/test/java/${CLS//.//}.java" ]; then
    echo "[$I/$N] $SHORT: bỏ qua (không có trong mã nguồn đang chạy)"
    ROWS="$ROWS| $I | $SHORT | ⏭ bỏ qua | – | – |"$'\n'; echo "$I,$CLS,BO_QUA,0,$(( $(date +%s) - START ))" >> thu_tu_chay.csv; continue
  fi
  echo "::group::[$I/$N] $SHORT"
  T0=$(date +%s)
  # moi ca kiem thu toi da 300 s; qua thoi gian thi coi la loi (treo)
  if timeout -s KILL 300 mvn -B -q -pl "$MODULE" test -Dtest="$SHORT" -DfailIfNoTests=false; then RES="✅ PASS"
  else
    pkill -9 -f surefirebooter 2>/dev/null
    RES="❌ FAIL"; STATUS=1
    [ -z "$FIRST_FAIL" ] && FIRST_FAIL=$(( $(date +%s) - START )) && FIRST_NAME="$SHORT"
  fi
  T1=$(date +%s)
  echo "::endgroup::"
  echo "[$I/$N] $SHORT: $RES ($((T1-T0)) s, tính từ đầu: $((T1-START)) s)"
  ROWS="$ROWS| $I | $SHORT | $RES | $((T1-T0)) s | $((T1-START)) s |"$'\n'
  [ "$RES" = "✅ PASS" ] && KQ=PASS || KQ=FAIL
  echo "$I,$CLS,$KQ,$((T1-T0)),$((T1-START))" >> thu_tu_chay.csv
done < "$LIST"
TOTAL=$(( $(date +%s) - START ))
{
  echo "## $TITLE"; echo ""
  if [ -n "$FIRST_FAIL" ]; then echo "**Lỗi đầu tiên ($FIRST_NAME) lộ ra sau ${FIRST_FAIL} s** · tổng thời gian chạy test: ${TOTAL} s"
  else echo "**Không có ca kiểm thử nào lỗi** · tổng thời gian chạy test: ${TOTAL} s"; fi
  echo ""
  echo "| Thứ tự | Ca kiểm thử | Kết quả | Thời gian | Tính từ đầu |"
  echo "|---|---|---|---|---|"
  printf "%s" "$ROWS"
} >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
exit $STATUS
