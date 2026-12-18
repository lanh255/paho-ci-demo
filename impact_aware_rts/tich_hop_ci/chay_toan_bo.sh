#!/usr/bin/env bash
# Quy trinh hien tai: chay toan bo test giong cau hinh CI goc cua Paho (.travis.yml), ghi lai thoi diem loi dau tien.
set -u
START=$(date +%s)
FIRST_FAIL=""
STATUS=0
rm -f /tmp/first_fail; echo "thu_tu,ca_kiem_thu,ket_qua,thoi_gian,tinh_tu_dau" > thu_tu_chay.csv
TREO=300   # qua 300 s khong co dong log nao: coi ca kiem thu dang chay la treo (tinh la loi), dung module
for MODS in "org.eclipse.paho.client.mqttv3,org.eclipse.paho.client.mqttv3.test" \
            "org.eclipse.paho.mqttv5.client,org.eclipse.paho.mqttv5.client.test"; do
  coproc MVN { exec mvn -B --projects "$MODS" test 2>&1; }
  MPID=$MVN_PID; exec {FD}<&"${MVN[0]}"; CUR=""
  while true; do
    if IFS= read -r -t "$TREO" -u "$FD" line; then
      echo "$line"
      [[ "$line" =~ Running\ ([A-Za-z0-9_.$]+) ]] && CUR="${BASH_REMATCH[1]}"
      # moi lop kiem thu chay xong: "Tests run: n, Failures: f, Errors: e, ..., Time elapsed: t s - in <lop>"
      if [[ "$line" =~ Tests\ run:\ [0-9]+,\ Failures:\ ([0-9]+),\ Errors:\ ([0-9]+).*Time\ elapsed:\ ([0-9.,]+).*\ in\ ([A-Za-z0-9_.$]+) ]]; then
        KQ=PASS; { [ "${BASH_REMATCH[1]}" != 0 ] || [ "${BASH_REMATCH[2]}" != 0 ]; } && KQ=FAIL
        N=$(wc -l < thu_tu_chay.csv)
        echo "$N,${BASH_REMATCH[4]},$KQ,${BASH_REMATCH[3]//,/},$(( $(date +%s) - START ))" >> thu_tu_chay.csv
      fi
      if [[ "$line" == *"<<< FAILURE!"* ]] && [ ! -f /tmp/first_fail ]; then
        echo "$(( $(date +%s) - START )) $(echo "$line" | sed -E 's/.* in ([^ ]+).*/\1/')" > /tmp/first_fail
      fi
    else
      if [ $? -gt 128 ]; then
        echo "::warning::${CUR##*.} không phản hồi sau ${TREO} s: coi là lỗi (treo), dừng module này"
        kill -9 "$MPID" 2>/dev/null; pkill -9 -f surefirebooter 2>/dev/null
        N=$(wc -l < thu_tu_chay.csv)
        echo "$N,$CUR,FAIL,$TREO,$(( $(date +%s) - START ))" >> thu_tu_chay.csv
        [ -f /tmp/first_fail ] || echo "$(( $(date +%s) - START )) $CUR" > /tmp/first_fail
        STATUS=1
      fi
      break
    fi
  done
  exec {FD}<&-
  wait "$MPID" 2>/dev/null || STATUS=1
done
# thoi gian chay test tinh truoc khi chay lai (phan chay lai khong tinh)
TOTAL=$(( $(date +%s) - START ))
# chay lai cac lop FAIL mot lan: lop nao chay lai dat la chap chon (khong tinh la loi)
MVN_STATUS=$STATUS
bash "$(dirname "$0")/chay_lai_loi.sh"; STATUS=$?
# Maven hong ma khong phai do ca chap chon (vd. khong bien dich duoc): van bao loi
[ "$MVN_STATUS" != 0 ] && ! grep -q ",CHAP_CHON," thu_tu_chay.csv && STATUS=1
read -r FF_SEC FF_CLS < <(awk -F, 'NR > 1 && $3 == "FAIL" { print $5, $2; exit }' thu_tu_chay.csv)
{
  echo "## Quy trình hiện tại: chạy toàn bộ ca kiểm thử theo thứ tự cố định"
  echo ""
  echo "- Tổng thời gian chạy test: **${TOTAL} s**"
  if [ -n "${FF_SEC:-}" ]; then echo "- Lỗi đầu tiên (**${FF_CLS##*.}**) lộ ra sau **${FF_SEC} s**"
  else echo "- Không có ca kiểm thử nào lỗi"; fi
  [ -f /tmp/chap_chon.md ] && cat /tmp/chap_chon.md
} >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
exit $STATUS
