# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

cmake_minimum_required(VERSION 3.22)
project(isaac_teleop_core)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
find_package(teleop_ros2_interfaces REQUIRED)

ament_get_python_install_dir(PYTHON_INSTALL_DIR)

set(ISAACTELEOP_ROS_PYTHON_EXECUTABLE "${Python3_EXECUTABLE}")
set(ISAACTELEOP_ROS_PYTHON_VERSION
    "${Python3_VERSION_MAJOR}.${Python3_VERSION_MINOR}")
set(ISAACTELEOP_SRC "${CMAKE_CURRENT_SOURCE_DIR}/IsaacTeleop")
set(ISAACTELEOP_BUILD_DIR "${CMAKE_CURRENT_BINARY_DIR}/IsaacTeleop")
set(ISAACTELEOP_UV_CACHE_DIR "${ISAACTELEOP_BUILD_DIR}/uv_cache")
set(ISAACTELEOP_UV_PYTHON_INSTALL_DIR "${ISAACTELEOP_BUILD_DIR}/uv_python")
set(ISAACTELEOP_WHEEL_DIR "${ISAACTELEOP_BUILD_DIR}/wheels")
set(ISAACTELEOP_WHEEL_STAMP "${ISAACTELEOP_BUILD_DIR}/python_wheel.stamp")
set(ISAACTELEOP_UV_ENV
    "GIT_ROOT=${ISAACTELEOP_SRC}"
    "UV_CACHE_DIR=${ISAACTELEOP_UV_CACHE_DIR}"
    "UV_PYTHON_INSTALL_DIR=${ISAACTELEOP_UV_PYTHON_INSTALL_DIR}"
    "UV_PYTHON_INSTALL_BIN=0")
set(ISAACTELEOP_CMAKE_ARGS
    "-DCMAKE_INSTALL_PREFIX=${ISAACTELEOP_BUILD_DIR}/install"
    -DCMAKE_BUILD_TYPE=Release
    "-DISAAC_TELEOP_PYTHON_VERSION=${ISAACTELEOP_ROS_PYTHON_VERSION}"
    -DBUILD_PYTHON_BINDINGS=ON
    -DBUILD_EXAMPLES=OFF
    -DBUILD_EXAMPLE_TELEOP_ROS2=OFF
    -DBUILD_PLUGINS=OFF
    -DBUILD_PLUGIN_OAK_CAMERA=OFF
    -DBUILD_TESTING=OFF
    -DBUILD_TESTS=OFF
    -DBUILD_CONFORMANCE_TESTS=OFF
    -DBUILD_API_LAYERS=OFF
    -DBUILD_VIZ=OFF
    -DENABLE_CLANG_FORMAT_CHECK=OFF
    -DENABLE_CLOUDXR_BUNDLE_CHECK=ON)
set(TELEOP_ROS2_EXAMPLE_DIR "${ISAACTELEOP_SRC}/examples/teleop_ros2")
set(TELEOP_ROS2_PYTHON_DIR "${ISAACTELEOP_SRC}/examples/teleop_ros2/python")
set(TELEOP_ROS2_NODE_SCRIPT "${CMAKE_CURRENT_SOURCE_DIR}/scripts/teleop_ros2_node.py")
set(TELEOP_ROS2_HELPER_MODULES
    "${TELEOP_ROS2_EXAMPLE_DIR}/scripts/fetch_sharpa_wave_urdfs.py")
set(TELEOP_ROS2_PACKAGE_DIR
    "${TELEOP_ROS2_PYTHON_DIR}/isaaccapture_examples/teleop_ros2")

foreach(required_path IN ITEMS
    "${ISAACTELEOP_SRC}/CMakeLists.txt"
    "${TELEOP_ROS2_NODE_SCRIPT}"
    ${TELEOP_ROS2_HELPER_MODULES}
    "${TELEOP_ROS2_EXAMPLE_DIR}/assets"
    "${TELEOP_ROS2_EXAMPLE_DIR}/configs"
    "${TELEOP_ROS2_PACKAGE_DIR}")
  if(NOT EXISTS "${required_path}")
    message(FATAL_ERROR
      "Missing Teleop ROS 2 Python source: ${required_path}\n"
      "Ensure the IsaacTeleop submodule is initialized.")
  endif()
endforeach()

file(GLOB_RECURSE ISAACTELEOP_SOURCE_DEPENDENCIES
  LIST_DIRECTORIES false
  CONFIGURE_DEPENDS
  "${ISAACTELEOP_SRC}/CMakeLists.txt"
  "${ISAACTELEOP_SRC}/VERSION"
  "${ISAACTELEOP_SRC}/LICENSE.md"
  "${ISAACTELEOP_SRC}/LICENSES/*"
  "${ISAACTELEOP_SRC}/pyproject.toml"
  "${ISAACTELEOP_SRC}/cmake/*"
  "${ISAACTELEOP_SRC}/deps/*"
  "${ISAACTELEOP_SRC}/examples/teleop_ros2/*"
  "${ISAACTELEOP_SRC}/src/*"
)

