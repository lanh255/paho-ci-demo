#!/usr/bin/env bash
# Quy trinh hien tai: chay toan bo test giong cau hinh CI goc cua Paho (.travis.yml), ghi lai thoi diem loi dau tien.
set -u
START=$(date +%s)
FIRST_FAIL=""
STATUS=0
rm -f /tmp/first_fail; echo "thu_tu,ca_kiem_thu,ket_qua,thoi_gian,tinh_tu_dau" > thu_tu_chay.csv
for MODS in "org.eclipse.paho.client.mqttv3,org.eclipse.paho.client.mqttv3.test" \
            "org.eclipse.paho.mqttv5.client,org.eclipse.paho.mqttv5.client.test"; do
  mvn -B --projects "$MODS" test 2>&1 | while IFS= read -r line; do
    echo "$line"
    # moi lop kiem thu chay xong: "Tests run: n, Failures: f, Errors: e, ..., Time elapsed: t s - in <lop>"
    if [[ "$line" =~ Tests\ run:\ [0-9]+,\ Failures:\ ([0-9]+),\ Errors:\ ([0-9]+).*Time\ elapsed:\ ([0-9.,]+).*\ in\ ([A-Za-z0-9_.$]+) ]]; then
      KQ=PASS; { [ "${BASH_REMATCH[1]}" != 0 ] || [ "${BASH_REMATCH[2]}" != 0 ]; } && KQ=FAIL
      N=$(wc -l < thu_tu_chay.csv)
      echo "$N,${BASH_REMATCH[4]},$KQ,${BASH_REMATCH[3]//,/},$(( $(date +%s) - START ))" >> thu_tu_chay.csv
    fi
    if [[ "$line" == *"<<< FAILURE!"* ]] && [ ! -f /tmp/first_fail ]; then
      echo "$(( $(date +%s) - START )) $(echo "$line" | sed -E 's/.* in ([^ ]+).*/\1/')" > /tmp/first_fail
    fi
  done
  [ "${PIPESTATUS[0]}" -ne 0 ] && STATUS=1
done
TOTAL=$(( $(date +%s) - START ))
{
  echo "## Quy trình hiện tại: chạy toàn bộ ca kiểm thử theo thứ tự cố định"
  echo ""
  echo "- Tổng thời gian chạy test: **${TOTAL} s**"
  if [ -f /tmp/first_fail ]; then
    read -r SEC NAME < /tmp/first_fail
    echo "- Lỗi đầu tiên (**${NAME##*.}**) lộ ra sau **${SEC} s**"
  else
    echo "- Không có ca kiểm thử nào lỗi"
  fi
} >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
exit $STATUS
