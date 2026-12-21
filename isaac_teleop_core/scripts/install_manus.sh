#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES.
# SPDX-License-Identifier: Apache-2.0

# EULA gate around IsaacTeleop's maintained MANUS installer. No MANUS SDK
# material is shipped by Isaac ROS; the upstream checkout and SDK stay below
# isaac_ros_assets.
set -euo pipefail

readonly version="3.2.1"
readonly source_commit="49a2181221dd7152e45d41335f512530ca6341d2"
readonly source_repo="https://github.com/NVIDIA/IsaacCapture.git"
readonly eula_url="https://www.manus-meta.com/software-license-agreement"

usage() {
  cat <<EOF
Usage: $0 [--show-eula] [--force] [-- <upstream installer arguments>]

Accept the MANUS SDK EULA and run IsaacTeleop's upstream MANUS installer.
The SDK and built plugin are private assets, never Isaac ROS package contents.
Re-run after an IsaacTeleop update to rebuild from the cached upstream source.
EOF
}

accept=0
force=0
upstream_args=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --show-eula | --eula) accept=1 ;;
    --force) force=1 ;;
    --)
      shift
      upstream_args=("$@")
      break
      ;;
    --help | -h)
      usage
      exit 0
      ;;
    *)
      usage >&2
      exit 2
      ;;
  esac
  shift
done

: "${ISAAC_ROS_WS:?ISAAC_ROS_WS must be set; run inside isaac-ros activate.}"

workspace="$(readlink -f "$ISAAC_ROS_WS")"
architecture="$(uname -m)"
asset_root="$workspace/isaac_ros_assets/teleop_plugins/manus/$version/$architecture"
marker="$asset_root/.eula_accepted"
source_tree="$asset_root/IsaacTeleop"

mkdir -p "$asset_root"
touch "$asset_root/COLCON_IGNORE"
if [[ $accept == 1 ]]; then
  printf 'MANUS SDK EULA: %s\nAccept? [y/N] ' "$eula_url"
  read -r answer
  [[ $answer =~ ^[Yy] ]] || exit 1
  touch "$marker"
fi
if [[ ${ACCEPT_MANUS_EULA:-} == 1 ]]; then
  touch "$marker"
fi
[[ -f $marker ]] || {
  echo "Accept the MANUS EULA with --show-eula or ACCEPT_MANUS_EULA=1." >&2
  exit 1
}
command -v git >/dev/null || {
  echo "git is required to fetch the pinned IsaacTeleop source." >&2
  exit 1
}

source_is_current=0
if [[ -x "$source_tree/src/plugins/manus/install_manus.sh" ]] \
  && [[ "$(git -C "$source_tree" rev-parse HEAD 2>/dev/null)" == "$source_commit" ]]; then
  source_is_current=1
fi

if [[ $force == 1 || $source_is_current == 0 ]]; then
  rm -rf "$source_tree"
  echo "Fetching IsaacTeleop $source_commit"
  git clone --quiet "$source_repo" "$source_tree"
  git -C "$source_tree" fetch --quiet origin "$source_commit"
  git -C "$source_tree" checkout --detach --quiet "$source_commit"
fi

echo "Running the upstream installer from $source_tree"
# IsaacTeleop provisions its supported interpreter through uv.  A caller's
# active virtual environment can be stale (or use an unsupported Python), and
# uv refuses discovery before it reaches its managed interpreter cache.
unset VIRTUAL_ENV
"$source_tree/src/plugins/manus/install_manus.sh" "${upstream_args[@]}"
