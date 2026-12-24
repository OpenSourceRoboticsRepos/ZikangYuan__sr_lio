#!/usr/bin/env bash
# Play complete sequences into the SR-LIO node, one after the other, and score the trajectories.
set -eo pipefail
DATA_DIR=${DATA_DIR:-/data}
OUT_DIR=${OUT_DIR:-/out}
RATE=${RATE:-1}
SWEEP_CUT=${SWEEP_CUT:-0}
SEQUENCES=${SEQUENCES:-utbm_3}  # also: urban08 utbm_1 utbm_2
HERE=$(cd "$(dirname "$0")" && pwd)
# shellcheck disable=SC1091
source /catkin_ws/devel/setup.bash
ROS_HOME=$(mktemp -d)
export ROS_HOME ROSCONSOLE_STDOUT_LINE_BUFFERED=1
LAUNCH=
trap '[[ -z $LAUNCH ]] || kill "$LAUNCH" 2>/dev/null || true; wait' EXIT

poses() { cat "$1/pose.txt" 2>/dev/null | wc -l; }

run_sequence() {
  local name=$1 out=$OUT_DIR/$1 config utbm lidar imu last now
  if [[ $name == urban* ]]; then
    config=kaist/$name.yaml utbm=false lidar=/velodyne_points imu=/imu/data_raw
  else
    config=utbm.yaml utbm=true lidar=/hdl32e_left/velodyne_packets imu=/imu/data
  fi
  mkdir -p "$out"
  rm -f "$out"/{pose,velocity,bias,result}.txt "$out"/node.log
  echo "[demo] $name: $config, ${RATE}x, load average $(cut -d' ' -f1-3 /proc/loadavg)"
  roslaunch "$HERE/headless.launch" config:="$config" output_path:="$out" utbm:="$utbm" \
    sweep_cut:="$SWEEP_CUT" > "$out/node.log" 2>&1 &
  LAUNCH=$!
  until timeout 20 rosnode list 2>/dev/null | grep -q '^/lio_optimization$'; do
    kill -0 "$LAUNCH" || { cat "$out/node.log"; return 1; }
    sleep 1
  done
  sleep 3
  rosbag play --quiet --clock --delay=3 --rate="$RATE" "$DATA_DIR/$name.bag" \
    --topics "$lidar" "$imu" < /dev/null
  # The node keeps a queue: wait until it writes no more poses.
  last=-1
  now=$(poses "$out")
  while [[ $now != "$last" ]]; do
    sleep 10
    last=$now
    now=$(poses "$out")
  done
  echo "[demo] $name: finished, load average $(cut -d' ' -f1-3 /proc/loadavg)"
  if ! kill -0 "$LAUNCH" 2>/dev/null; then
    echo "[demo] $name: the node stopped before the end"
  fi
  kill "$LAUNCH" 2>/dev/null || true
  wait "$LAUNCH" 2>/dev/null || true
  LAUNCH=
}

for name in $SEQUENCES; do
  if [[ ! -f $DATA_DIR/$name.bag || ! -f $DATA_DIR/${name}_gt.txt ]]; then
    echo "[demo] $name is not in $DATA_DIR: run docker/fetch_data.py <data> $name on the host first"
    echo "[demo] RESULT: FAIL"
    exit 1
  fi
done
for name in $SEQUENCES; do
  run_sequence "$name"
done
# shellcheck disable=SC2086
python3 "$HERE/evaluate.py" "$DATA_DIR" "$OUT_DIR" $SEQUENCES | tee "$OUT_DIR/result.txt"
grep -q "RESULT: PASS" "$OUT_DIR/result.txt"
