(() => {
  'use strict';

  const gradientASCIIConfig = {
    colors: ['#0842a5', '#0842a5', '#0842a5', '#0842a5'],
    shape: 'horizon',
    characters: ' =+xX0S8#@',
    cellSize: 18,
    density: 0.56,
    glyphOpacity: 0.85,
    gradientOpacity: 0.9,
    glow: 0.2,
    depthOfField: 0,
    flicker: 0.2,
    softness: 1,
    scale: 2.15,
    flow: 0.5,
    speed: 0.65,
    grain: 0.08,
    variation: 0,
    mouseInteraction: true,
    scrambleRadius: 0.1,
    clickEffect: 'wave',
    intro: true,
    lightMode: false,
    fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace'
  };

  const MAX_COLORS = 8;
  const MAX_CLICKS = 4;
  const MAX_TRAIL = 24;
  const CLICK_LIFE = 1.2;
  const TRAIL_LIFE = 0.7;
  const TRAIL_STEP = 0.015;
  const INTRO_SECONDS = 2.4;
  const ATLAS_CELL_W = 60;
  const ATLAS_CELL_H = 100;
  const ATLAS_COLUMNS = 16;
  const FONT_SCALE = 0.78;
  const HALO_DOWNSCALE = 2;
  const DEFAULT_COLORS = ['#0842a5', '#0842a5', '#0842a5', '#0842a5'];
  const DEFAULT_CHARACTERS = ' =+xX0S8#@';
  const DEFAULT_FONT = 'ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace';
  const SHAPES = { horizon: 0, pinch: 1, rise: 2, eclipse: 3 };
  const CLICK_EFFECTS = { none: 0, wave: 1, burst: 2 };

  const VERTEX = `#version 300 es
out vec2 vUv;
void main() {
  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
  vUv = p;
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

  const COMMON = `
float hash12(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
`;

  const FIELD = `#version 300 es
precision highp float;
precision highp int;
uniform float uAspect;
uniform float uTime;
uniform int uShape;
uniform vec3 uRamp[8];
uniform int uCount;
uniform float uScale;
uniform float uSoftness;
uniform float uFlow;
uniform vec2 uSeed;
uniform vec4 uTrail[24];
uniform float uRadius;
uniform vec4 uClicks[4];
uniform int uClickEffect;
uniform float uIntro;
uniform float uFrame;
in vec2 vUv;
layout(location = 0) out vec4 outColor;
layout(location = 1) out vec4 outAux;
${COMMON}
vec2 hash22(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.103, 0.0973));
  q += dot(q, q.yzx + 33.33);
  return fract((q.xx + q.yz) * q.zy) * 2.0 - 1.0;
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  float a = dot(hash22(i), f);
  float b = dot(hash22(i + vec2(1.0, 0.0)), f - vec2(1.0, 0.0));
  float c = dot(hash22(i + vec2(0.0, 1.0)), f - vec2(0.0, 1.0));
  float d = dot(hash22(i + vec2(1.0, 1.0)), f - vec2(1.0, 1.0));
  return 0.5 + 0.5 * mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

vec3 labToRgb(vec3 lab) {
  float l = lab.x + 0.3963377774 * lab.y + 0.2158037573 * lab.z;
  float m = lab.x - 0.1055613458 * lab.y - 0.0638541728 * lab.z;
  float s = lab.x - 0.0894841775 * lab.y - 1.2914855480 * lab.z;
  l = l * l * l;
  m = m * m * m;
  s = s * s * s;
  return vec3(
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
  );
}

vec3 encode(vec3 c) {
  c = clamp(c, 0.0, 1.0);
  return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
}

vec3 horizon(vec2 p, float time, out float order) {
  float span = 0.5 * max(uAspect, 1.0);
  float x = p.x / span;
  float arch = -0.17 - 0.2 * x * x + 0.02 * sin(time * 0.6);
  float soft = mix(0.05, 0.22, uSoftness);
  float edge = p.y - arch;
  float rim = 0.38 * smoothstep(-soft, 0.42, edge);
  vec2 sun = vec2(0.08 * sin(time * 0.31) * span, 0.58);
  float spread = length((p - sun) / vec2(0.95 * span, 0.75));
  float sky = mix(0.55, 1.0, smoothstep(0.2, 0.95, spread));
  order = clamp(edge * 1.3, 0.0, 1.0);
  return vec3(rim, sky, smoothstep(0.18, 0.62, edge));
}

vec3 pinch(vec2 p, float time, out float order) {
  float span = 0.5 * max(uAspect, 0.75);
  float x = p.x / span;
  float sway = 0.02 * sin(x * 1.7 + time * 0.55);
  float breathe = 1.0 + 0.06 * sin(time * 0.8);
  float width = (0.13 + 0.22 * x * x) * breathe * mix(0.85, 1.2, uSoftness);
  float y = abs(p.y - sway) / width;
  float t = exp(-pow(y, 2.2)) * (0.42 + 0.58 * exp(-x * x * 1.8));
  order = clamp(abs(p.y - sway) * 2.4 + abs(x) * 0.3, 0.0, 1.0);
  return vec3(t, t, 0.0);
}

vec3 rise(vec2 p, float time, out float order) {
  float wide = max(uAspect, 0.9);
  vec2 center = vec2(0.05 * sin(time * 0.45) * wide, -0.7);
  vec2 radius = vec2(0.82 * wide, 0.64 * (1.0 + 0.04 * sin(time * 0.8)));
  float d = length((p - center) / radius);
  float soft = mix(0.6, 1.15, uSoftness);
  float t = clamp(pow(clamp(1.0 - d, 0.0, 1.0), soft) * 1.35, 0.0, 1.0);
  order = clamp((d - 0.2) * 1.3, 0.0, 1.0);
  return vec3(t, t, 0.0);
}

vec3 eclipse(vec2 p, float time, out float order) {
  float fit = min(1.0, uAspect * 1.25);
  float r = 0.23 * fit * (1.0 + 0.015 * sin(time * 0.9));
  float angle = atan(p.y, p.x);
  float rays = noise(vec2(cos(angle), sin(angle)) * 2.2 + time * 0.08) * 0.8 + 0.6;
  float d = length(p) - r;
  float reach = mix(0.07, 0.15, uSoftness) * rays * fit;
  float t = smoothstep(-0.006, 0.006 + 0.02 * uSoftness, d) * exp(-max(d, 0.0) / reach);
  order = clamp(d * 2.0, 0.0, 1.0);
  return vec3(t, t, 0.0);
}

vec4 tone(float t) {
  float x = smoothstep(0.3, 1.0, t) * float(uCount - 1);
  int index = int(floor(x));
  return vec4(mix(uRamp[index], uRamp[min(index + 1, uCount - 1)], fract(x)), smoothstep(0.0, 0.38, t));
}

void main() {
  vec2 p = (vUv - 0.5) * vec2(uAspect, 1.0);
  float time = uTime;
  vec2 q = p / uScale;
  vec2 warp = vec2(
    noise(q * 1.6 + uSeed + vec2(0.0, time * 0.3)),
    noise(q * 1.6 + uSeed.yx + vec2(4.3, -time * 0.24))
  ) - 0.5;
  q += warp * uFlow * (uShape == 3 ? 0.04 : 0.18);
  float order = 0.0;
  vec3 shape;
  if (uShape == 0) shape = horizon(q, time, order);
  else if (uShape == 1) shape = pinch(q, time, order);
  else if (uShape == 2) shape = rise(q, time, order);
  else shape = eclipse(q, time, order);

  float reveal = clamp((uIntro * 1.45 - order) / 0.45, 0.0, 1.0);
  reveal = reveal * reveal * (3.0 - 2.0 * reveal);

  float scramble = 0.0;
  for (int i = 0; i < 24; i++) {
    vec4 point = uTrail[i];
    if (point.z <= 0.0) continue;
    vec2 d = p - point.xy;
    scramble = max(scramble, point.z * exp(-dot(d, d) / (uRadius * uRadius)));
  }
  for (int i = 0; i < 4; i++) {
    vec4 c = uClicks[i];
    if (c.w <= 0.0) continue;
    float d = length(p - c.xy);
    if (uClickEffect == 1) {
      scramble = max(scramble, exp(-pow((d - c.z * 0.75) / 0.06, 2.0)) * c.w);
    } else if (uClickEffect == 2) {
      float size = 0.08 + 0.22 * (1.0 - exp(-c.z * 5.0));
      scramble = max(scramble, (1.0 - smoothstep(size * 0.6, size, d)) * c.w);
    }
  }
  vec2 t = clamp(shape.xy * mix(0.7, 1.0, reveal), 0.0, 1.0);
  vec4 mixed = mix(tone(t.x), tone(t.y), shape.z);
  vec3 color = encode(labToRgb(mixed.rgb));
  float alpha = mixed.a * reveal;
  float dither = (hash12(gl_FragCoord.xy + uFrame * 13.7) - 0.5) / 255.0;
  outColor = clamp(vec4(color * alpha + dither, alpha + dither), 0.0, 1.0);
  outAux = vec4(reveal, scramble, 0.0, 1.0);
}`;

  const GLYPHS = `
uniform sampler2D uField;
uniform sampler2D uAux;
uniform sampler2D uAtlas;
uniform vec2 uResolution;
uniform vec2 uCell;
uniform vec2 uOffset;
uniform vec2 uAtlasGrid;
uniform float uCount;
uniform float uDensity;
uniform float uOpacity;
uniform float uFlicker;
uniform float uDepth;
uniform float uGlyphTime;
uniform float uSeedValue;
uniform float uLight;
${COMMON}
float sampleGlyph(float index, vec2 local, vec2 coord, float soft) {
  float column = mod(index, uAtlasGrid.x);
  float row = floor(index / uAtlasGrid.x);
  vec2 atlasUv = vec2((column + local.x) / uAtlasGrid.x, (row + 1.0 - local.y) / uAtlasGrid.y);
  vec2 continuous = coord / uAtlasGrid;
  float scale = exp2(soft);
  return textureGrad(uAtlas, atlasUv, dFdx(continuous) * scale, dFdy(continuous) * scale).a;
}

vec4 glyphAt(vec2 px) {
  vec2 coord = (px - uOffset) / uCell;
  vec2 cell = floor(coord);
  vec2 local = coord - cell;
  vec2 uv = clamp(((cell + 0.5) * uCell + uOffset) / uResolution, vec2(0.0), vec2(1.0));
  vec4 field = texture(uField, uv);
  vec4 aux = texture(uAux, uv);
  vec3 visible = uLight > 0.5 ? field.rgb + (1.0 - field.a) : field.rgb;
  float luma = dot(visible, vec3(0.2126, 0.7152, 0.0722));
  float value = uLight > 0.5 ? clamp((1.0 - luma) * 1.5, 0.0, 1.0) : luma;
  float pick = hash12(cell + uSeedValue * 7.31);
  float level = hash12(cell * 1.73 + 4.1 + uSeedValue);
  float tick = floor(uGlyphTime * 9.0 + level * 9.0);
  float wobble = (hash12(cell * 2.31 + tick * 17.7) - 0.5) * uFlicker * 0.4 + (level - 0.5) * 0.1;
  float tone = clamp(pow(value, 0.75) + wobble, 0.0, 1.0);
  float index = floor(tone * (uCount - 1.0) + 0.5);
  float decode = max(aux.g, 1.0 - aux.r);
  if (decode > 0.02) {
    float frame = floor(uGlyphTime * 20.0);
    if (hash12(cell * 3.7 + frame * 5.3) < decode * 1.25) index = 1.0 + floor(hash12(cell + frame * 1.37) * (uCount - 1.0));
  }
  float present = step(pick, uDensity * mix(1.0, 0.3 + tone * 1.1, 0.55));
  float cutoff = smoothstep(0.03, 0.1, value);
  float focus = step(hash12(cell * 0.71 + 9.2 + uSeedValue), uDepth);
  float coverage = sampleGlyph(index, local, coord, focus * 1.2);
  float alpha = uOpacity * present * cutoff * coverage * mix(1.0, 0.35 + 0.65 * level, 0.55) * (1.0 - focus * 0.5);
  if (uLight < 0.5) {
    vec3 light = field.rgb * 0.55 + vec3(0.03) * field.a;
    return vec4(light * alpha, 0.6 * field.a * alpha);
  }
  vec3 ink = visible * 0.8;
  return vec4(ink * alpha, alpha);
}
`;

  const HALO = `#version 300 es
precision highp float;
uniform float uDownscale;
in vec2 vUv;
out vec4 outColor;
${GLYPHS}
void main() {
  outColor = glyphAt(gl_FragCoord.xy * uDownscale);
}`;

  const BLUR = `#version 300 es
precision highp float;
uniform sampler2D uSource;
uniform vec2 uStep;
in vec2 vUv;
out vec4 outColor;
void main() {
  vec4 sum = texture(uSource, vUv) * 0.2270270270;
  sum += texture(uSource, vUv + uStep * 1.3846153846) * 0.3162162162;
  sum += texture(uSource, vUv - uStep * 1.3846153846) * 0.3162162162;
  sum += texture(uSource, vUv + uStep * 3.2307692308) * 0.0702702703;
  sum += texture(uSource, vUv - uStep * 3.2307692308) * 0.0702702703;
  outColor = sum;
}`;

  const COMPOSITE = `#version 300 es
precision highp float;
uniform sampler2D uHalo;
uniform float uGlow;
uniform float uGradient;
uniform float uGrain;
uniform float uFrame;
in vec2 vUv;
out vec4 outColor;
${GLYPHS}
void main() {
  vec4 base = texture(uField, vUv) * uGradient;
  vec4 glyph = glyphAt(gl_FragCoord.xy);
  vec4 halo = texture(uHalo, vUv) * uGlow;
  vec4 color;
  if (uLight < 0.5) {
    color = base + glyph + halo;
  } else {
    color = glyph + base * (1.0 - glyph.a);
    color += halo * 0.6 * (1.0 - color.a);
  }
  float grain = (hash12(gl_FragCoord.xy + uFrame * vec2(17.0, 59.0)) + hash12(gl_FragCoord.xy * 1.31 + uFrame * 7.0) - 1.0) * uGrain;
  float body = clamp(color.a, 0.0, 1.0);
  color.rgb += grain * (0.25 + body) * 0.5;
  color.a = clamp(color.a, 0.0, 1.0);
  color.rgb = clamp(color.rgb, 0.0, color.a);
  outColor = color;
}`;

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  const toLinear = (value) => (value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);

  const hexToRgb = (hex) => {
    const clean = String(hex || '#0842a5').trim().replace(/^#/, '');
    if (clean.length === 3) {
      return [
        parseInt(clean[0] + clean[0], 16) / 255,
        parseInt(clean[1] + clean[1], 16) / 255,
        parseInt(clean[2] + clean[2], 16) / 255
      ];
    }
    if (clean.length === 6) {
      return [
        parseInt(clean.slice(0, 2), 16) / 255,
        parseInt(clean.slice(2, 4), 16) / 255,
        parseInt(clean.slice(4, 6), 16) / 255
      ];
    }
    return [8 / 255, 66 / 255, 165 / 255];
  };

  const toLab = ([r, g, b]) => {
    const lr = toLinear(r);
    const lg = toLinear(g);
    const lb = toLinear(b);
    const l = Math.cbrt(0.4122214708 * lr + 0.5363325363 * lg + 0.0514459929 * lb);
    const m = Math.cbrt(0.2119034982 * lr + 0.6806995451 * lg + 0.1073969566 * lb);
    const s = Math.cbrt(0.0883024619 * lr + 0.2817188376 * lg + 0.6299787005 * lb);
    return [
      0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
      1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
      0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s
    ];
  };

  const compile = (gl, type, source) => {
    const shader = gl.createShader(type);
    if (!shader) return null;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    return shader;
  };

  const link = (gl, fragmentSource) => {
    const vertex = compile(gl, gl.VERTEX_SHADER, VERTEX);
    const fragment = compile(gl, gl.FRAGMENT_SHADER, fragmentSource);
    const program = gl.createProgram();
    if (!vertex || !fragment || !program) {
      if (vertex) gl.deleteShader(vertex);
      if (fragment) gl.deleteShader(fragment);
      if (program) gl.deleteProgram(program);
      return null;
    }
    gl.attachShader(program, vertex);
    gl.attachShader(program, fragment);
    gl.linkProgram(program);
    gl.deleteShader(vertex);
    gl.deleteShader(fragment);
    return { program, uniforms: {} };
  };

  const resolve = (gl, item) => {
    if (!item || !gl.getProgramParameter(item.program, gl.LINK_STATUS)) return false;
    const count = gl.getProgramParameter(item.program, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < count; i++) {
      const info = gl.getActiveUniform(item.program, i);
      if (!info) continue;
      const name = info.name.replace(/\[0\]$/, '');
      item.uniforms[name] = gl.getUniformLocation(item.program, name);
    }
    return true;
  };

  const createTarget = (gl, count) => {
    const textures = Array.from({ length: count }, () => {
      const texture = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      return texture;
    });
    return { textures, framebuffer: gl.createFramebuffer(), width: 0, height: 0 };
  };

  const sizeTarget = (gl, target, width, height) => {
    if (target.width === width && target.height === height) return;
    target.width = width;
    target.height = height;
    gl.bindFramebuffer(gl.FRAMEBUFFER, target.framebuffer);
    target.textures.forEach((texture, i) => {
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, texture, 0);
    });
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  };

  const buildAtlas = (gl, characters, fontFamily) => {
    const list = [...new Set([...characters].filter((char) => char !== '\n' && char !== '\r'))];
    if (!list.length) list.push(' ');
    const font = `300 ${Math.round(ATLAS_CELL_H * FONT_SCALE)}px ${fontFamily}`;
    const columns = Math.min(ATLAS_COLUMNS, list.length);
    const rows = Math.ceil(list.length / columns);
    const canvas = document.createElement('canvas');
    canvas.width = ATLAS_CELL_W * columns;
    canvas.height = ATLAS_CELL_H * rows;
    const context = canvas.getContext('2d');
    if (context) {
      context.font = font;
      context.textAlign = 'center';
      context.textBaseline = 'middle';
      context.fillStyle = '#fff';
      list.forEach((char, index) => {
        const column = index % columns;
        const row = Math.floor(index / columns);
        context.fillText(char, column * ATLAS_CELL_W + ATLAS_CELL_W / 2, row * ATLAS_CELL_H + ATLAS_CELL_H / 2 + 3);
      });
    }
    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, canvas);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return { texture, count: list.length, grid: [columns, rows] };
  };

  class GradientASCIIBackground {
    constructor(container, userConfig = {}) {
      this.container = container;
      this.canvas = container.querySelector('.gradient-ascii-canvas');
      this.config = Object.assign({}, gradientASCIIConfig, userConfig);
      this.disposed = false;
      this.rafId = 0;
      this.running = false;
      this.inViewport = true;
      this.lastTimestamp = 0;
      this.elapsed = 0;
      this.frameCount = 0;
      this.introProgress = this.config.intro ? 0 : 1;

      this.trailData = new Float32Array(MAX_TRAIL * 4);
      this.trailHead = 0;
      this.lastTrailPoint = null;
      this.clicksData = new Float32Array(MAX_CLICKS * 4);
      this.clickHead = 0;

      this.width = 0;
      this.height = 0;
      this.dpr = 1;

      this.motionQuery = typeof window.matchMedia === 'function'
        ? window.matchMedia('(prefers-reduced-motion: reduce)')
        : null;
      this.reducedMotion = Boolean(this.motionQuery && this.motionQuery.matches);

      this.gl = null;
      this.vao = null;
      this.programs = {};
      this.targets = {};
      this.atlas = null;
      this.rampData = new Float32Array(MAX_COLORS * 3);
      this.colorCount = 1;

      this._onResize = this._resize.bind(this);
      this._onVisibilityChange = this._handleVisibilityChange.bind(this);
      this._onPointerMove = this._handlePointerMove.bind(this);
      this._onPointerDown = this._handlePointerDown.bind(this);
      this._onMotionChange = this._handleMotionChange.bind(this);
      this._onContextLost = this._handleContextLost.bind(this);
      this._onUnload = this.dispose.bind(this);
      this._tick = this._loop.bind(this);

      this._init();
    }

    _enterFallback() {
      this.container.classList.add('gradient-ascii-fallback');
      this._stopLoop();
    }

    _init() {
      if (!this.canvas) {
        this._enterFallback();
        return;
      }

      const gl = this.canvas.getContext('webgl2', {
        alpha: true,
        antialias: false,
        depth: false,
        stencil: false,
        premultipliedAlpha: true,
        preserveDrawingBuffer: false
      });

      if (!gl) {
        this._enterFallback();
        return;
      }

      this.gl = gl;
      gl.getExtension('KHR_parallel_shader_compile');

      const fieldProg = link(gl, FIELD);
      const haloProg = link(gl, HALO);
      const blurProg = link(gl, BLUR);
      const compositeProg = link(gl, COMPOSITE);

      if (
        !resolve(gl, fieldProg) ||
        !resolve(gl, haloProg) ||
        !resolve(gl, blurProg) ||
        !resolve(gl, compositeProg)
      ) {
        [fieldProg, haloProg, blurProg, compositeProg].forEach((p) => {
          if (p && p.program) gl.deleteProgram(p.program);
        });
        this.gl = null;
        this._enterFallback();
        return;
      }

      this.programs = {
        field: fieldProg,
        halo: haloProg,
        blur: blurProg,
        composite: compositeProg
      };

      this.vao = gl.createVertexArray();
      this.targets = {
        field: createTarget(gl, 2),
        haloA: createTarget(gl, 1),
        haloB: createTarget(gl, 1)
      };

      const colors = Array.isArray(this.config.colors) && this.config.colors.length
        ? this.config.colors.slice(0, MAX_COLORS)
        : DEFAULT_COLORS;
      this.colorCount = colors.length;
      colors.forEach((hex, idx) => {
        const lab = toLab(hexToRgb(hex));
        this.rampData[idx * 3] = lab[0];
        this.rampData[idx * 3 + 1] = lab[1];
        this.rampData[idx * 3 + 2] = lab[2];
      });

      const chars = this.config.characters || DEFAULT_CHARACTERS;
      const fontFamily = this.config.fontFamily || DEFAULT_FONT;
      this.atlas = buildAtlas(gl, chars, fontFamily);

      if (document.fonts && typeof document.fonts.load === 'function') {
        const fontSpec = `300 ${Math.round(ATLAS_CELL_H * FONT_SCALE)}px ${fontFamily}`;
        document.fonts.load(fontSpec).then(() => {
          if (this.disposed || !this.gl) return;
          if (this.atlas && this.atlas.texture) {
            this.gl.deleteTexture(this.atlas.texture);
          }
          this.atlas = buildAtlas(this.gl, chars, fontFamily);
          this._render(0);
        }).catch(() => {});
      }

      this.canvas.addEventListener('webglcontextlost', this._onContextLost, false);
      document.addEventListener('visibilitychange', this._onVisibilityChange);
      window.addEventListener('pagehide', this._onUnload);
      window.addEventListener('beforeunload', this._onUnload);

      if (this.config.mouseInteraction) {
        window.addEventListener('pointermove', this._onPointerMove, { passive: true });
        window.addEventListener('pointerdown', this._onPointerDown, { passive: true });
      }

      if (this.motionQuery) {
        if (typeof this.motionQuery.addEventListener === 'function') {
          this.motionQuery.addEventListener('change', this._onMotionChange);
        } else if (typeof this.motionQuery.addListener === 'function') {
          this.motionQuery.addListener(this._onMotionChange);
        }
      }

      if (typeof ResizeObserver === 'function') {
        this.resizeObserver = new ResizeObserver(this._onResize);
        this.resizeObserver.observe(this.container);
      } else {
        window.addEventListener('resize', this._onResize, { passive: true });
      }

      if (typeof IntersectionObserver === 'function') {
        this.intersectionObserver = new IntersectionObserver((entries) => {
          const entry = entries[0];
          this.inViewport = entry ? entry.isIntersecting : true;
          this._syncPlayback();
        }, { threshold: 0 });
        this.intersectionObserver.observe(this.container);
      }

      this.container.classList.remove('gradient-ascii-fallback');
      this._resize();
      this._syncPlayback();
    }

    _handleContextLost(event) {
      event.preventDefault();
      this._enterFallback();
      this._releaseGLResources();
      this.gl = null;
    }

    _handleMotionChange(event) {
      this.reducedMotion = Boolean(event.matches);
      if (this.reducedMotion) {
        this.trailData.fill(0);
        this.clicksData.fill(0);
        this.lastTrailPoint = null;
        this.introProgress = 1;
      }
      this._syncPlayback();
    }

    _handleVisibilityChange() {
      this._syncPlayback();
    }

    _toNormalizedPoint(clientX, clientY) {
      const rect = this.container.getBoundingClientRect();
      if (!rect.width || !rect.height) return null;
      const nx = (clientX - rect.left) / rect.width;
      const ny = 1 - (clientY - rect.top) / rect.height;
      const aspect = this.width / Math.max(1, this.height);
      return [(nx - 0.5) * aspect, ny - 0.5];
    }

    _handlePointerMove(event) {
      if (this.disposed || this.reducedMotion || !this.config.mouseInteraction) return;
      const point = this._toNormalizedPoint(event.clientX, event.clientY);
      if (!point) return;
      if (this.lastTrailPoint) {
        const dx = point[0] - this.lastTrailPoint[0];
        const dy = point[1] - this.lastTrailPoint[1];
        if (Math.hypot(dx, dy) < TRAIL_STEP) return;
      }
      this.lastTrailPoint = point;
      const offset = this.trailHead * 4;
      this.trailData[offset] = point[0];
      this.trailData[offset + 1] = point[1];
      this.trailData[offset + 2] = 1.0;
      this.trailData[offset + 3] = 0.0;
      this.trailHead = (this.trailHead + 1) % MAX_TRAIL;
    }

    _handlePointerDown(event) {
      if (this.disposed || this.reducedMotion || !this.config.mouseInteraction) return;
      if ((CLICK_EFFECTS[this.config.clickEffect] ?? 0) === 0) return;
      const point = this._toNormalizedPoint(event.clientX, event.clientY);
      if (!point) return;
      const offset = this.clickHead * 4;
      this.clicksData[offset] = point[0];
      this.clicksData[offset + 1] = point[1];
      this.clicksData[offset + 2] = 0.0;
      this.clicksData[offset + 3] = 1.0;
      this.clickHead = (this.clickHead + 1) % MAX_CLICKS;
    }

    _resize() {
      if (this.disposed || !this.gl || !this.canvas) return;
      const rect = this.container.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const width = Math.max(1, Math.round(rect.width * dpr));
      const height = Math.max(1, Math.round(rect.height * dpr));
      if (this.width === width && this.height === height && this.dpr === dpr) return;

      this.dpr = dpr;
      this.width = width;
      this.height = height;
      this.canvas.width = width;
      this.canvas.height = height;

      const gl = this.gl;
      sizeTarget(gl, this.targets.field, width, height);
      const haloW = Math.max(1, Math.floor(width / HALO_DOWNSCALE));
      const haloH = Math.max(1, Math.floor(height / HALO_DOWNSCALE));
      sizeTarget(gl, this.targets.haloA, haloW, haloH);
      sizeTarget(gl, this.targets.haloB, haloW, haloH);

      if (this.reducedMotion || !this.running) {
        this._render(0);
      }
    }

    _syncPlayback() {
      if (this.disposed || !this.gl) return;
      if (this.reducedMotion) {
        this._stopLoop();
        this.introProgress = 1;
        this._render(0);
        return;
      }
      const shouldRun = !document.hidden && this.inViewport;
      if (shouldRun && !this.running) {
        this.running = true;
        this.lastTimestamp = 0;
        this.rafId = window.requestAnimationFrame(this._tick);
      } else if (!shouldRun && this.running) {
        this._stopLoop();
      }
    }

    _stopLoop() {
      this.running = false;
      if (this.rafId) {
        window.cancelAnimationFrame(this.rafId);
        this.rafId = 0;
      }
    }

    _loop(timestamp) {
      if (this.disposed || !this.running) return;
      const dt = this.lastTimestamp ? clamp((timestamp - this.lastTimestamp) / 1000, 0, 0.1) : 0;
      this.lastTimestamp = timestamp;
      this._render(dt);
      if (this.running) {
        this.rafId = window.requestAnimationFrame(this._tick);
      }
    }

    _bindGlyphUniforms(programInfo, isHalo) {
      const gl = this.gl;
      const u = programInfo.uniforms;
      const cellH = Math.max(6, this.config.cellSize * this.dpr);
      const cellW = Math.max(4, cellH * (ATLAS_CELL_W / ATLAS_CELL_H));
      const offsetX = (this.width % cellW) * 0.5;
      const offsetY = (this.height % cellH) * 0.5;

      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, this.targets.field.textures[0]);
      if (u.uField) gl.uniform1i(u.uField, 0);

      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, this.targets.field.textures[1]);
      if (u.uAux) gl.uniform1i(u.uAux, 1);

      gl.activeTexture(gl.TEXTURE2);
      gl.bindTexture(gl.TEXTURE_2D, this.atlas.texture);
      if (u.uAtlas) gl.uniform1i(u.uAtlas, 2);

      if (u.uResolution) gl.uniform2f(u.uResolution, this.width, this.height);
      if (u.uCell) gl.uniform2f(u.uCell, cellW, cellH);
      if (u.uOffset) gl.uniform2f(u.uOffset, offsetX, offsetY);
      if (u.uAtlasGrid) gl.uniform2f(u.uAtlasGrid, this.atlas.grid[0], this.atlas.grid[1]);
      if (u.uCount) gl.uniform1f(u.uCount, this.atlas.count);
      if (u.uDensity) gl.uniform1f(u.uDensity, this.config.density);
      if (u.uOpacity) gl.uniform1f(u.uOpacity, this.config.glyphOpacity);
      if (u.uFlicker) gl.uniform1f(u.uFlicker, this.reducedMotion ? 0 : this.config.flicker);
      if (u.uDepth) gl.uniform1f(u.uDepth, this.config.depthOfField);
      if (u.uGlyphTime) gl.uniform1f(u.uGlyphTime, this.reducedMotion ? 0 : this.elapsed);
      if (u.uSeedValue) gl.uniform1f(u.uSeedValue, this.config.variation || 0);
      if (u.uLight) gl.uniform1f(u.uLight, this.config.lightMode ? 1 : 0);

      if (isHalo && u.uDownscale) {
        gl.uniform1f(u.uDownscale, HALO_DOWNSCALE);
      }
    }

    _render(dt) {
      const gl = this.gl;
      if (!gl || !this.width || !this.height || !this.atlas) return;

      if (!this.reducedMotion) {
        this.elapsed += dt;
        this.frameCount += 1;
        if (this.config.intro && this.introProgress < 1) {
          this.introProgress = clamp(this.introProgress + dt / INTRO_SECONDS, 0, 1);
        } else {
          this.introProgress = 1;
        }
        for (let i = 0; i < MAX_TRAIL; i++) {
          const idx = i * 4 + 2;
          if (this.trailData[idx] > 0) {
            this.trailData[idx] = Math.max(0, this.trailData[idx] - dt / TRAIL_LIFE);
          }
        }
        for (let i = 0; i < MAX_CLICKS; i++) {
          const base = i * 4;
          if (this.clicksData[base + 3] > 0) {
            this.clicksData[base + 2] += dt;
            this.clicksData[base + 3] = Math.max(0, 1 - this.clicksData[base + 2] / CLICK_LIFE);
          }
        }
      } else {
        this.introProgress = 1;
      }

      gl.bindVertexArray(this.vao);
      gl.disable(gl.BLEND);

      // Pass 1: FIELD (dual render targets: outColor + outAux)
      const field = this.programs.field;
      const fu = field.uniforms;
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.targets.field.framebuffer);
      gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
      gl.viewport(0, 0, this.width, this.height);
      gl.useProgram(field.program);

      const aspect = this.width / Math.max(1, this.height);
      const variation = this.config.variation || 0;
      if (fu.uAspect) gl.uniform1f(fu.uAspect, aspect);
      if (fu.uTime) gl.uniform1f(fu.uTime, this.reducedMotion ? 0 : this.elapsed * this.config.speed);
      if (fu.uShape) gl.uniform1i(fu.uShape, SHAPES[this.config.shape] ?? 0);
      if (fu.uRamp) gl.uniform3fv(fu.uRamp, this.rampData);
      if (fu.uCount) gl.uniform1i(fu.uCount, this.colorCount);
      if (fu.uScale) gl.uniform1f(fu.uScale, this.config.scale);
      if (fu.uSoftness) gl.uniform1f(fu.uSoftness, this.config.softness);
      if (fu.uFlow) gl.uniform1f(fu.uFlow, this.config.flow);
      if (fu.uSeed) gl.uniform2f(fu.uSeed, 0.37 + variation * 1.73, 0.81 + variation * 2.19);
      if (fu.uTrail) gl.uniform4fv(fu.uTrail, this.trailData);
      if (fu.uRadius) gl.uniform1f(fu.uRadius, this.config.scrambleRadius);
      if (fu.uClicks) gl.uniform4fv(fu.uClicks, this.clicksData);
      if (fu.uClickEffect) {
        gl.uniform1i(
          fu.uClickEffect,
          this.reducedMotion ? 0 : (CLICK_EFFECTS[this.config.clickEffect] ?? 0)
        );
      }
      if (fu.uIntro) gl.uniform1f(fu.uIntro, this.introProgress);
      if (fu.uFrame) gl.uniform1f(fu.uFrame, this.reducedMotion ? 0 : this.frameCount);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // Pass 2: HALO downscaled glyph buffer
      const halo = this.programs.halo;
      const haloW = this.targets.haloA.width;
      const haloH = this.targets.haloA.height;
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.targets.haloA.framebuffer);
      gl.drawBuffers([gl.COLOR_ATTACHMENT0]);
      gl.viewport(0, 0, haloW, haloH);
      gl.useProgram(halo.program);
      this._bindGlyphUniforms(halo, true);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // Pass 3: Separable Gaussian BLUR ping-pong (haloA -> haloB -> haloA)
      const blur = this.programs.blur;
      const bu = blur.uniforms;
      gl.useProgram(blur.program);
      gl.activeTexture(gl.TEXTURE0);

      gl.bindFramebuffer(gl.FRAMEBUFFER, this.targets.haloB.framebuffer);
      gl.bindTexture(gl.TEXTURE_2D, this.targets.haloA.textures[0]);
      if (bu.uSource) gl.uniform1i(bu.uSource, 0);
      if (bu.uStep) gl.uniform2f(bu.uStep, 1 / haloW, 0);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      gl.bindFramebuffer(gl.FRAMEBUFFER, this.targets.haloA.framebuffer);
      gl.bindTexture(gl.TEXTURE_2D, this.targets.haloB.textures[0]);
      if (bu.uSource) gl.uniform1i(bu.uSource, 0);
      if (bu.uStep) gl.uniform2f(bu.uStep, 0, 1 / haloH);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // Pass 4: COMPOSITE to default framebuffer
      const comp = this.programs.composite;
      const cu = comp.uniforms;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, this.width, this.height);
      gl.useProgram(comp.program);
      this._bindGlyphUniforms(comp, false);

      gl.activeTexture(gl.TEXTURE3);
      gl.bindTexture(gl.TEXTURE_2D, this.targets.haloA.textures[0]);
      if (cu.uHalo) gl.uniform1i(cu.uHalo, 3);
      if (cu.uGlow) gl.uniform1f(cu.uGlow, this.config.glow);
      if (cu.uGradient) gl.uniform1f(cu.uGradient, this.config.gradientOpacity);
      if (cu.uGrain) gl.uniform1f(cu.uGrain, this.reducedMotion ? 0 : this.config.grain);
      if (cu.uFrame) gl.uniform1f(cu.uFrame, this.reducedMotion ? 0 : this.frameCount);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      gl.bindVertexArray(null);
    }

    _releaseGLResources() {
      const gl = this.gl;
      if (!gl) return;
      Object.values(this.programs).forEach((item) => {
        if (item && item.program) gl.deleteProgram(item.program);
      });
      this.programs = {};
      Object.values(this.targets).forEach((target) => {
        if (!target) return;
        if (Array.isArray(target.textures)) {
          target.textures.forEach((tex) => {
            if (tex) gl.deleteTexture(tex);
          });
        }
        if (target.framebuffer) gl.deleteFramebuffer(target.framebuffer);
      });
      this.targets = {};
      if (this.atlas && this.atlas.texture) {
        gl.deleteTexture(this.atlas.texture);
      }
      this.atlas = null;
      if (this.vao) {
        gl.deleteVertexArray(this.vao);
        this.vao = null;
      }
    }

    dispose() {
      if (this.disposed) return;
      this.disposed = true;
      this._stopLoop();

      if (this.resizeObserver) {
        this.resizeObserver.disconnect();
        this.resizeObserver = null;
      } else {
        window.removeEventListener('resize', this._onResize);
      }
      if (this.intersectionObserver) {
        this.intersectionObserver.disconnect();
        this.intersectionObserver = null;
      }

      document.removeEventListener('visibilitychange', this._onVisibilityChange);
      window.removeEventListener('pointermove', this._onPointerMove);
      window.removeEventListener('pointerdown', this._onPointerDown);
      window.removeEventListener('pagehide', this._onUnload);
      window.removeEventListener('beforeunload', this._onUnload);

      if (this.canvas) {
        this.canvas.removeEventListener('webglcontextlost', this._onContextLost);
      }
      if (this.motionQuery) {
        if (typeof this.motionQuery.removeEventListener === 'function') {
          this.motionQuery.removeEventListener('change', this._onMotionChange);
        } else if (typeof this.motionQuery.removeListener === 'function') {
          this.motionQuery.removeListener(this._onMotionChange);
        }
      }

      this._releaseGLResources();
      this.gl = null;
      if (this.container && this.container.__gradientAsciiInstance === this) {
        delete this.container.__gradientAsciiInstance;
      }
    }
  }

  function initGradientASCII() {
    const container = document.getElementById('gradient-ascii-bg');
    if (!container || container.__gradientAsciiInstance) return;
    container.__gradientAsciiInstance = new GradientASCIIBackground(container, gradientASCIIConfig);
  }

  window.GradientASCIIBackground = GradientASCIIBackground;
  window.gradientASCIIConfig = gradientASCIIConfig;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initGradientASCII, { once: true });
  } else {
    initGradientASCII();
  }
})();
