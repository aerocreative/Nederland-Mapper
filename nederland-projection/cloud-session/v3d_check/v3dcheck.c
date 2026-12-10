/* Compile the mapper's shaders with Mesa's V3D driver (the Raspberry Pi 4 GPU) through drm-shim,
 * which fakes the GPU so the real driver and its shader compiler run on any machine.
 * Usage: v3dcheck vert.glsl frag.glsl [tex-kind ...]
 *   tex-kind per sampler, in uniform order: 2d:WxH or rect:WxH (RGBA8 textures to bind).
 * Draws one 1280x720 quad into an RGBA8 FBO so the driver builds the shader variant the
 * mapper would get; V3D_DEBUG=shaderdb prints its statistics. */
#define GL_GLEXT_PROTOTYPES 1
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GL/gl.h>
#include <GL/glext.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static char *slurp(const char *path) {
	FILE *f = fopen(path, "rb");
	if (!f) { perror(path); exit(2); }
	fseek(f, 0, SEEK_END);
	long n = ftell(f);
	rewind(f);
	char *s = malloc(n + 1);
	if (fread(s, 1, n, f) != (size_t)n) exit(2);
	s[n] = 0;
	fclose(f);
	return s;
}

#define P(type, name) static type name##_p
P(PFNGLCREATESHADERPROC, glCreateShader); P(PFNGLSHADERSOURCEPROC, glShaderSource);
P(PFNGLCOMPILESHADERPROC, glCompileShader); P(PFNGLGETSHADERIVPROC, glGetShaderiv);
P(PFNGLGETSHADERINFOLOGPROC, glGetShaderInfoLog); P(PFNGLCREATEPROGRAMPROC, glCreateProgram);
P(PFNGLATTACHSHADERPROC, glAttachShader); P(PFNGLLINKPROGRAMPROC, glLinkProgram);
P(PFNGLGETPROGRAMIVPROC, glGetProgramiv); P(PFNGLGETPROGRAMINFOLOGPROC, glGetProgramInfoLog);
P(PFNGLUSEPROGRAMPROC, glUseProgram); P(PFNGLGETACTIVEUNIFORMPROC, glGetActiveUniform);
P(PFNGLGETUNIFORMLOCATIONPROC, glGetUniformLocation); P(PFNGLUNIFORM1IPROC, glUniform1i);
P(PFNGLGENFRAMEBUFFERSPROC, glGenFramebuffers); P(PFNGLBINDFRAMEBUFFERPROC, glBindFramebuffer);
P(PFNGLFRAMEBUFFERTEXTURE2DPROC, glFramebufferTexture2D);
P(PFNGLCHECKFRAMEBUFFERSTATUSPROC, glCheckFramebufferStatus); P(PFNGLACTIVETEXTUREPROC, glActiveTexture);
#define L(name) name##_p = (void *)eglGetProcAddress(#name)

static GLuint compile(GLenum kind, const char *path) {
	const char *src = slurp(path);
	GLuint s = glCreateShader_p(kind);
	glShaderSource_p(s, 1, &src, NULL);
	glCompileShader_p(s);
	GLint ok = 0;
	char log[8192] = "";
	glGetShaderiv_p(s, GL_COMPILE_STATUS, &ok);
	glGetShaderInfoLog_p(s, sizeof log, NULL, log);
	printf("compile %s: %s%s%s\n", path, ok ? "ok" : "FAILED", log[0] ? "\n" : "", log);
	if (!ok) exit(1);
	return s;
}

