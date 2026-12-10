# Pi 4 shader check (without a Pi)

Compiles the mapper's shaders with the Pi 4's own GPU driver (Mesa V3D) on a cloud machine and prints
what the compiler made of them: instructions, threads, spills. Mesa's drm-shim fakes the GPU, so the
real driver and compiler run, but nothing is drawn for real. Use it after any change to a shader.

## Build Mesa once (about 10 minutes)

The Pi runs Mesa 25.x. Ubuntu's source package was the one that got through the proxy (GitHub and
freedesktop.org were blocked):

```sh
# needs a deb-src entry for http://archive.ubuntu.com/ubuntu/ noble-updates main
apt-get install -y dpkg-dev meson-1.7 flex python3-mako python3-yaml python3-ply glslang-tools \
  libudev-dev libexpat1-dev libdrm-dev
mkdir -p /tmp/mesa-src && cd /tmp/mesa-src && apt-get source mesa   # 25.2.8 at the time
meson setup /tmp/mesa-build /tmp/mesa-src/mesa-25.2.8 \
  -Dgallium-drivers=v3d -Dvulkan-drivers= -Dtools=drm-shim -Dplatforms= -Dglx=disabled \
  -Degl=enabled -Dgbm=enabled -Dllvm=disabled -Dgles1=disabled -Dgles2=enabled -Dopengl=true \
  -Dbuildtype=release -Dvalgrind=disabled -Dlibunwind=disabled -Dzstd=disabled -Dexpat=enabled \
  -Dshader-cache=enabled -Dvideo-codecs= -Dgallium-va=disabled -Dgallium-vdpau=disabled \
  -Dgallium-extra-hud=false -Dlmsensors=disabled -Dbuild-tests=false
ninja -C /tmp/mesa-build
```

Leave `-Dshader-cache=enabled`: the v3d driver does not build without it. `run.sh` switches the cache
off at run time, because a shader that comes from the cache prints no statistics.

## Run

```sh
cc -o /tmp/v3dcheck-bin v3dcheck.c -lEGL -lGL
python3 -I extract.py ../../NederlandMapper/src /tmp/v3dout
./run.sh /tmp/v3dout/weather_m3.frag 2d:16x16 2>&1 | grep 'FRAGMENT shader'
./run.sh /tmp/v3dout/anim_2d.frag 2d:1280x720 2d:1280x720 2d:1280x720 2d:1280x720 2d:1280x720 2d:1280x720 2>&1 | grep 'FRAGMENT shader'
```

`extract.py` copies the shaders out of the C++ sources as they are, and writes the weather shader
once per view (`weather_m1` wind, `m2` snow and rain, `m3` the week). Give `run.sh` one texture size
per sampler, in the order the shader declares them.

## Reading the numbers

The Pi 4's GPU does about 16 billion shader instructions a second (8 cores at 500 MHz, 4-wide). The
mapper's picture is 1280 x 720, so a shader costs roughly `instructions x 921,600 / 16e9` seconds a
frame. At 30 frames a second there are 33 ms.

Results on 2026-12-10 (V5):

| Shader | Instructions | Threads | Spills | About, per frame |
|---|---|---|---|---|
| Weather, wind (view 31) | 105 | 4 | 0 | 6 ms |
| Weather, snow and rain (view 32) | 279, most pixels stop early | 4 | 0 | up to 14 ms |
| Weather, week (view 33) | 390 | 4 | 0 | up to 20 ms |
| Slide animation | 604, about 180 run for a typical slide | 4 | 0 | 10 to 14 ms |

Keep **4 threads** and **0 spills**. Fewer threads or any spill means the shader got too big for the
Pi's registers, and it will run much slower there than the count says.
