// TeaRex Studio core: renderer, sculpting, materials, brand lettering and small helpers.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
export { THREE };
export const PI = Math.PI, W = 1080, H = 1920;
export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), lerp = (a, b, k) => a + (b - a) * k, seg = (t, a, b) => clamp((t - a) / ((b - a) || 1e-6));
export const eo = (t) => 1 - (1 - t) ** 3, eio = (t) => (t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2), eob = (t) => 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2;
export const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), rnd = (i) => { const x = Math.sin(i * 91.7 + 47.3) * 15731.743; return x - Math.floor(x); };
export const one = () => [1, 1, 1], ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); }, mix3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const Q = new URLSearchParams(typeof location === 'undefined' ? '' : location.search);
export const Quality = { shadow: +(Q.get('shadow') || 1024), detail: +(Q.get('detail') || 1) };

// ---------- colours, textures, meshes ----------
/** a colour that never throws: bad values fall back */
export const color = (c, d = '#cccccc') => { if (typeof c !== 'string') return new THREE.Color(d); const k = new THREE.Color(d); const s = c.trim(); if (/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(s) || THREE.Color.NAMES[s.toLowerCase()] !== undefined || /^(rgb|hsl)\(/.test(s)) k.set(s); return k; };
export const hex = (c, d) => '#' + color(c, d).getHexString();
export const rgb = (c) => { const k = color(c); return [k.r, k.g, k.b]; };
export const shade = (c, k) => '#' + color(c).multiplyScalar(k).getHexString();
export const cvs = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
export const M = (geo, mat, pos, rot) => { const m = new THREE.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; if (pos) m.position.set(...pos); if (rot) m.rotation.set(...rot); return m; };
export const toon = (c, r = .55, o = {}) => new THREE.MeshPhysicalMaterial({ color: c, roughness: r, ...o });
export const FONT = "Mont, Hind, 'Noto Sans Bengali', 'Nirmala UI', 'Segoe UI Emoji', 'Segoe UI', sans-serif", DISPLAY = "Anton, Hind, 'Nirmala UI', 'Segoe UI Emoji', Impact, sans-serif";

// ---------- the brand, drawn on things ----------
export const Brand = { name: 'TeaRexVideo', product: 'THE PRODUCT', accent: '#FFD21F' };
/** splits "TeaRexVideo" into two colours at its last capital */
export function brandParts() { const n = Brand.name || ''; const m = n.match(/^(.+?)([A-Z][^A-Z]*)$/) || n.match(/^(.+?\s)(\S+)$/); return m ? [m[1], m[2]] : [n, '']; }
export function brand(g, x, y, size, a = '#FFFFFF', b = '#FFD21F', maxW = 9999) { const [p, q] = brandParts(); g.save(); g.font = `900 ${size}px ${FONT}`; g.textBaseline = 'middle'; g.textAlign = 'left'; const w1 = g.measureText(p).width, w = w1 + g.measureText(q).width, k = Math.min(1, maxW / (w || 1)); g.translate(x, y); g.scale(k, k); g.fillStyle = a; g.fillText(p, -w / 2, 0); g.fillStyle = b; g.fillText(q, -w / 2 + w1, 0); g.restore(); }
export const decal = (w, h, cw, ch, f, pos, rot, o = {}) => { const m = M(new THREE.PlaneGeometry(w, h), new THREE.MeshPhysicalMaterial({ map: cvs(cw, ch, f), transparent: true, roughness: .45, ...o }), pos, rot); m.castShadow = false; return m; };
/** centred text that shrinks and wraps to fit a box */
export function fitText(g, s, x, y, w, h, { font = DISPLAY, fill = '#fff', stroke, weight = '' } = {}) {
  const words = String(s).replace(/\{brand\}/gi, Brand.name).replace(/\{product\}/gi, Brand.product).split(/\s+/).filter(Boolean); if (!words.length) return; let best = null;
  for (let n = 1; n <= Math.min(4, words.length); n++) { const per = Math.ceil(words.length / n), L = []; for (let i = 0; i < words.length; i += per) L.push(words.slice(i, i + per).join(' ')); g.font = `${weight} 100px ${font}`; const k = Math.min(w / Math.max(...L.map((l) => g.measureText(l).width || 1)), h / (L.length * 112)); if (!best || k > best.k) best = { k, L }; }
  g.save(); g.textAlign = 'center'; g.textBaseline = 'middle'; const z = best.k * 100; g.font = `${weight} ${z}px ${font}`; g.lineJoin = 'round'; best.L.forEach((l, i) => { const yy = y + (i - (best.L.length - 1) / 2) * z * 1.1; if (stroke) { g.lineWidth = z * .16; g.strokeStyle = stroke; g.strokeText(l, x, yy); } g.fillStyle = fill; g.fillText(l, x, yy); }); g.restore();
}

// ---------- distance shapes (p = [x, y, z], metres) ----------
const len = Math.hypot;
export const sphere = (p, c, r) => Math.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2) - r;
export function ellipsoid(p, c, r) { const x = (p[0] - c[0]) / r[0], y = (p[1] - c[1]) / r[1], z = (p[2] - c[2]) / r[2], a = Math.sqrt(x * x + y * y + z * z), X = x / r[0], Y = y / r[1], Z = z / r[2]; return a * (a - 1) / (Math.sqrt(X * X + Y * Y + Z * Z) || 1e-9); }
export function capsule(p, a, b, ra, rb = ra) { const x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2], u = p[0] - a[0], v = p[1] - a[1], w = p[2] - a[2], h = clamp((u * x + v * y + w * z) / (x * x + y * y + z * z || 1e-9)); return Math.sqrt((u - x * h) ** 2 + (v - y * h) ** 2 + (w - z * h) ** 2) - (ra + (rb - ra) * h); }
export function rbox(p, c, s, r) { const x = Math.abs(p[0] - c[0]) - s[0] + r, y = Math.abs(p[1] - c[1]) - s[1] + r, z = Math.abs(p[2] - c[2]) - s[2] + r, X = Math.max(x, 0), Y = Math.max(y, 0), Z = Math.max(z, 0); return Math.sqrt(X * X + Y * Y + Z * Z) + Math.min(Math.max(x, y, z), 0) - r; }
export const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k / 4; }, smax = (a, b, k) => -smin(-a, -b, k), ssub = (a, b, k) => smax(a, -b, k);
const hh = (i, j, k) => { const s = Math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return (s - Math.floor(s)) * 2 - 1; };
export function noise3(x, y, z) { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = x - i, g = y - j, h = z - k, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), w = h * h * (3 - 2 * h), r = (a, b) => lerp(hh(i, j + a, k + b), hh(i + 1, j + a, k + b), u); return lerp(lerp(r(0, 0), r(1, 0), v), lerp(r(0, 1), r(1, 1), v), w); }

