"""Write the mapper's shaders (exact text from the C++ sources) to files for the V3D compile check.
Usage: python3 extract.py <NederlandMapper/src> <out dir>
Also writes weather_m1..3.frag: the weather shader with mode fixed, so each view is counted alone."""
import re, sys, pathlib
src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

def raw(path, name):
    return re.search(r'static const char \* ' + name + r' = R"\((.*?)\)";', (src / path).read_text(), re.S).group(1)

(out / "vert.glsl").write_text("#version 120\nvoid main() {\n\tgl_TexCoord[0] = gl_MultiTexCoord0;\n"
                               "\tgl_FrontColor = gl_Color;\n\tgl_Position = ftransform();\n}\n")
anim = raw("LayerSource.cpp", "ANIM_FRAGMENT_SHADER")
(out / "anim_2d.frag").write_text("#version 120\n#define SAMPLER sampler2D\n#define SAMPLE(t, c) texture2D(t, c)\n" + anim)
(out / "anim_rect.frag").write_text("#version 120\n#extension GL_ARB_texture_rectangle : enable\n"
                                    "#define SAMPLER sampler2DRect\n#define SAMPLE(t, c) texture2DRect(t, c)\n" + anim)
weather = "#version 120\n" + raw("WeatherAnim.cpp", "WEATHER_FRAGMENT_SHADER")
(out / "weather.frag").write_text(weather)
assert re.search(r"uniform int mode;", weather)
for m in (1, 2, 3):
    (out / f"weather_m{m}.frag").write_text(re.sub(r"uniform int mode;", f"const int mode = {m};", weather))
