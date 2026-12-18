#!/usr/bin/env bash
# Chay lan luot cac ca kiem thu theo dung thu tu he thong dua ra, ghi lai thoi diem loi dau tien.
# Cach dung: bash chay_test.sh <danh_sach.txt> "<tieu de>"
#   danh_sach.txt: moi dong "<module> <ten_lop_day_du>" (dau ra cua chon_test.py)
set -u
LIST="$1"; TITLE="${2:-Kết quả chạy ca kiểm thử}"
START=$(date +%s); STATUS=0; I=0; echo "thu_tu,ca_kiem_thu,ket_qua,thoi_gian,tinh_tu_dau" > thu_tu_chay.csv
N=$(grep -c . "$LIST")
while read -r MODULE CLS; do
  MODULE="${MODULE%$'\r'}"; CLS="${CLS%$'\r'}"
  [ -z "$MODULE" ] && continue
  I=$((I+1)); SHORT="${CLS##*.}"
  if [ ! -f "$MODULE/src/test/java/${CLS//.//}.java" ]; then
    echo "[$I/$N] $SHORT: bỏ qua (không có trong mã nguồn đang chạy)"
    echo "$I,$CLS,BO_QUA,0,$(( $(date +%s) - START ))" >> thu_tu_chay.csv; continue
  fi
  echo "::group::[$I/$N] $SHORT"
  T0=$(date +%s)
  # moi ca kiem thu toi da 600 s; qua thoi gian thi coi la loi (treo). ConnectionLossTest binh thuong mat ~340 s nen 300 s la qua ngan
  if timeout -s KILL 600 mvn -B -q -pl "$MODULE" test -Dtest="$SHORT" -DfailIfNoTests=false; then RES="✅ PASS"
  else
    pkill -9 -f surefirebooter 2>/dev/null
    RES="❌ FAIL"
  fi
  T1=$(date +%s)
  echo "::endgroup::"
  echo "[$I/$N] $SHORT: $RES ($((T1-T0)) s, tính từ đầu: $((T1-START)) s)"
  [ "$RES" = "✅ PASS" ] && KQ=PASS || KQ=FAIL
  echo "$I,$CLS,$KQ,$((T1-T0)),$((T1-START))" >> thu_tu_chay.csv
done < "$LIST"
# thoi gian chay test tinh truoc khi chay lai (phan chay lai khong tinh)
TOTAL=$(( $(date +%s) - START ))
# chay lai cac lop FAIL mot lan: lop nao chay lai dat la chap chon (khong tinh la loi)
bash "$(dirname "$0")/chay_lai_loi.sh"; STATUS=$?
read -r FF_SEC FF_CLS < <(awk -F, 'NR > 1 && $3 == "FAIL" { print $5, $2; exit }' thu_tu_chay.csv)
{
  echo "## $TITLE"; echo ""
  if [ -n "${FF_SEC:-}" ]; then echo "**Lỗi đầu tiên (${FF_CLS##*.}) lộ ra sau ${FF_SEC} s** · tổng thời gian chạy test: ${TOTAL} s"
  else echo "**Không có ca kiểm thử nào lỗi** · tổng thời gian chạy test: ${TOTAL} s"; fi
  [ -f /tmp/chap_chon.md ] && cat /tmp/chap_chon.md
  echo ""
  echo "| Thứ tự | Ca kiểm thử | Kết quả | Thời gian | Tính từ đầu |"
  echo "|---|---|---|---|---|"
  tail -n +2 thu_tu_chay.csv | while IFS=, read -r STT CLS KQ TG TU; do
    case "$KQ" in PASS) R="✅ PASS";; FAIL) R="❌ FAIL";; CHAP_CHON) R="⚠️ chập chờn";; *) R="⏭ bỏ qua"; TG="–"; TU="–";; esac
    [ "$TG" != "–" ] && TG="$TG s" && TU="$TU s"
    echo "| $STT | ${CLS##*.} | $R | $TG | $TU |"
  done
} >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
exit $STATUS
