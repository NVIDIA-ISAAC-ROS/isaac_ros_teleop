# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES.
# SPDX-License-Identifier: Apache-2.0

"""Replay upstream Teleop inputs through the installed ROS launch file."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import uuid

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from isaac_ros_topic_verifier import TopicVerifier
from isaaccapture_examples.teleop_ros2.constants import (
    LEFT_SHARPA_WAVE_JOINT_NAMES, RIGHT_SHARPA_WAVE_JOINT_NAMES,
)
from launch import LaunchDescription
from launch.actions import GroupAction, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import PushRosNamespace, SetRemap
import launch_testing
import launch_testing.actions
import launch_testing.asserts
import pytest
import rclpy


def _argument(name, default):
    prefix = name + ':='
    return next((arg[len(prefix):] for arg in sys.argv[1:]
                 if arg.startswith(prefix)), default)


MODE = _argument('test_teleop_mode', 'controller_teleop')
RETARGETER = _argument('test_hand_retargeter', 'mode_default')
PROVIDER = _argument('test_hand_tracking_provider', 'native')
NAMESPACE = '/teleop_test_' + uuid.uuid4().hex
TOPICS = {
    'hand': 'hand_topic',
    'ee_poses': 'ee_pose_topic',
    'root_twist': 'root_twist_topic',
    'root_pose': 'root_pose_topic',
    'head_pose': 'head_pose_topic',
    'finger_joints': 'finger_joints_topic',
    'controller_data': 'controller_data_topic',
    'full_body': 'full_body_topic',
}


@pytest.mark.rostest
def generate_test_description():
    """Launch the real publisher with replay and the H2 coordinate convention."""
    # Pedal replay consumes pedals/pedals_tracked (upstream generator channel 1).
    # Recording raw pedals/pedals leaves locomotion commands at zero.
    data = Path(__file__).parent / 'data'
    launch_file = (Path(get_package_share_directory('isaac_ros_teleop')) /
                   'launch/isaac_ros_teleop.launch.py')
    arguments = {
        'teleop_mode': MODE,
        'hand_retargeter': RETARGETER,
        'hand_tracking_provider': PROVIDER,
        'mcap_replay_path': str(data / 'teleop_input.mcap'),
        'world_frame': 'world_teleop',
        'transform_translation': '[0.0, 0.0, -1.0]',
        **{argument: NAMESPACE + '/' + topic for topic, argument in TOPICS.items()},
    }
    asset_dir = tempfile.TemporaryDirectory(
        prefix='isaac_teleop_', dir=os.environ.get('TEST_TMPDIR'))
    if RETARGETER == 'dexpilot' or (MODE == 'hand_teleop' and RETARGETER == 'mode_default'):
        fetcher = (Path(get_package_prefix('isaac_teleop_core')) /
                   'lib/isaac_teleop_core/fetch_sharpa_wave_urdfs.sh')
        try:
            subprocess.run(
                [str(fetcher), '--asset-root', asset_dir.name], check=True, timeout=60,
                env={**os.environ, 'ISAAC_ROS_WS': asset_dir.name})
        except (OSError, subprocess.SubprocessError):
            asset_dir.cleanup()
            raise
        arguments['config_asset_root'] = asset_dir.name
    if RETARGETER in ('dexpilot', 'pink_ik') or MODE == 'hand_teleop':
        arguments.update({
            'left_finger_joint_names': json.dumps(LEFT_SHARPA_WAVE_JOINT_NAMES),
            'right_finger_joint_names': json.dumps(RIGHT_SHARPA_WAVE_JOINT_NAMES),
        })
    publisher = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(str(launch_file)),
        launch_arguments=arguments.items())
    remaps = [SetRemap(src='/' + topic, dst=NAMESPACE + '/' + topic)
              for topic in ('tf', 'tf_static')]
    return LaunchDescription([
        GroupAction([PushRosNamespace(NAMESPACE), *remaps, publisher]),
        launch_testing.actions.ReadyToTest(),
    ]), {'asset_dir': asset_dir}


class TestTeleopReplay(unittest.TestCase):
    """Apply the upstream content validators to each replay scenario."""

    def test_outputs(self, proc_output):
        """Require verified messages after the session reports readiness."""
        args = ['--ros-args', '-r', '/tf:=' + NAMESPACE + '/tf']
        for topic in TOPICS:
            args.extend(['-r', 'xr_teleop/' + topic + ':=' + NAMESPACE + '/' + topic])
        rclpy.init(args=args)
        self.addCleanup(rclpy.shutdown)
        verifier = TopicVerifier(MODE, RETARGETER, PROVIDER)
        self.addCleanup(verifier.destroy_node)
        proc_output.assertWaitFor('TeleopSession started successfully', timeout=60)
        deadline = time.monotonic() + 30
        while verifier.pending and time.monotonic() < deadline:
            rclpy.spin_once(verifier, timeout_sec=0.05)
        self.assertFalse(verifier.pending,
                         f'Missing {sorted(verifier.pending)}: {verifier.errors}')


@launch_testing.post_shutdown_test()
class TestTeleopExit(unittest.TestCase):
    """Do not accept a publisher crash after receiving its first messages."""

    def test_exit_codes(self, proc_info, asset_dir):
        """Allow normal completion or launch testing's SIGINT shutdown."""
        self.addCleanup(asset_dir.cleanup)
        launch_testing.asserts.assertExitCodes(proc_info, allowable_exit_codes=[0, -2, 130])
