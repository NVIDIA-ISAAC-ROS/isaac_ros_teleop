#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES.
# SPDX-License-Identifier: Apache-2.0

"""Run the upstream ROS node with the installed Isaac ROS asset directory."""

from pathlib import Path
import sys

from ament_index_python.packages import get_package_prefix
from isaaccapture_examples.teleop_ros2.teleop_ros2_node import main


if __name__ == '__main__':
    asset_root = Path(get_package_prefix('isaac_teleop_core')) / 'lib'
    # Later user arguments and launch parameter files override this default.
    sys.argv[1:1] = ['--ros-args', '-p', f'config_asset_root:={asset_root}', '--']
    raise SystemExit(main())
