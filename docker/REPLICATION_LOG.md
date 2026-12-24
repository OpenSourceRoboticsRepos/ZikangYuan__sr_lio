---
venue: IROS
year: 2024
repo: ZikangYuan__sr_lio
url: https://github.com/ZikangYuan/sr_lio
commit: 2bcc106
paper: "SR-LIO: LiDAR-Inertial Odometry with Sweep Reconstruction"
languages: C++
ros: ROS 1 Melodic
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, Dockerfile.dockerignore, docker/fetch_data.py, docker/run_demo.sh, docker/headless.launch, docker/evaluate.py
base_image: ros:melodic-ros-core-bionic
gpu_required: "no"
data: "downloaded, 9.6 GB: the authors' bag of KAIST urban08 and three UTBM bags without images (2018-07-19, 2019-01-31, 2019-04-18), all complete, with the authors' ground truth"
demo: "default: utbm_3 only; the results below: SR-LIO with the authors' configs on 4 of the paper's 21 sequences, complete and at 1x, scored with the ATE of Table III"
run_command: docker build -t srlio:demo . && python3 docker/fetch_data.py <data> && docker run --rm --user "$(id -u):$(id -g)" -v <data>:/data:ro -v <out>:/out srlio:demo
result: partial
result_detail: "ATE in m (paper): utbm_1 7.57 (7.70), utbm_2 16.49 (16.28), utbm_3 8.93 (8.42) meet the limit of 1.25 x the paper; KAIST urban08 1.41 (0.92, limit 1.15) does not, so the demo prints FAIL; over 98.8 % of the sweeps have a pose; 4 of 21 sequences run"
fixes: "CMake 3.11.2 (FetchContent needs 3.11, Ubuntu 18.04 has 3.10); headless launch file with the config and output folder as arguments; the output folder must exist before the start"
image_size: 2.27 GB
build_minutes: 8
work_minutes: 145
date: "2026-12-23"
---

## Summary

SR-LIO is a LiDAR-inertial odometry node for ROS 1. It cuts each LiDAR sweep in two and joins the halves again, so that the filter is updated at twice the sweep rate.

It builds on Melodic without changes to the code. I ran it on four complete sequences of the paper with the authors' configs and ground truth. **On the three UTBM sequences the error agrees with the paper: -2 %, +1 % and +6 %.** On KAIST urban08 it is 1.41 m against 0.92 m, over the limit fixed before the first run. The run of all four sequences therefore prints `FAIL` and the result is `partial`. The horizontal part of that error is 0.95 m, close to the paper; whether the paper scored it that way is not known (see below).

Without sweep reconstruction the error grows on the two UTBM sequences tested, as the paper says. On urban08 the 3D error falls instead (1.41 to 1.28 m), but the horizontal error grows (0.95 to 1.02 m), as in the paper.

## Repository

- `src/lioOptimization.cpp`: node, synchronisation, sweep reconstruction, map and output. `src/cloudProcessing.cpp`: point times and cutting. `src/eskfEstimator.cpp`, `src/optimize.cpp`: filter and update.
- `config/` has one file per dataset. `sweep_cut_num: 2` is the method of the paper; 1 switches the reconstruction off.
- The README links to the authors' ground truth and to one KAIST bag on Google Drive. No Docker files, evaluation script or reference trajectories.
- The paper is identified by the DOI 10.1109/IROS58592.2024.10802314 (Crossref: same title and authors, pages 7862-7869). The numbers below come from arXiv 2210.10424v2; I did not compare them with the IEEE version.

## Steps

1. **Data.** The paper uses 21 sequences of four datasets. What I found:

   | dataset | access | size |
   |---|---|---|
   | KAIST urban08 | the authors' own bag, open | 3.77 GB |
   | UTBM (bags without images) | open | 3.10, 1.63 and 1.14 GB for the three used |
   | NCLT | open | LiDAR archives of 11.0 GB (2012-06-15) to 18.3 GB (2012-01-08), of the four checked |
   | UrbanLoco (ULHK) 2019-01-17 | open, now a ROS 2 file | 5.83 GB |

   We limited the download to 10 GB, so I took urban08 and three UTBM sequences (9.6 GB). The bags are complete.
   - The authors' `kaist_1.bag` is **urban08**, which is "kaist 2" in the paper: it lasts 308 s and its ground truth is 1556 m long (Table II: 5:07 and 1.56 km).
