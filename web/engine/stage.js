// The stage: one page that can draw any moment of a project. In the cloud, hidden copies of it take jobs from the Python server.
import { makeEngine, W, H, Quality } from './core.js';
import { makeFilm } from './realfilm.js';
import { Director, ACTIONS, MOODS, HAIRS } from './director.js';
import { captionChunks, drawCaption, drawWatermark, FX } from './fx.js';
import { SETS } from './sets.js';
import { LIB } from './props.js';
const Q = new URLSearchParams(location.search), out = document.getElementById('out'), gl = document.getElementById('gl'), post = async (u, body, h = {}) => fetch(u, { method: 'POST', body, headers: h });
let E = null, D = null, size = null, cur = null, caps = [];
await Promise.all([document.fonts.load('900 60px Mont'), document.fonts.load('700 60px Mont'), document.fonts.load('60px Anton'), document.fonts.load('700 60px Hind', 'আ')]).catch(() => {});
function setup(scale, aa, real = false) { const k = scale + '|' + aa + '|' + real; if (size === k) return; size = k; const w = Math.round(W * scale / 2) * 2, h = Math.round(H * scale / 2) * 2; if (E) { E.renderer.dispose(); const c = gl.cloneNode(); Stage.gl.replaceWith(c); Stage.gl = c; } E = (real ? makeFilm : makeEngine)(Stage.gl, { w, h, samples: aa }); D = new Director(E, out); cur = null; }
export const Stage = window.Stage = {
  gl, catalog: { sets: SETS, props: Object.keys(LIB), actions: ACTIONS, moods: MOODS, hair: HAIRS, fx: FX }, get gpu() { return E ? E.gpu : ''; },
  async load(p, t, { scale = 1, aa = 4 } = {}) { setup(scale, aa, p.look?.style === 'real'); D.load(p, t); await D.ready(); caps = t.scenes.flatMap((s) => captionChunks(s.words)); caps.forEach((c, i) => { const n = caps[i + 1]; c.e = n ? (n.s - c.e > .7 ? c.e + .3 : n.s) : c.e + .35; }); cur = { p, t }; },
  draw(t) { const { p } = cur; D.draw(t); const c = out.getContext('2d'); drawWatermark(c, p.look?.watermark ? p.brand : ''); drawCaption(c, caps.find((k) => t >= k.s && t < k.e), t, { ...(p.look?.style === 'real' ? { style: 'small' } : {}), ...(p.look?.captions || {}) }); return [...D.warn]; },
  blob(q = .94, w = 0) { let c = out; if (w && w < W) { c = document.createElement('canvas'); c.width = w; c.height = Math.round(w * H / W / 2) * 2; const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(out, 0, 0, c.width, c.height); } return new Promise((r) => c.toBlob(r, 'image/jpeg', q)); },
};
setup(+(Q.get('scale') || 1), +(Q.get('aa') ?? 4));
if (Q.has('worker')) {
  const id = Q.get('worker'), K = 'k=' + (Q.get('k') || ''), J = { 'Content-Type': 'application/json' }; await post(`/w/hello?${K}&w=${id}`, JSON.stringify({ gpu: E.gpu, catalog: Stage.catalog }), J);
  let have = null; for (;;) { let job; try { const r = await fetch(`/w/next?${K}&w=${id}`); if (r.status === 204) continue; if (!r.ok) throw 0; job = await r.json(); } catch { await new Promise((r) => setTimeout(r, 700)); continue; } if (job.quit) break;
    try { if (have !== job.rev + size) { const d = await (await fetch(`/w/project?${K}&rev=${job.rev}`)).json(); Quality.shadow = job.shadow || 1024; await Stage.load(d.project, d.timing, job); have = job.rev + size; }
      let warn = []; const pend = []; for (let i = 0; i < job.times.length; i++) { warn = Stage.draw(job.times[i]); const b = await Stage.blob(job.q || .94, job.w || 0); pend.push(post(`/w/frame?${K}&job=${job.id}&i=${i}`, b)); if (pend.length > 5) await pend.shift(); } await Promise.all(pend); await post(`/w/done?${K}&job=${job.id}`, JSON.stringify({ warn }), J); }
    catch (e) { await post(`/w/done?${K}&job=${job.id}`, JSON.stringify({ error: String(e && e.stack || e) }), J); have = null; } }
}
document.documentElement.dataset.ready = '1';