/** turns a distance function into a smooth mesh (surface nets); empty space is skipped in blocks, so it is quick */
export function polygonise(f, [lo, hi], step, paint) {
  step /= Quality.detail; const n = [0, 1, 2].map((a) => Math.ceil((hi[a] - lo[a]) / step) + 1), [nx, ny, nz] = n, V = new Float32Array(nx * ny * nz).fill(1), at = (i, j, k) => i + nx * (j + ny * k), p = [0, 0, 0], B = 5, reach = step * B * 1.75;
  for (let k = 0; k < nz; k += B) for (let j = 0; j < ny; j += B) for (let i = 0; i < nx; i += B) {
    p[0] = lo[0] + (i + B / 2) * step; p[1] = lo[1] + (j + B / 2) * step; p[2] = lo[2] + (k + B / 2) * step; const d = f(p), far = Math.abs(d) > reach;
    for (let c = k; c < Math.min(nz, k + B); c++) for (let b = j; b < Math.min(ny, j + B); b++) for (let a = i; a < Math.min(nx, i + B); a++) { if (far) { V[at(a, b, c)] = d; continue; } p[0] = lo[0] + a * step; p[1] = lo[1] + b * step; p[2] = lo[2] + c * step; V[at(a, b, c)] = f(p); }
  }
  const cell = new Map(), pos = [], key = (i, j, k) => i + nx * (j + ny * k), c8 = new Float32Array(8), E = []; for (let a = 0; a < 8; a++) for (const b of [1, 2, 4]) if (!(a & b)) E.push([a, a | b]);
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let m = 0; for (let c = 0; c < 8; c++) { c8[c] = V[at(i + (c & 1), j + (c >> 1 & 1), k + (c >> 2 & 1))]; if (c8[c] < 0) m |= 1 << c; } if (!m || m === 255) continue; let x = 0, y = 0, z = 0, q = 0;
    for (const [a, b] of E) { if ((c8[a] < 0) === (c8[b] < 0)) continue; const t = c8[a] / (c8[a] - c8[b]); x += lerp(a & 1, b & 1, t); y += lerp(a >> 1 & 1, b >> 1 & 1, t); z += lerp(a >> 2 & 1, b >> 2 & 1, t); q++; }
    cell.set(key(i, j, k), pos.length / 3); pos.push(lo[0] + (i + x / q) * step, lo[1] + (j + y / q) * step, lo[2] + (k + z / q) * step);
  }
  const idx = [], quad = (a, b, c, d, flip) => { if ([a, b, c, d].some((v) => v === undefined)) return; flip ? idx.push(a, c, b, a, d, c) : idx.push(a, b, c, a, c, d); }, g = (i, j, k) => cell.get(key(i, j, k));
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) { const s = V[at(i, j, k)] < 0;
    if (j && k && s !== V[at(i + 1, j, k)] < 0) quad(g(i, j - 1, k - 1), g(i, j, k - 1), g(i, j, k), g(i, j - 1, k), !s);
    if (i && k && s !== V[at(i, j + 1, k)] < 0) quad(g(i - 1, j, k - 1), g(i - 1, j, k), g(i, j, k), g(i, j, k - 1), !s);
    if (i && j && s !== V[at(i, j, k + 1)] < 0) quad(g(i - 1, j - 1, k), g(i, j - 1, k), g(i, j, k), g(i - 1, j, k), !s); }
  const nr = new Float32Array(pos.length), co = new Float32Array(pos.length), e = step * .5, q = [0, 0, 0], at3 = (x, y, z) => { q[0] = x; q[1] = y; q[2] = z; return f(q); };
  for (let v = 0; v < pos.length; v += 3) { const x = pos[v], y = pos[v + 1], z = pos[v + 2]; let a = at3(x + e, y, z) - at3(x - e, y, z), b = at3(x, y + e, z) - at3(x, y - e, z), c = at3(x, y, z + e) - at3(x, y, z - e); const l = Math.sqrt(a * a + b * b + c * c) || 1; nr[v] = a / l; nr[v + 1] = b / l; nr[v + 2] = c / l; const C = paint([x, y, z], [a / l, b / l, c / l]); co[v] = C[0]; co[v + 1] = C[1]; co[v + 2] = C[2]; }
  const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); G.setAttribute('normal', new THREE.BufferAttribute(nr, 3)); G.setAttribute('color', new THREE.BufferAttribute(co, 3)); G.setIndex(idx); return G;
}
/** polygonise + baked soft contact shading in the vertex colours */
export function sculpt(f, bounds, step, col = one, ao = .045, dark = .18) { return polygonise(f, bounds, step, (p, n) => { const s = (d) => f([p[0] + n[0] * d, p[1] + n[1] * d, p[2] + n[2] * d]) / d, a = s(ao), b = s(ao * .4), k = dark + (1 - dark) * ss(.25, 1, Math.min(a, (a + b) / 2)), c = col(p); return [c[0] * k, c[1] * k ** 1.15, c[2] * k ** 1.25]; }); }
/** fine fabric / skin bumps in object space */
export function bumpy(mat, freq = [90, 90, 90], amp = .25) {
  mat.onBeforeCompile = (s) => { s.uniforms.uF = { value: V3(...freq) }; s.uniforms.uA = { value: amp }; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP; varying mat3 vNM;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOP = position; vNM = normalMatrix;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vOP; varying mat3 vNM; uniform vec3 uF; uniform float uA;
      float bh(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      float bn(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.-2.*f); return mix(mix(mix(bh(i),bh(i+vec3(1,0,0)),f.x),mix(bh(i+vec3(0,1,0)),bh(i+vec3(1,1,0)),f.x),f.y),mix(mix(bh(i+vec3(0,0,1)),bh(i+vec3(1,0,1)),f.x),mix(bh(i+vec3(0,1,1)),bh(i+vec3(1,1,1)),f.x),f.y),f.z); }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      { vec3 q = vOP * uF; float e = .35, b0 = bn(q); vec3 d = vec3(bn(q+vec3(e,0,0))-b0, bn(q+vec3(0,e,0))-b0, bn(q+vec3(0,0,e))-b0); normal = normalize(normal - vNM * d * uA); }`); };
  mat.customProgramCacheKey = () => 'bumpy'; return mat;
}

// ---------- light + film look ----------
export const lights = (s, { key = '#FFEFD6', kI = 2.6, pos = [-3, 5, 4.5], sky = '#EAF4FF', gr = '#D0A47A', hI = 1.2, rim = '#CFE8FF', rI = 1.3, box = 3.4, tgt = [0, .8, 0], far = 26 } = {}) => {
  const k = new THREE.DirectionalLight(key, kI); k.position.set(...pos); k.target.position.set(...tgt); k.castShadow = true; k.shadow.mapSize.set(Quality.shadow, Quality.shadow); k.shadow.bias = -.0004; k.shadow.normalBias = .02; k.shadow.radius = 5; Object.assign(k.shadow.camera, { left: -box, right: box, top: box, bottom: -box, near: .1, far });
  const h = new THREE.HemisphereLight(sky, gr, hI), r = new THREE.DirectionalLight(rim, rI); r.position.set(3, 3.5, -4); s.add(k, k.target, h, r); return { k, h, r };
};
export const LOOK = (o = {}) => ({ exposure: .83, bloom: .08, bloomThreshold: .96, vignette: .24, grain: .01, warm: .02, sat: 1.14, con: 1.07, ...o });
const FILM = { uniforms: { tDiffuse: { value: null }, vig: { value: .24 }, grain: { value: .01 }, time: { value: 0 }, warm: { value: .02 }, sat: { value: 1.14 }, con: { value: 1.07 }, tint: { value: new THREE.Color('#ffffff') } }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float vig, grain, time, warm, sat, con; uniform vec3 tint; varying vec2 u; float r(vec2 p){ return fract(sin(dot(p, vec2(12.98, 78.23)) + time * 7.1) * 43758.5); }
    void main(){ vec3 c = texture2D(tDiffuse, u).rgb; float l = dot(c, vec3(.299, .587, .114)); c = mix(vec3(l), c, sat); c = clamp((c - .42) * con + .42, 0., 1.) * tint; vec2 d = u - .5; d.x *= .5625; c *= 1. - vig * smoothstep(.25, .75, length(d) * 1.4); c += (r(u * 1000.) - .5) * grain; c.r += warm * .5; c.b -= warm * .5; gl_FragColor = vec4(c, 1.); }` };
export function makeEngine(canvas, { w = W, h = H, samples = 4 } = {}) {
  canvas.width = w; canvas.height = h; const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); renderer.setPixelRatio(1); renderer.setSize(w, h, false); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const envMap = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture, comp = new EffectComposer(renderer, new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples })); comp.setSize(w, h);
  const rp = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera()), bloom = new UnrealBloomPass(new THREE.Vector2(w / 2, h / 2), .1, .6, .95), film = new ShaderPass(FILM); comp.addPass(rp); comp.addPass(bloom); comp.addPass(new OutputPass()); comp.addPass(film);
  const gl = renderer.getContext(), info = gl.getExtension('WEBGL_debug_renderer_info');
  return { renderer, envMap, env(build) { const s = new THREE.Scene(), p = new THREE.PMREMGenerator(renderer); build(s); const e = p.fromScene(s, .035).texture; p.dispose(); return e; }, gpu: info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : 'unknown', render(scene, cam, k = {}) { rp.scene = scene; rp.camera = cam; bloom.strength = k.bloom ?? .08; bloom.threshold = k.bloomThreshold ?? .96; renderer.toneMappingExposure = k.exposure ?? .83; const U = film.uniforms; U.vig.value = k.vignette ?? .24; U.grain.value = k.grain ?? .01; U.warm.value = k.warm ?? .02; U.sat.value = k.sat ?? 1.14; U.con.value = k.con ?? 1.07; U.time.value = k.t ?? 0; U.tint.value.set(k.tint || '#ffffff'); comp.render(); } };
}
