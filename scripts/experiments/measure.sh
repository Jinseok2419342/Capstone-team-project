#!/usr/bin/env bash

# Record CPU, memory and temperature of the running Re:Found service, then summarise.
#   bash measure.sh          start a 50-minute recording in the background
#   bash measure.sh report   print the summary of the newest recording
set -Eeuo pipefail

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
OUT="${REFOUND_MEASURE_DIR:-${HOME}/pi-measure}"
DURATION="${REFOUND_MEASURE_SECONDS:-3000}"   # 30 min without handling + 20 min with items
IDLE="${REFOUND_MEASURE_IDLE_SECONDS:-1800}"
if [[ -n "${REFOUND_MEASURE_PID:-}" ]]; then TARGET=(--pid "${REFOUND_MEASURE_PID}" --disk-path /); else TARGET=(--service refound.service); fi

throttled() { if command -v vcgencmd >/dev/null 2>&1; then vcgencmd get_throttled || true; else echo "throttled: not available"; fi; }

case "${1:-start}" in
    start)
        if [[ -z "${REFOUND_MEASURE_PID:-}" ]] && ! systemctl is-active --quiet refound.service; then
            echo "refound.service가 켜져 있지 않습니다. 먼저 앱을 확인하세요."; exit 1
        fi
        if [[ -f "${OUT}/pid" ]] && kill -0 "$(cat "${OUT}/pid")" 2>/dev/null; then
            echo "이미 기록 중입니다. 끝난 뒤 다시 시작하세요."; exit 1
        fi
        mkdir -p "${OUT}"
        throttled >"${OUT}/throttled-before.txt"
        file="${OUT}/resource-$(date +%m%d-%H%M%S).csv"
        nohup python3 "${HERE}/monitor_pi_resources.py" "${TARGET[@]}" --output "${file}" \
            --duration "${DURATION}" >"${OUT}/log.txt" 2>&1 </dev/null &
        echo "$!" >"${OUT}/pid"
        sleep 12
        if [[ ! -s "${file}" ]] || ! kill -0 "$(cat "${OUT}/pid")" 2>/dev/null; then
            echo "기록이 시작되지 않았습니다:"; cat "${OUT}/log.txt"; exit 1
        fi
        echo "기록 시작: $(date +%H:%M)"
        echo "  1) $(date -d "+${IDLE} seconds" +%H:%M)까지 아무것도 만지지 않습니다."
        echo "  2) 그다음 $(date -d "+${DURATION} seconds" +%H:%M)까지 물건을 놓고, 옮기고, 치우기를 반복합니다."
        echo "  3) 끝나면: bash ${HERE}/measure.sh report"
        ;;
    report)
        file="$(ls -t "${OUT}"/resource-*.csv 2>/dev/null | head -n 1 || true)"
        [[ -n "${file}" ]] || { echo "기록 파일이 없습니다."; exit 1; }
        if [[ -f "${OUT}/pid" ]] && kill -0 "$(cat "${OUT}/pid")" 2>/dev/null; then echo "주의: 아직 기록 중입니다(중간 결과)."; fi
        IDLE="${IDLE}" python3 - "${file}" <<'PY'
import csv, os, sys
idle = float(os.environ["IDLE"])
with open(sys.argv[1], encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle))
if not rows:
    raise SystemExit("기록이 비어 있습니다.")
print("파일", os.path.basename(sys.argv[1]), "| 표본", len(rows), "|", rows[0]["timestamp_utc"], "~", rows[-1]["timestamp_utc"])
print("장치", rows[-1]["device_model"], "| 앱이 꺼진 표본", sum(r["process_alive"] != "1" for r in rows))
for r in rows:
    total, free = r["memory_total_mib"], r["memory_available_mib"]
    r["memory_used_mib"] = str(float(total) - float(free)) if total and free else ""
phases = (("만지지 않은 구간", 0, idle), ("그중 마지막 1/3", idle * 2 / 3, idle), ("물건을 쓴 구간", idle, float("inf")))
for name, low, high in phases:
    part = [r for r in rows if low <= float(r["elapsed_seconds"]) < high]
    print(f"== {name}: {len(part)}")
    for key in ("system_cpu_percent", "process_cpu_percent_of_device", "rss_mib", "memory_used_mib", "memory_total_mib", "temperature_c"):
        v = sorted(float(r[key]) for r in part if r[key] != "")
        if v:
            print(f"{key}: n {len(v)} mean {sum(v) / len(v):.1f} median {v[len(v) // 2]:.1f} "
                  f"p95 {v[min(len(v) - 1, int(len(v) * .95))]:.1f} min {v[0]:.1f} max {v[-1]:.1f}")
PY
        echo "시작 때 $(cat "${OUT}/throttled-before.txt") / 지금 $(throttled)"
        tail -n 1 "${OUT}/log.txt"
        ;;
    *) echo "사용법: bash measure.sh [start|report]"; exit 2 ;;
esac
