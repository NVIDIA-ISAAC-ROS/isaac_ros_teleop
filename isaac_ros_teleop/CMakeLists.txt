# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

cmake_minimum_required(VERSION 3.22)
project(isaac_ros_teleop)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_auto REQUIRED)
find_package(msgpack REQUIRED)
ament_auto_find_build_dependencies()

# Core logic lives in a library so both the node and the unit tests link it
# (matches the Bazel pose_reset_node_lib seam).
ament_auto_add_library(pose_reset_node_core SHARED src/pose_reset_node.cpp)
target_include_directories(pose_reset_node_core PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>
)
# msgpack is a plain CMake/rosdep dependency (not ament), so link it explicitly.
target_link_libraries(pose_reset_node_core Eigen3::Eigen msgpackc)

ament_auto_add_executable(pose_reset_node src/pose_reset_main.cpp)
target_link_libraries(pose_reset_node pose_reset_node_core)

if(BUILD_TESTING)
  ament_auto_find_test_dependencies()
  ament_add_pytest_test(test_copyright test/test_copyright.py TIMEOUT 60)
  ament_add_pytest_test(test_flake8 test/test_flake8.py TIMEOUT 60)
  ament_add_pytest_test(test_pep257 test/test_pep257.py TIMEOUT 60)
  ament_lint_cmake()

  ament_add_gtest(test_pose_reset_node test/test_pose_reset_node.cpp)
  target_link_libraries(test_pose_reset_node pose_reset_node_core)

  get_filename_component(TELEOP_CORE_PREFIX "${isaac_teleop_core_DIR}/../../.." ABSOLUTE)
  set(TELEOP_TEST_PYTHONPATH "${TELEOP_CORE_PREFIX}/lib/isaac_teleop_core")
  set(TELEOP_VERIFIER_DIR "${TELEOP_CORE_PREFIX}/share/isaac_teleop_core/test")
  if(NOT EXISTS "${TELEOP_VERIFIER_DIR}/teleop_ros2_topic_verifier.py")
    message(FATAL_ERROR "isaac_teleop_core is missing installed test resources; rebuild or upgrade it.")
  endif()
  set(TELEOP_LAUNCH_TEST_PYTHONPATH
    "${TELEOP_TEST_PYTHONPATH}:${TELEOP_VERIFIER_DIR}:${CMAKE_CURRENT_SOURCE_DIR}/test")
  foreach(scenario IN ITEMS
      "controller_teleop:mode_default:native"
      "controller_teleop:trihand:native"
      "controller_teleop:dexpilot:native"
      "controller_teleop:pink_ik:native"
      "hand_teleop:mode_default:native"
      "hand_teleop:dexpilot:native"
      "hand_teleop:pink_ik:native"
      "controller_raw:mode_default:native"
      "full_body:mode_default:native"
      "controller_teleop:dexpilot:manus"
      "controller_teleop:pink_ik:manus")
    string(REPLACE ":" ";" scenario_parts "${scenario}")
    list(GET scenario_parts 0 mode)
    list(GET scenario_parts 1 retargeter)
    list(GET scenario_parts 2 provider)
    add_launch_test(test/teleop_mode_flow.launch.py
      TARGET "test_${mode}_${retargeter}_${provider}"
      TIMEOUT 120
      APPEND_ENV PYTHONPATH=${TELEOP_LAUNCH_TEST_PYTHONPATH}
      ARGS "test_teleop_mode:=${mode}"
        "test_hand_retargeter:=${retargeter}"
        "test_hand_tracking_provider:=${provider}")
  endforeach()
endif()

# Embed versioning information into installed files
ament_index_get_resource(ISAAC_ROS_COMMON_CMAKE_PATH isaac_ros_common_cmake_path isaac_ros_common)
include("${ISAAC_ROS_COMMON_CMAKE_PATH}/isaac_ros_common-version-info.cmake")
generate_version_info(${PROJECT_NAME})

ament_auto_package(INSTALL_TO_SHARE launch test)
