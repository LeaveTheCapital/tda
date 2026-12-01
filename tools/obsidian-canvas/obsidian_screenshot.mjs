#!/usr/bin/env node
// Screenshot a canvas in a real (throwaway) Obsidian at "zoom to fit" and list
// overlaps measured from Obsidian's own DOM. See README.md for the setup.
//
//   node obsidian_screenshot.mjs "TDA Midi.canvas" out.png 938x661 [--cards] [--port 9333]
//
// The canvas path is relative to the throwaway vault Obsidian has open.
// --cards also opens every card at 100% and reports text that overflows it.
// Exit status 1 if anything overlaps or overflows.
import fs from 'fs';

const args = process.argv.slice(2);
const flag = name => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, name === '--cards' ? 1 : 2).slice(1)[0] ?? true; };
const cardsMode = flag('--cards'), port = flag('--port') || 9333;
const [file, out, size = '938x661'] = args;
const [W, H] = size.split('x').map(Number);

const page = (await (await fetch(`http://localhost:${port}/json`)).json()).find(t => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const pending = {};
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && pending[d.id]) { pending[d.id](d); delete pending[d.id]; } };
const send = (method, params = {}) => new Promise(r => { const i = ++id; pending[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async expression => {
  const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails));
  return r.result.result.value;
};

await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
const report = await ev(`(async () => {
  const sleep = t => new Promise(r => setTimeout(r, t));
  app.workspace.leftSplit?.collapse(); app.workspace.rightSplit?.collapse();
  const leaf = app.workspace.getLeaf(false);
  await leaf.openFile(app.vault.getAbstractFileByPath(${JSON.stringify(file)}));
  await sleep(800);
  const c = leaf.view.canvas, overflow = [];
  if (${!!cardsMode}) for (const n of c.nodes.values()) {
    if (n.getData().type === 'group') continue;
    c.zoomToBbox(n.getBBox()); c.tZoom = 0; c.markViewportChanged(); await sleep(600);
    const el = n.nodeEl.querySelector('.markdown-preview-view');
    if (el && (el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1)) overflow.push(n.id);
  }
  c.zoomToFit(); await sleep(1500);
  const R = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
  const items = [];
  document.querySelectorAll('.canvas-path-label').forEach(e => items.push({ k: 'label', t: e.textContent, r: R(e) }));
  document.querySelectorAll('.canvas-group-label').forEach(e => items.push({ k: 'title', t: e.textContent, r: R(e), clipped: e.scrollWidth > e.clientWidth + 1 }));
  for (const n of c.nodes.values()) if (n.getData().type !== 'group') items.push({ k: 'card', t: n.id, r: R(n.nodeEl) });
  return { scale: c.scale, hidden: c.wrapperEl.classList.contains('mod-zoomed-out'), items, overflow };
})()`);
const shot = await send('Page.captureScreenshot', { format: 'png' });
fs.writeFileSync(out, Buffer.from(shot.result.data, 'base64'));
ws.close();

const hit = (a, b, gap) => !(a[2] + gap <= b[0] || b[2] + gap <= a[0] || a[3] + gap <= b[1] || b[3] + gap <= a[1]);
const of = k => report.items.filter(i => i.k === k);
const [labels, titles, cards] = ['label', 'title', 'card'].map(of);
const name = l => JSON.stringify(l.t.replace(/\n/g, ' '));
const problems = report.overflow.map(c => `card text overflows at 100%: ${c}`);
for (const t of titles) if (t.clipped) problems.push(`group title clipped: ${t.t}`);
labels.forEach((l, i) => {
  for (const c of cards) if (hit(l.r, c.r, 2)) problems.push(`label ${name(l)} on card ${c.t}`);
  for (const t of titles) if (hit(l.r, t.r, 2)) problems.push(`label ${name(l)} on group title ${t.t}`);
  for (const m of labels.slice(i + 1)) if (hit(l.r, m.r, 2)) problems.push(`labels ${name(l)} / ${name(m)}`);
});
for (const t of titles) for (const c of cards) if (hit(t.r, c.r, 2)) problems.push(`group title ${t.t} on card ${c.t}`);
cards.forEach((a, i) => { for (const b of cards.slice(i + 1)) if (hit(a.r, b.r, 0)) problems.push(`cards ${a.t} / ${b.t}`); });
console.log(`${size}: fit scale ${report.scale.toFixed(3)}${report.hidden ? ' (Obsidian hides card text at this zoom)' : ''} -> ${out}`);
console.log(problems.length ? problems.map(p => '  ' + p).join('\n') : '  no overlaps');
process.exit(problems.length ? 1 : 0);
