#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES.
# SPDX-License-Identifier: Apache-2.0

# Invoke IsaacTeleop's pinned/checksummed public asset fetcher without writing
# into a source checkout or Debian installation.
set -euo pipefail
: "${ISAAC_ROS_WS:?ISAAC_ROS_WS must be set; run inside isaac-ros activate.}"

workspace="$(readlink -f "$ISAAC_ROS_WS")"
asset_root="$workspace/isaac_ros_assets/teleop/sharpa_wave/1"
upstream_args=()

usage() {
  cat <<EOF
Usage: $0 [--asset-root PATH] [-- <upstream fetcher arguments>]

Download the Sharpa Wave assets into the Isaac ROS workspace by default.
Use --asset-root to select another destination.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --asset-root)
      [[ $# -ge 2 && -n $2 ]] || {
        echo "--asset-root requires a path" >&2
        exit 2
      }
      asset_root="$(readlink -m "$2")"
      shift 2
      ;;
    --asset-root=*)
      asset_root="$(readlink -m "${1#*=}")"
      shift
      ;;
    --help | -h)
      usage
      exit 0
      ;;
    --)
      shift
      upstream_args+=("$@")
      break
      ;;
    *)
      upstream_args+=("$1")
      shift
      ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fetcher="$script_dir/fetch_sharpa_wave_urdfs.py"
config_dir="$script_dir/../configs"
runfiles_dir="${RUNFILES_DIR:-${BASH_SOURCE[0]}.runfiles}"
if [[ ! -f $fetcher || ! -d $config_dir ]] && [[ -d $runfiles_dir ]]; then
  # The installed package keeps these beside this script.  A Bazel sh_binary
  # keeps the upstream sources at their workspace-relative runfile paths.
  teleop_example_root="$runfiles_dir/_main/ros_ws/src/isaac_ros_teleop/isaac_teleop_core/IsaacTeleop/examples/teleop_ros2"
  fetcher="$teleop_example_root/scripts/fetch_sharpa_wave_urdfs.py"
  config_dir="$teleop_example_root/configs"
fi
[[ -f $fetcher && -d $config_dir ]] || {
  echo "IsaacTeleop Sharpa Wave fetcher is unavailable." >&2
  exit 1
}

mkdir -p "$asset_root/configs"
cp "$config_dir"/sharpa_wave_{left,right}_dexpilot.yml "$asset_root/configs/"
# Keep the wrapper's root authoritative even when callers forward flags that
# the upstream helper also accepts.
exec python3 "$fetcher" \
  "${upstream_args[@]}" \
  --config-dir "$asset_root/configs" \
  --output-dir "$asset_root/assets/urdf/sharpa_standalone"