2. **Pass criterion, written before the first build and run, unchanged.** For every sequence: poses for at least 95 % of the reconstructed sweeps, and an ATE of at most 1.25 times "Ours" in Table III. ATE is the RMSE of the position after a rigid alignment without scale; the ground truth is interpolated at the pose times. All sequences must pass.
3. **Build.** No failure. CMake 3.11.2, the version named in the README, replaces 3.10 of Ubuntu 18.04, because `FetchContent` needs 3.11. Ceres 1.13 from apt is used instead of 1.14; the code only includes its headers.
4. **Headless run.** `docker/headless.launch` starts the same node with the same parameters as the upstream launch files, without RViz. For UTBM it also starts the Velodyne converter with the upstream settings. The node writes no poses, and gives no message, if the output folder is missing; the README says in bold to create it first (note D).
5. **Evaluator check.** The ground truth against itself, also after a rigid motion, gives zero; noise of 1 m per axis gives 1.73 m, as expected. `evo_ape -a` gives 1.413, 1.280 and 8.974 m where mine gives 1.41, 1.28 and 8.93 m (urban08, urban08 without reconstruction, utbm_3). evo takes the nearest ground truth pose instead of interpolating.
   Review: a second script, written independently, gives 7.571, 16.493, 8.933 and 1.413 m on the poses of the final run (utbm_1, 2, 3, urban08).
6. **Runs.** First each sequence alone, except utbm_1; then the final image on all four (51 minutes). In total three runs of urban08, two of utbm_2 and utbm_3, one of utbm_1. The repeated runs gave byte-identical trajectories.
7. **Ablation.** Three runs with `SWEEP_CUT=1` (Table V). Not part of the criterion. utbm_1 was not run this way.
8. **Dropped data.** The machine was overloaded (load 11 to 47 on 8 threads), so I compared poses with scans: 98.8 to 99.6 % have one, and the largest gap is one sweep (0.06-0.07 s, or 0.11 s without reconstruction). The missing ones match the 3 s of static initialisation and the last poses, which the node never writes.

**Time:** 145 minutes, much of it waiting for the UTBM server and for bags at real time.

## Result

All four sequences, final image of the replication (the default command of this branch runs only utbm_3):

```
[demo] urban08: ATE 1.41 m, paper 0.92, limit 1.15: NOT MET
[demo] urban08: 6036 poses for 3051 scans x 2 (98.9%), 5801 scored, largest gap 0.06 s; horizontal ATE 0.95 m
[demo] utbm_1: ATE 7.57 m, paper 7.70, limit 9.62: ok
[demo] utbm_1: 18448 poses for 9259 scans x 2 (99.6%), 18448 scored, largest gap 0.07 s; horizontal ATE 6.90 m
[demo] utbm_2: ATE 16.49 m, paper 16.28, limit 20.35: ok
[demo] utbm_2: 19110 poses for 9590 scans x 2 (99.6%), 19110 scored, largest gap 0.06 s; horizontal ATE 16.31 m
[demo] utbm_3: ATE 8.93 m, paper 8.42, limit 10.53: ok
[demo] utbm_3: 14306 poses for 7188 scans x 2 (99.5%), 14306 scored, largest gap 0.06 s; horizontal ATE 8.80 m
[demo] RESULT: FAIL
```

| ATE (m) | paper, Table III | ours | | paper without reconstruction, Table V | ours without |
|---|---|---|---|---|---|
| KAIST urban08 ("kaist 2") | 0.92 | 1.41 | **not met** | 0.95 | 1.28 |
| UTBM 2018-07-19 (utbm 1) | 7.70 | 7.57 | met | 10.74 | not run |
| UTBM 2019-01-31 (utbm 2) | 16.28 | 16.49 | met | 16.98 | 20.64 |
| UTBM 2019-04-18 (utbm 3) | 8.42 | 8.93 | met | 9.94 | 10.88 |

### Where does the urban08 error come from?

Computed after the result, and not part of the criterion:

- **The speed is too low while the car first accelerates.** The bag starts with the car standing still. 15 s after its start the wheel encoder gives 3.9 m/s and SR-LIO 2.5 m/s; at 19 s, 6.4 and 5.0 m/s. They agree from about 22 s on. The ground truth, which starts at 15 s, agrees with the encoder. The largest position error, 7.7 m, is at the first scored pose.
- **This explains only a part.** Scored from 25 s on, the ATE is 1.24 m, still over the limit.
- Shifting the poses in time (best -0.1 s: 1.32 m) or adding the height of the IMU changes little.
- **The horizontal error agrees with the paper.** It is 0.95 m (paper 0.92), and 1.02 m without reconstruction (paper 0.95); `evo_ape tum -a --project_to_plane xy` gives the same. The horizontal errors of the UTBM sequences are also near the paper: 6.90 (7.70), 16.31 (16.28) and 8.80 m (8.42). So a 2D score would explain all four values within about 10 %. The paper only says "RMSE of ATE", and the author named evo in issue 7 without the options. Not confirmed.
- The cause of the low speed at the start is open.

