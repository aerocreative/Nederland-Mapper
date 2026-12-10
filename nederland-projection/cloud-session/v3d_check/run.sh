#!/bin/sh
# run.sh <frag> <texture...>: compile a fragment shader with Mesa's V3D driver (the Pi 4 GPU) through
# drm-shim and print the compiler's statistics. Texture per sampler: 2d:WxH or rect:WxH.
# MESA_BUILD = the Mesa build folder (see README.md). Run extract.py first: vert.glsl is read from
# the folder the .frag is in.
set -e
B=${MESA_BUILD:-/tmp/mesa-build}
BIN=${V3DCHECK:-/tmp/v3dcheck-bin}
V=$(mktemp)
printf '{"file_format_version": "1.0.0", "ICD": {"library_path": "%s/src/egl/libEGL_mesa.so"}}' "$B" > "$V"
env __EGL_VENDOR_LIBRARY_FILENAMES="$V" \
  LD_LIBRARY_PATH="$B/src/gallium/targets/dri:$B/src/gbm" \
  LD_PRELOAD="$B/src/broadcom/drm-shim/libv3d_noop_drm_shim.so" \
  MESA_LOADER_DRIVER_OVERRIDE=v3d MESA_SHADER_CACHE_DISABLE=true V3D_DEBUG=shaderdb,precompile \
  "$BIN" "$(dirname "$1")/vert.glsl" "$@"
rm -f "$V"
