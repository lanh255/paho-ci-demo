#!/usr/bin/env bash
# Phat hien ca kiem thu chap chon (flaky): sau khi chay xong, chay lai MOT lan moi lop bi FAIL.
# Neu lan chay lai PASS thi lop do la chap chon: doi ket_qua trong thu_tu_chay.csv tu FAIL thanh CHAP_CHON,
# khong tinh la loi cua commit. Ket qua Surefire cua lan chay lai ghi de file TEST-*.xml cu, nen
# gom_ket_qua.py (du lieu cho bo nao hoc them) cung ghi lop nay la dat -> bo nao khong hoc nham tu loi gia.
# Lop bi treo (thoi_gian >= TREO) khong chay lai vi ton them toi da TREO giay.
# Chay lai o cuoi (khong chay ngay khi loi) de thoi diem loi dau tien cua cac lop khac khong bi day lui.
# DA_CHAY_LAI: lop chay_test.sh da chay lai va xac nhan loi ngay luc gap, khong chay lai lan nua.
# Cach dung: bash chay_lai_loi.sh   (trong thu muc goc kho, sau chay_test.sh hoac chay_toan_bo.sh)
set -u
TREO=600   # bang gioi han moi ca trong chay_test.sh
CSV=thu_tu_chay.csv
[ -f "$CSV" ] || exit 0
# cac ca da duoc chay_test.sh ket luan la chap chon ngay luc gap
SO=$(grep -c ",CHAP_CHON," "$CSV"); CC=$(awk -F, '$3 == "CHAP_CHON" { sub(/.*\./, "", $2); printf " %s", $2 }' "$CSV")
while IFS=, read -r STT CLS KQ TG TU; do
  [ "$KQ" = "FAIL" ] || continue
  [ "$CLS" = "${DA_CHAY_LAI:-}" ] && continue
  [ "${TG%%.*}" -ge "$TREO" ] 2>/dev/null && continue
  F=$(ls */src/test/java/"${CLS//.//}".java 2>/dev/null | head -1)
  [ -z "$F" ] && continue
  MODULE="${F%%/src/test/java/*}"; SHORT="${CLS##*.}"
  echo "::group::Chạy lại $SHORT (kiểm tra chập chờn)"
  if timeout -s KILL "$TREO" mvn -B -q -pl "$MODULE" test -Dtest="$SHORT" -DfailIfNoTests=false < /dev/null; then
    echo "::endgroup::"; echo "$SHORT: chạy lại ĐẠT -> chập chờn"
    # chi doi dong co dung so thu tu nay
    awk -F, -v OFS=, -v s="$STT" 'NR > 1 && $1 == s && $3 == "FAIL" { $3 = "CHAP_CHON" } { print }' "$CSV" > "$CSV.tmp" && mv "$CSV.tmp" "$CSV"
    SO=$((SO + 1)); CC="$CC $SHORT"
  else
    pkill -9 -f surefirebooter 2>/dev/null
    echo "::endgroup::"; echo "$SHORT: chạy lại vẫn LỖI -> lỗi thật"
  fi
done < <(tail -n +2 "$CSV")
# dong tom tat cho script goi (chay_test.sh / chay_toan_bo.sh) dua vao bao cao cua job
rm -f /tmp/chap_chon.md
[ "$SO" -gt 0 ] && echo "- Phát hiện **$SO** ca kiểm thử chập chờn (lỗi lần đầu, chạy lại thì đạt), không tính là lỗi:$CC" > /tmp/chap_chon.md
# ma thoat: 1 neu con lop FAIL that su
tail -n +2 "$CSV" | cut -d, -f3 | grep -qx FAIL && exit 1
exit 0
