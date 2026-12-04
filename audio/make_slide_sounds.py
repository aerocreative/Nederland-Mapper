#!/usr/bin/env python3
"""Builds the slide sounds in this folder from downloaded field recordings.

    python3 -I make_slide_sounds.py <folder with the downloaded clips>
    python3 -I make_slide_sounds.py --remix    # Mountains and Skiing (28-30), from the .ogg files here
    python3 -I make_slide_sounds.py --loops    # make older files here seamless loops (once each)

Each slide is a short mix: a bed (forest, wind, water, town) with an animal or
bird call laid over it where one exists. Every mix is levelled to the same
loudness, cut to about its animation's length plus 1 s, then made a seamless loop:
its last second is laid over its first (make_loop), so the mapper can repeat it
with no gap and no dip. Saved as <view>_<name>.ogg. Sources and licences:
CREDITS.md. Needs ffmpeg and numpy.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANIM = os.path.join(HERE, "..", "animations")
TARGET_LUFS = -24.0   # every slide equally loud
FADE = 1.0
MAX_BYTES = 40_000_000
NO_ANIMATION_SECONDS = 10.0   # slides 24 and 27 have no baked animation

# Short name -> file name as saved from the source (see CREDITS.md for each one).
CLIPS = {
    "co_forest":   "fs653278_co_forest.mp3",
    "chickadee":   "xc368496_chickadee.mp3",
    "jay":         "xc172421_stellers_jay.mp3",
    "thrush":      "xc368639_hermit_thrush.mp3",
    "pipit":       "xc188038_pipit.mp3",
    "meadow_wind": "fs751981_meadow_wind.mp3",
    "breeze":      "fs567550_breeze.mp3",
    "melt":        "fs841894_winter_melts.mp3",
    "trickle":     "fs60144_loch_trickle.mp3",
    "pika":        "xc981665_pika.wav",
    "dipper":      "xc460527_dipper.mp3",
    "lake":        "fs568819_lake_lap.mp3",
    "redwing":     "xc368450_redwing.mp3",
    "brook":       "fs60145_ypsilon_brook.mp3",
    "wetland":     "fs519566_yell_lake3.mp3",
    "aspen":       "fs381717_aspen_cc0.mp3",
    "snort":       "fs816601_deer_snort.mp3",
    "leaves":      "fs470102_aspen_leaves.mp3",
    "bear":        "fs763026_black_bear.mp3",
    "rm_wind":     "fs288899_rm_wind_birds.mp3",
    "hummingbird": "xc564240_hummingbird.mp3",
    "banff":       "px49062_banff_winter.mp3",
    "raven":       "fs519591_raven.mp3",
    "lake_elk":    "fs519559_yell_lake_elk.mp3",
    "highway":     "px8854_highway.mp3",
    "magpie":      "xc206007_magpie.mp3",
    "chimes":      "fs58385_chimes.mp3",
    "spillway":    "fs446256_spillway.mp3",
    "freight":     "fs714978_freight.mp3",
}

# view_name: layers, first one is the bed. Each layer: (clip, start second in it,
# level in dB against the bed, seconds into the slide it starts, seconds it lasts or None).
SLIDES = {
    "1_forest_climb":      [("co_forest", 20, 0, 0, None), ("chickadee", 0, 0, 0.5, None)],
    "21_foliage_town":     [("jay", 10, 0, 0, None)],
    "22_foliage_high":     [("thrush", 0, 0, 0, None)],
    "23_foliage_above":    [("meadow_wind", 10, 0, 0, None), ("pipit", 15, -2, 0.5, None)],
    "11_glaciers":         [("breeze", 5, 0, 0, None)],
    "24_glacier_timeline": [("melt", 1, 0, 0, None)],
    "27_glacier_today":    [("trickle", 10, -4, 0, None), ("pika", 0, -6, 0.8, None)],
    "12_meltwater":        [("dipper", 0, 0, 0, None)],
    "13_barker":           [("lake", 10, 0, 0, None), ("redwing", 3, -4, 1.0, None)],
    "2_creeks_all":        [("brook", 5, 0, 0, None)],
    "7_moose":             [("wetland", 20, 0, 0, None)],
    "8_mule_deer":         [("aspen", 30, 0, 0, None), ("snort", 28.4, 20, 2.5, 3.0), ("snort", 43.2, 20, 6.0, 2.5)],
    "9_black_bear":        [("leaves", 20, 0, 0, None), ("bear", 1.5, -2, 3.0, None)],
    "14_elk_summer":       [("rm_wind", 10, 0, 0, None), ("hummingbird", 2, -8, 1.0, None)],
    "15_elk_winter":       [("banff", 20, 0, 0, None), ("raven", 3, -6, 2.0, None)],
    "16_elk_routes":       [("lake_elk", 66, 0, 0, None)],   # a bull elk bugles from about 7 s
    "17_roads":            [("highway", 10, 0, 0, None)],
    "18_homes":            [("magpie", 8, 0, 0, None), ("chimes", 0, -16, 0, None)],
    "19_water_power":      [("spillway", 5, 0, 0, None)],
    "20_railroad":         [("freight", 0, 0, 0, None)],   # horn, then the train comes closer
}


# Mountains and Skiing (2026-12-02): no new recordings; the user asked for the sounds already
# in the exhibit. Each is a new mix of two existing slide sounds, so no slide repeats another.
REMIX_CLIPS = {"glaciers": "11_glaciers.ogg", "above": "23_foliage_above.ogg",
               "winter": "15_elk_winter.ogg", "rm_summer": "14_elk_summer.ogg", "creeks": "2_creeks_all.ogg"}
REMIXES = {
    "28_mountains_peaks":  [("glaciers", 0, 0, 0, None), ("above", 0, -6, 0, None)],   # summit breeze, pipit
    "29_mountains_eldora": [("winter", 0, 0, 0, None), ("glaciers", 0, -8, 0, None)],  # winter forest, cold wind
    "30_mountains_divide": [("rm_summer", 0, 0, 0, None), ("creeks", 0, -10, 0, None)],  # mountain breeze, water
}


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def check_clip(path):
    """Untrusted download: must be a plain MP3 or WAV with one audio stream and nothing else."""
    if os.path.getsize(path) > MAX_BYTES:
        sys.exit(f"{path}: too large")
    with open(path, "rb") as f:
        head = f.read(4)
    is_mp3 = head[:3] == b"ID3" or (head[0] == 0xFF and head[1] & 0xE0 == 0xE0)
    if not (is_mp3 or head == b"RIFF"):
        sys.exit(f"{path}: not MP3 or WAV (header {head!r})")
    info = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json",
                           "-show_streams", "-show_format", path]).stdout)
    streams = info.get("streams", [])
    if info["format"]["format_name"] not in ("mp3", "wav") or len(streams) != 1 \
            or streams[0]["codec_type"] != "audio":
        sys.exit(f"{path}: unexpected contents {[s.get('codec_type') for s in streams]}")


def anim_seconds(name):
    mp4 = os.path.join(ANIM, name, "loop.mp4")
    if not os.path.exists(mp4):
        return NO_ANIMATION_SECONDS
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", mp4]).stdout) + FADE   # fade out as the picture settles


def build(src, name, layers, out):
    dur = anim_seconds(name)
    inputs, parts = [], []
    for i, (clip, start, db, delay, length) in enumerate(layers):
        take = length or dur
        inputs += ["-ss", str(start), "-t", f"{take:.2f}", "-i", os.path.join(src, CLIPS[clip])]
        f = f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={db}dB"
        if length:   # a short call cut out of a longer recording: soften its edges
            f += f",afade=t=in:d=0.3,afade=t=out:st={length - 0.4:.2f}:d=0.4"
        if delay:
            f += f",adelay={int(delay * 1000)}:all=1"
        parts.append(f + f"[l{i}]")
    graph = ";".join(parts) + ";" + "".join(f"[l{i}]" for i in range(len(layers)))
    graph += f"amix=inputs={len(layers)}:duration=first:normalize=0" if len(layers) > 1 else "anull"
    gain = TARGET_LUFS - lufs(inputs, graph)
    for _ in range(3):   # the limiter and fades move the level a little: measure the result and correct
        final = (graph + f",volume={gain:.2f}dB,alimiter=limit=0.6:attack=1:release=60:level=disabled,"
                 f"afade=t=in:d={FADE},afade=t=out:st={dur - FADE:.2f}:d={FADE}")
        run(["ffmpeg", "-nostdin", "-hide_banner", "-y"] + inputs +
            ["-filter_complex", final, "-t", f"{dur:.2f}", "-map_metadata", "-1",
             "-c:a", "libvorbis", "-q:a", "6", out])
        off = TARGET_LUFS - lufs(["-i", out], "[0:a]anull")
        if abs(off) < 0.5:
            break
        gain += off
    make_loop(out)
    return dur - FADE, gain


LOOP_TAG = "NEDERLAND_LOOP=seamless"


def make_loop(path):
    """Turns a mix with a FADE s linear fade in and out into a seamless loop FADE s shorter:
    the faded-out end is added onto the faded-in start, with a gain that keeps the loudness
    steady through the overlap (the two parts are unrelated sounds, so their powers add)."""
    raw = run_bytes(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", "44100", "-"])
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    f = int(FADE * 44100)
    assert len(x) > 3 * f, path
    t = (np.arange(f) + 0.5) / f
    head = x[:f] + x[-f:]
    y = np.concatenate([head / np.sqrt(t * t + (1 - t) ** 2)[:, None], x[f:-f]])
    peak = float(np.abs(y).max())
    assert peak < 0.99, f"{path}: loop would clip ({peak:.2f})"
    tmp = path + ".tmp.ogg"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", "44100", "-i", "-",
                    "-map_metadata", "-1", "-metadata", f"comment={LOOP_TAG}", "-c:a", "libvorbis", "-q:a", "6", tmp],
                   input=y.astype(np.float32).tobytes(), check=True)
    os.replace(tmp, path)


def is_loop(path):
    tags = run(["ffprobe", "-v", "error", "-show_entries", "stream_tags=comment:format_tags=comment", "-of", "csv=p=0", path]).stdout
    return LOOP_TAG in tags


def run_bytes(cmd):
    return subprocess.run(cmd, capture_output=True, check=True).stdout


def lufs(inputs, graph):
    err = run(["ffmpeg", "-nostdin", "-hide_banner"] + inputs +
              ["-filter_complex", graph + ",ebur128", "-f", "null", "-"]).stderr
    return float(err.rsplit("I:", 1)[1].split("LUFS")[0])


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--loops":
        for name in sorted(os.listdir(HERE)):
            path = os.path.join(HERE, name)
            if name.endswith(".ogg") and not is_loop(path):
                make_loop(path)
                print(f"{name}  now a seamless loop")
        return
    if sys.argv[1] == "--remix":
        CLIPS.update(REMIX_CLIPS)
        for name, layers in REMIXES.items():
            dur, gain = build(HERE, name, layers, os.path.join(HERE, name + ".ogg"))
            print(f"{name}.ogg  {dur:4.1f}s  {' + '.join(l[0] for l in layers)}  gain {gain:+.1f} dB")
        return
    src = sys.argv[1]
    for f in set(CLIPS.values()):
        check_clip(os.path.join(src, f))
    for name, layers in SLIDES.items():
        dur, gain = build(src, name, layers, os.path.join(HERE, name + ".ogg"))
        print(f"{name}.ogg  {dur:4.1f}s  {' + '.join(l[0] for l in layers)}  gain {gain:+.1f} dB")


if __name__ == "__main__":
    main()