add_custom_command(
  OUTPUT "${ISAACTELEOP_WHEEL_STAMP}"
  COMMAND ${CMAKE_COMMAND} -E rm -rf "${ISAACTELEOP_WHEEL_DIR}"
  COMMAND ${CMAKE_COMMAND}
    -E env
    ${ISAACTELEOP_UV_ENV}
    ${CMAKE_COMMAND}
    -S "${ISAACTELEOP_SRC}"
    -B "${ISAACTELEOP_BUILD_DIR}"
    ${ISAACTELEOP_CMAKE_ARGS}
  COMMAND ${CMAKE_COMMAND}
    -E env
    ${ISAACTELEOP_UV_ENV}
    ${CMAKE_COMMAND}
    --build "${ISAACTELEOP_BUILD_DIR}"
    --target python_wheel
    --parallel
  COMMAND ${CMAKE_COMMAND} -E touch "${ISAACTELEOP_WHEEL_STAMP}"
  DEPENDS
    ${ISAACTELEOP_SOURCE_DEPENDENCIES}
  COMMENT "Building isaacteleop Python wheel from source"
  VERBATIM
)

add_custom_target(isaacteleop_python_wheel ALL
  DEPENDS "${ISAACTELEOP_WHEEL_STAMP}"
)

# Preserve the upstream PEP 420 namespace without adding an __init__.py.
install(DIRECTORY "${TELEOP_ROS2_PACKAGE_DIR}"
  DESTINATION "${PYTHON_INSTALL_DIR}/isaaccapture_examples"
  FILES_MATCHING PATTERN "*.py")

install(CODE "
  set(_isaacteleop_install_prefix \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}\")
  file(MAKE_DIRECTORY \"\${_isaacteleop_install_prefix}/${PYTHON_INSTALL_DIR}\")
  execute_process(
    COMMAND \"${ISAACTELEOP_ROS_PYTHON_EXECUTABLE}\" -m pip install
      --disable-pip-version-check
      --target \"\${_isaacteleop_install_prefix}/${PYTHON_INSTALL_DIR}\"
      --upgrade
      --ignore-installed
      --no-index
      --find-links \"${ISAACTELEOP_WHEEL_DIR}\"
      --no-deps
      isaaccapture[cloudxr,retargeters,grounding]
      isaacteleop
    RESULT_VARIABLE _isaacteleop_install_result
    OUTPUT_VARIABLE _isaacteleop_install_stdout
    ERROR_VARIABLE _isaacteleop_install_stderr
    OUTPUT_STRIP_TRAILING_WHITESPACE
    ERROR_STRIP_TRAILING_WHITESPACE
  )
  if(NOT _isaacteleop_install_result EQUAL 0)
    message(FATAL_ERROR
      \"Failed to install source-built isaacteleop wheel from ${ISAACTELEOP_WHEEL_DIR}\\n\"
      \"stdout: \${_isaacteleop_install_stdout}\\n\"
      \"stderr: \${_isaacteleop_install_stderr}\")
  endif()
")

# Install the ROS 2 entrypoint and its local helpers.
install(FILES
  ${TELEOP_ROS2_HELPER_MODULES}
  DESTINATION lib/${PROJECT_NAME}
)

install(PROGRAMS
  "${TELEOP_ROS2_NODE_SCRIPT}"
  DESTINATION lib/${PROJECT_NAME}
  RENAME teleop_ros2_node
)

install(PROGRAMS
  scripts/install_manus.sh
  scripts/fetch_sharpa_wave_urdfs.sh
  DESTINATION lib/${PROJECT_NAME}
)

# The ROS entrypoint selects this asset root; upstream defaults to its source tree.
install(DIRECTORY
  "${TELEOP_ROS2_EXAMPLE_DIR}/assets"
  "${TELEOP_ROS2_EXAMPLE_DIR}/configs"
  DESTINATION lib
)

# Install tests independently of BUILD_TESTING so binary packages can be tested.
file(GLOB TELEOP_UNIT_TEST_FILES CONFIGURE_DEPENDS
  "${ISAACTELEOP_SRC}/tests/python/examples/teleop_ros2/test_*.py")
install(FILES ${TELEOP_UNIT_TEST_FILES}
  DESTINATION share/${PROJECT_NAME}/test)

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  foreach(test_file IN LISTS TELEOP_UNIT_TEST_FILES)
    get_filename_component(test_name "${test_file}" NAME_WE)
    ament_add_pytest_test(${test_name} "${test_file}"
      APPEND_ENV PYTHONPATH=${CMAKE_INSTALL_PREFIX}/${PYTHON_INSTALL_DIR}
      TIMEOUT 60)
  endforeach()
endif()

ament_package()