int main(int argc, char **argv) {
	if (argc < 3) return 2;
	PFNEGLGETPLATFORMDISPLAYEXTPROC gpd = (void *)eglGetProcAddress("eglGetPlatformDisplayEXT");
	EGLDisplay dpy = gpd(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, NULL);
	if (!eglInitialize(dpy, NULL, NULL)) { printf("eglInitialize failed\n"); return 1; }
	eglBindAPI(EGL_OPENGL_API);
	const EGLint attr[] = {EGL_CONTEXT_MAJOR_VERSION, 2, EGL_CONTEXT_MINOR_VERSION, 1, EGL_NONE};
	EGLContext ctx = eglCreateContext(dpy, EGL_NO_CONFIG_KHR, EGL_NO_CONTEXT, attr);
	if (ctx == EGL_NO_CONTEXT || !eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx)) {
		printf("no GL 2.1 context (0x%x)\n", eglGetError());
		return 1;
	}
	L(glCreateShader); L(glShaderSource); L(glCompileShader); L(glGetShaderiv); L(glGetShaderInfoLog);
	L(glCreateProgram); L(glAttachShader); L(glLinkProgram); L(glGetProgramiv); L(glGetProgramInfoLog);
	L(glUseProgram); L(glGetActiveUniform); L(glGetUniformLocation); L(glUniform1i); L(glGenFramebuffers);
	L(glBindFramebuffer); L(glFramebufferTexture2D); L(glCheckFramebufferStatus); L(glActiveTexture);
	printf("GL_RENDERER %s | GL_VERSION %s | GLSL %s\n", glGetString(GL_RENDERER), glGetString(GL_VERSION),
	       glGetString(GL_SHADING_LANGUAGE_VERSION));
	const char *ext = (const char *)glGetString(GL_EXTENSIONS);
	printf("ARB_texture_rectangle %s, anisotropic %s, max texture size ",
	       strstr(ext, "GL_ARB_texture_rectangle") ? "yes" : "NO",
	       strstr(ext, "texture_filter_anisotropic") ? "yes" : "no");
	GLint maxtex = 0;
	glGetIntegerv(GL_MAX_TEXTURE_SIZE, &maxtex);
	printf("%d\n", maxtex);

	GLuint prog = glCreateProgram_p();
	glAttachShader_p(prog, compile(GL_VERTEX_SHADER, argv[1]));
	glAttachShader_p(prog, compile(GL_FRAGMENT_SHADER, argv[2]));
	glLinkProgram_p(prog);
	GLint ok = 0;
	char log[8192] = "";
	glGetProgramiv_p(prog, GL_LINK_STATUS, &ok);
	glGetProgramInfoLog_p(prog, sizeof log, NULL, log);
	printf("link: %s %s\n", ok ? "ok" : "FAILED", log);
	if (!ok) return 1;
	glUseProgram_p(prog);

	/* The FBO the mapper draws into: 1280x720 RGBA8, GL_TEXTURE_2D. */
	GLuint target, fbo;
	glGenTextures(1, &target);
	glBindTexture(GL_TEXTURE_2D, target);
	glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, 1280, 720, 0, GL_RGBA, GL_UNSIGNED_BYTE, NULL);
	glGenFramebuffers_p(1, &fbo);
	glBindFramebuffer_p(GL_FRAMEBUFFER, fbo);
	glFramebufferTexture2D_p(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, target, 0);
	printf("fbo %s\n", glCheckFramebufferStatus_p(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE ? "complete" : "INCOMPLETE");

	/* Bind one RGBA8 texture per sampler uniform, in the order given on the command line. */
	GLint n = 0, unit = 0;
	glGetProgramiv_p(prog, GL_ACTIVE_UNIFORMS, &n);
	for (GLint i = 0; i < n; i++) {
		char name[128];
		GLint size;
		GLenum type;
		glGetActiveUniform_p(prog, i, sizeof name, NULL, &size, &type, name);
		if (type != GL_SAMPLER_2D && type != GL_SAMPLER_2D_RECT_ARB) continue;
		if (3 + unit >= argc) { printf("no texture given for %s\n", name); return 1; }
		int w = 0, h = 0;
		const int rect = strncmp(argv[3 + unit], "rect:", 5) == 0;
		sscanf(strchr(argv[3 + unit], ':') + 1, "%dx%d", &w, &h);
		GLenum tt = rect ? GL_TEXTURE_RECTANGLE_ARB : GL_TEXTURE_2D;
		GLuint tex;
		glActiveTexture_p(GL_TEXTURE0 + unit);
		glGenTextures(1, &tex);
		glBindTexture(tt, tex);
		glTexImage2D(tt, 0, GL_RGBA8, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, NULL);
		glTexParameteri(tt, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
		glTexParameteri(tt, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
		glUniform1i_p(glGetUniformLocation_p(prog, name), unit);
		printf("sampler %s -> %s %dx%d\n", name, rect ? "rect" : "2D", w, h);
		unit++;
	}
	glViewport(0, 0, 1280, 720);
	glMatrixMode(GL_PROJECTION);
	glLoadIdentity();
	glOrtho(0, 1280, 0, 720, -1, 1);
	glBegin(GL_QUADS);
	glTexCoord2f(0, 0); glVertex2f(0, 0);
	glTexCoord2f(1, 0); glVertex2f(1280, 0);
	glTexCoord2f(1, 1); glVertex2f(1280, 720);
	glTexCoord2f(0, 1); glVertex2f(0, 720);
	glEnd();
	glFinish();
	GLenum err = glGetError();
	printf("draw: %s\n", err ? "GL error" : "ok");
	return err != 0;
}
