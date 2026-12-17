#!/usr/bin/env bash
# Quy trinh hien tai: chay toan bo test giong cau hinh CI goc cua Paho (.travis.yml), ghi lai thoi diem loi dau tien.
set -u
START=$(date +%s)
FIRST_FAIL=""
STATUS=0
for MODS in "org.eclipse.paho.client.mqttv3,org.eclipse.paho.client.mqttv3.test" \
            "org.eclipse.paho.mqttv5.client,org.eclipse.paho.mqttv5.client.test"; do
  mvn -B --projects "$MODS" test 2>&1 | while IFS= read -r line; do
    echo "$line"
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
