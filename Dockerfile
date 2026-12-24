# SR-LIO (IROS 2024) on ROS Melodic, headless demo on complete public sequences of the paper.
#
#   docker build -t srlio:demo .
#   python3 docker/fetch_data.py <data>        # 1.1 GB: utbm_3, and the authors' ground truth
#   docker run --rm --user "$(id -u):$(id -g)" -v <data>:/data:ro -v <out>:/out srlio:demo
#                                              # about 13 minutes (bag at real time)
#
# Options (-e): SEQUENCES="urban08 utbm_1 utbm_2 utbm_3" (all four: 9.6 GB, about 55 minutes; download
# them first with `fetch_data.py <data> urban08 utbm_1 utbm_2 utbm_3`), RATE=1 (playback speed),
# SWEEP_CUT=1 (without sweep reconstruction, Table V of the paper; default: the config files).
# No GPU is needed. <out>/<sequence>/ gets the trajectory and the scores.
FROM ros:melodic-ros-core-bionic

SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV DEBIAN_FRONTEND=noninteractive

# Ceres 1.13 from apt is enough: the code only includes its headers.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      build-essential ca-certificates curl libceres-dev libeigen3-dev libpcl-dev \
      python3-numpy \
      ros-melodic-eigen-conversions ros-melodic-geometry-msgs ros-melodic-nav-msgs \
      ros-melodic-pcl-conversions ros-melodic-pcl-ros ros-melodic-rosbag \
      ros-melodic-sensor-msgs ros-melodic-tf ros-melodic-velodyne-pointcloud \
 && rm -rf /var/lib/apt/lists/*

# FetchContent needs CMake 3.11; Ubuntu 18.04 has 3.10. The README names 3.11.2.
RUN mkdir /opt/cmake \
 && curl -fsSL --retry 5 https://cmake.org/files/v3.11/cmake-3.11.2-Linux-x86_64.tar.gz \
      | tar xz -C /opt/cmake --strip-components=1
ENV PATH=/opt/cmake/bin:$PATH

COPY . /catkin_ws/src/sr_lio
RUN source /opt/ros/melodic/setup.bash \
 && cd /catkin_ws \
 && catkin_make -j2 \
 && rm -rf /catkin_ws/build \
 && useradd --create-home demo

ENV DATA_DIR=/data OUT_DIR=/out HOME=/home/demo
RUN mkdir -p /out && chmod 777 /out /home/demo
USER demo
CMD ["bash", "/catkin_ws/src/sr_lio/docker/run_demo.sh"]
