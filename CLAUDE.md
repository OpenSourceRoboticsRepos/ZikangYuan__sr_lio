# CLAUDE.md

SR-LIO: LiDAR-Inertial Odometry with Sweep Reconstruction (Yuan, Lang, Xu, Yang, IROS 2024,
doi 10.1109/IROS58592.2024.10802314). ROS 1 node in C++11, no GPU.

## Build and run

Upstream: catkin workspace on Ubuntu 16.04 / 18.04, `catkin_make`, then one launch file per dataset
(`launch/lio_<dataset>.launch`, `rviz:=false` for headless) and `rosbag play`. The folder `output/` must
exist before the start, or no pose is written.

Docker (see the header of `Dockerfile`):

- `Dockerfile`: Melodic, dependencies from apt, CMake 3.11.2 for FetchContent.
- `docker/fetch_data.py`: complete public bags (KAIST urban08 and three UTBM sequences) and the
  ground truth of the authors.
- `docker/run_demo.sh`: plays the bags one after the other; `docker/headless.launch` starts the node.
- `docker/evaluate.py`: ATE against Table III of the paper, `[demo] RESULT: PASS|FAIL`.

## Architecture

- `src/lioOptimization.cpp`: node, queues, IMU/LiDAR synchronisation (`getMeasurements`), sweep
  reconstruction (`buildFrame` joins the last `sweep_cut_num` segments), voxel map, output `pose.txt`.
- `src/cloudProcessing.cpp`: point times and cutting of each sweep in `sweep_cut_num` segments. Without
  a `time` field (Velodyne package of Melodic) the time comes from the azimuth.
- `src/eskfEstimator.cpp`: error-state filter and static initialisation. `src/optimize.cpp`: iterated
  update with point-to-plane residuals. `src/utility.cpp`: undistortion.
- `config/*.yaml`: one per dataset. `sweep_cut_num: 2` is the method of the paper; most
  `config/kaist/*.yaml` files, but not urban08 and urban15, have 1, which switches it off.
- `tools/nclt_to_rosbag.py`: NCLT raw packets to 7.5 Hz sweeps. `thirdLibrary/tessil-src`: robin map.

## Notes

- `pose.txt` is opened in append mode: delete it before a new run.
- Poses leave the window with a delay, so the last 2 are never written.
- Do not edit tracked upstream files for the Docker demo.
