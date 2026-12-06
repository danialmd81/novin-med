#!/usr/bin/env bash
# ------------------------------------------------------------
# env.sh - shared configuration for RPi4 Raspbian Buster armhf
# ------------------------------------------------------------

# Cross compiler configuration
export CROSS_COMPILE="/usr/bin/arm-linux-gnueabihf-"

# Sysroot directory
export SYSROOT_DIR="/home/danial/rpi4-deb10-sysroot"

# OpenCV Source & Contrib Locations
export OPENCV_SRC_DIR="/home/danial/Code/novin-med/projects/laserscanner/3rdparty/opencv"
export OPENCV_CONTRIB_DIR="/home/danial/Code/novin-med/projects/laserscanner/3rdparty/opencv_contrib/modules"

# Build & Installation Directories
export OPENCV_BUILD_DIR="$(pwd)/build-opencv-rpi4-deb10"
export OPENCV_STAGING_DIR="/home/danial/opencv-rpi4-deb10"
export OPENCV_TOOLCHAIN_FILE="$(pwd)/opencv-rpi4-toolchain.cmake"

# Logging Helpers
msg() {
	echo -e "\033[1;34m[opencv-rpi43568]\033[0m $*"
}

err() {
	echo -e "\033[1;31m[Error]\033[0m $*" >&2
}
