#!/usr/bin/env python3
"""Builds the slide sounds in this folder from downloaded Pixabay clips.

    python3 -I make_slide_sounds.py <folder with the downloaded .mp3 files>

Each sound is cut from a real field recording, levelled to the same loudness,
given a 1 s fade in and out, cut to about its animation's length and saved as
<view>_<name>.ogg. The mapper plays it when a visitor moves to that slide.
Sources and licences: CREDITS.md. Needs ffmpeg and ffprobe.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANIM = os.path.join(HERE, "..", "animations")
TARGET_LUFS = -24.0   # every slide equally loud
FADE = 1.0
MAX_BYTES = 30_000_000

# Pixabay clip -> file name it downloads as (all Pixabay Content License, no credit required).
CLIPS = {
    "meadow":  "freesound_community-meadow-field-summer-insects-birds-notl-190716-57929.mp3",
    "river":   "freesound_community-mountain-river-ambience-summer-73946.mp3",
    "stream":  "freesound_community-water-flowing-in-small-rocky-stream-2-27916.mp3",
    "forest":  "freesound_community-forest-ambience-26617.mp3",
    "pines":   "freesound_community-wind_pine-23144.mp3",
    "banff":   "freesound_community-mountain-forest-winter-amb-trees-creak-light-wind-banff-190107-49062.mp3",
    "alpine":  "freesound_community-wind-during-snow-storm-2-17562.mp3",
    "bugle":   "indigobunting-elk-bugle-172146.mp3",
    "highway": "edr-distant-highway-traffic-at-night-8854.mp3",
    "town":    "freesound_community-small-town-ambience-50130.mp3",
    "street":  "freesound_community-traffic-small-town-24061.mp3",
}

# view_name: (bed clip, start second in it, elk bugle laid over it?)
SLIDES = {
    "1_forest_climb":   ("meadow", 10, False),
    "2_creeks_all":     ("river", 1, False),
    "7_moose":          ("forest", 0, False),
    "8_mule_deer":      ("forest", 8.5, False),
    "9_black_bear":     ("forest", 16, False),
    "11_glaciers":      ("alpine", 5, False),
    "12_meltwater":     ("stream", 2, False),
    "13_barker":        ("river", 12, False),
    "14_elk_summer":    ("forest", 0, True),
    "15_elk_winter":    ("banff", 20, False),   # no bugling in winter: snowy forest and wind
    "16_elk_routes":    ("pines", 5, True),
    "17_roads":         ("highway", 10, False),
    "18_homes":         ("town", 20, False),
    "19_water_power":   ("town", 90, False),
    "20_railroad":      ("street", 20, False),
    "21_foliage_town":  ("meadow", 50, False),
    "22_foliage_high":  ("pines", 30, False),
    "23_foliage_above": ("alpine", 30, False),
    "24_glacier_timeline": ("alpine", 55, False),
    "27_glacier_today": ("alpine", 75, False),
}
NO_ANIMATION_SECONDS = 10.0   # slides 24 and 27 have no baked animation


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def check_clip(path):
    """Untrusted download: must be a plain MP3 with one audio stream and nothing else."""
    if os.path.getsize(path) > MAX_BYTES:
        sys.exit(f"{path}: too large")
    with open(path, "rb") as f:
        head = f.read(3)
    if head != b"ID3" and not (head[0] == 0xFF and head[1] & 0xE0 == 0xE0):
        sys.exit(f"{path}: not an MP3 (header {head!r})")
    info = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json",
                           "-show_streams", "-show_format", path]).stdout)
    streams = info.get("streams", [])
    if info["format"]["format_name"] != "mp3" or len(streams) != 1 or streams[0]["codec_type"] != "audio":
        sys.exit(f"{path}: unexpected contents {[s.get('codec_type') for s in streams]}")


def anim_seconds(name):
    mp4 = os.path.join(ANIM, name, "loop.mp4")
    if not os.path.exists(mp4):
        return NO_ANIMATION_SECONDS
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", mp4]).stdout) + FADE   # fade out as the picture settles


def build(src, name, bed, start, bugle, out):
    dur = anim_seconds(name)
    inputs = ["-ss", str(start), "-t", str(dur), "-i", os.path.join(src, CLIPS[bed])]
    graph = "[0:a]aformat=sample_rates=44100:channel_layouts=stereo"
    if bugle:
        inputs += ["-i", os.path.join(src, CLIPS["bugle"])]
        graph += ",volume=-10dB[bed];[1:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay=1000:all=1[call];" \
                 "[bed][call]amix=inputs=2:duration=first:normalize=0"
    measure = run(["ffmpeg", "-nostdin", "-hide_banner"] + inputs +
                  ["-filter_complex", graph + ",ebur128", "-f", "null", "-"]).stderr
    lufs = float(measure.rsplit("I:", 1)[1].split("LUFS")[0])
    gain = TARGET_LUFS - lufs
    graph += (f",volume={gain:.2f}dB,alimiter=limit=0.7,"
              f"afade=t=in:d={FADE},afade=t=out:st={dur - FADE:.2f}:d={FADE}")
    run(["ffmpeg", "-nostdin", "-hide_banner", "-y"] + inputs +
        ["-filter_complex", graph, "-t", f"{dur:.2f}", "-map_metadata", "-1",
         "-c:a", "libvorbis", "-q:a", "4", out])
    return dur, gain


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    for f in set(CLIPS.values()):
        check_clip(os.path.join(src, f))
    for name, (bed, start, bugle) in SLIDES.items():
        dur, gain = build(src, name, bed, start, bugle, os.path.join(HERE, name + ".ogg"))
        print(f"{name}.ogg  {dur:4.1f}s  {bed}{' + bugle' if bugle else ''}  gain {gain:+.1f} dB")


if __name__ == "__main__":
    main()