## How to reproduce

```
git clone -b osrr-docker https://github.com/OpenSourceRoboticsRepos/ZikangYuan__sr_lio.git
cd ZikangYuan__sr_lio
docker build -t srlio:demo .
python3 docker/fetch_data.py <data>       # utbm_3, 1.1 GB, can be resumed
mkdir -p <out>
docker run --rm --user "$(id -u):$(id -g)" -v <data>:/data:ro -v <out>:/out srlio:demo
```

`<data>` and `<out>` are absolute paths. This plays utbm_3 (about 13 minutes) and ends with `RESULT: PASS`.

All four sequences, with the original criterion:

```
python3 docker/fetch_data.py <data> urban08 utbm_1 utbm_2 utbm_3       # 9.6 GB
docker run --rm --user "$(id -u):$(id -g)" -e SEQUENCES="urban08 utbm_1 utbm_2 utbm_3" \
  -v <data>:/data:ro -v <out>:/out srlio:demo
```

This takes about 51 minutes and ends with `RESULT: FAIL` (exit code 1) because of urban08. Add `-e SWEEP_CUT=1` to switch the reconstruction off.

## Limitations / notes

- 4 of 21 sequences. NCLT, ULHK, the other systems of Table III and the run times (Table VI) were not tested.
- The UTBM ground truth has positions only (all its orientations are the identity). The offset between its reference point and the IMU is ignored.
- **Upstream configs.** `launch/lio_kaist.launch` loads `urban07.yaml`, which has `sweep_cut_num: 1`. With the README command, the authors' public KAIST bag therefore runs without the sweep reconstruction; the README does not say that the file has to be changed. The two files differ only in this value. Of the 12 KAIST files only urban08 and urban15 have 2; the other two KAIST sequences of the paper, urban07 and urban13, have 1. The demo uses `urban08.yaml`.
- The README names `lio_ulhk1.launch` and `lio_ulhk2.launch`; the files are `lio_ulhk_1.launch` and `lio_ulhk_2.launch`.
- The paper gives two values for ulhk 1 with the full method: 0.93 m in Table III and 1.02 m in Table V.
- `docker/fetch_data.py`: the final version, with four connections, downloaded the UTBM bags from zero. urban08 came with an earlier version that used one connection, from the same link.
- The UTBM server gave 0.3 to 2 MB/s per connection.

## Reviewer note (main session, 2026-12-24)

Checked on a second computer, with a new build of the same commit (still the head of `main`), at most 3 CPU cores and bags at 1x:

- **Repeated here:** urban08 (once with its own config, once with the unchanged launch file) and utbm_3 (14306 poses, ATE 8.93 m, as before). The numbers of utbm_1 and utbm_2, and those of utbm_2 and utbm_3 without reconstruction, come from the first computer only.
- **ATE of urban08.** A new script and evo 1.38.3 (`evo_ape tum -a`) both give 1.413 m. Tried without reaching 0.92 m: scale correction (1.37), a time offset (best 1.32 at -0.1 s), a lever arm (best fit 1.33), the first 5 to 60 s left out (1.27 to 1.12), the last 30 to 100 s left out (1.36 to 1.44), other association limits (1.39 to 1.42), alignment with the first poses only (over 2). Leaving out the first 100 s gives 0.83 m, but nothing suggests that the authors did so. The natural reading that comes close is the horizontal error, 0.95 m.
- **`lio_kaist.launch` unchanged** (only `rviz:=false`) on urban08: `sweep_cut_num` is 1, 3014 poses for 3051 scans, ATE 1.28 m, horizontal 1.02 m. In 3D this is nearer to the paper than the run with the reconstruction, horizontally it is not.
- **Output folder.** Without it, the node processed 211 sweeps, wrote nothing and gave no message. The README asks for the folder, so this is not a fault.
- **Low speed at the start of urban08: confirmed**, against `/velocity` and `/encoder_count` of the bag and against the ground truth, with and without reconstruction. At 16 s: wheels 4.6, ground truth 4.7, SR-LIO 3.1 m/s (2.7 without reconstruction); equal from 22 s on.
- **Pull request.** Its default demo runs utbm_3 only, because that is the smallest download. This was chosen after the results were known. The original criterion, all four sequences within 1.25 times the paper, failed on one of them, and `SEQUENCES="urban08 utbm_1 utbm_2 utbm_3"` still prints `FAIL`.
- The errors of urban08 and utbm_3 were computed again from the saved poses with a separate script: 1.413 m (horizontal 0.949 m) and 8.91 m (8.77 m) (main session, 2026-12-24).
