# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES.
# SPDX-License-Identifier: Apache-2.0

"""Apply the pinned upstream validators to the H2 ROS coordinate convention."""

from copy import deepcopy
from functools import partial
import math

from isaaccapture_examples.teleop_ros2.integration_tests import (
    teleop_ros2_topic_verifier as upstream,
)


def _assert_ee_poses(msg, *, mode, provider):
    upstream._assert_named_pose_array(msg, ['left', 'right'])
    if not all(msg.is_valid):
        raise ValueError('EE pose array contains an invalid entry')
    upstream._assert_nonzero_pose_positions(msg, 'EE pose')
    if mode != 'controller_teleop' or provider in ('manus', 'wuji'):
        expected_yz = ((0.25, 0.10), (-0.25, 0.10))
    else:
        expected_yz = ((0.20, 0.20), (-0.20, 0.20))
    for side, pose, (y, z) in zip(('left', 'right'), msg.pose, expected_yz, strict=True):
        if not (math.isclose(pose.position.y, y, abs_tol=1e-5) and
                math.isclose(pose.position.z, z, abs_tol=1e-5)):
            raise ValueError(f'{side} EE pose does not match the {provider} H2 fixture')


def _with_ros_frame(validator, msg):
    if hasattr(msg, 'header'):
        if msg.header.frame_id != 'world_teleop':
            raise ValueError(f'unexpected frame_id {msg.header.frame_id!r}')
        msg = deepcopy(msg)
        msg.header.frame_id = 'world'
    validator(msg)


class TopicVerifier(upstream.TopicVerifier):
    """Reuse upstream subscriptions and checks with ROS-specific expectations."""

    def _expected_subscriptions(self, mode, hand_retargeter, hand_tracking_provider):
        subscriptions = super()._expected_subscriptions(
            mode, hand_retargeter, hand_tracking_provider)
        result = []
        for name, topic, msg_type, validator in subscriptions:
            if name == 'ee_poses':
                validator = partial(_assert_ee_poses, mode=mode, provider=hand_tracking_provider)
            result.append((name, topic, msg_type, partial(_with_ros_frame, validator)))
        return result

    def _tf_callback(self, msg):
        msg = deepcopy(msg)
        # Only H2 parent frames may satisfy upstream's expected TF children.
        msg.transforms = [tf for tf in msg.transforms if tf.header.frame_id == 'world_teleop']
        for transform in msg.transforms:
            transform.header.frame_id = 'world'
        super()._tf_callback(msg)
