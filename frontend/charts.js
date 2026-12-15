/* Small SVG chart kit. Every value drawn comes from models/*.json or the Python reply. */
(() => {
const nf = new Intl.NumberFormat("en-IN");
const num = n => nf.format(Math.round(n));
const inr = n => "₹" + num(n);
const lakh = n => n >= 1e7 ? "₹" + (n / 1e7).toFixed(2) + " crore" : "₹" + (n / 1e5).toFixed(n >= 1e6 ? 1 : 2) + " lakh";
const L = n => "₹" + +(n / 1e5).toFixed(1) + "L";
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const HOT = "#FF5A1F", INK = "#F4EFE6", DIM = "#6f675d", LIME = "#C8F031";

const tip = document.getElementById("tip");
const show = (html, x, y) => { tip.innerHTML = html; tip.classList.add("on");
  const r = tip.getBoundingClientRect();
  tip.style.transform = `translate(${Math.max(8, Math.min(innerWidth - r.width - 8, x + 14))}px,${Math.max(8, y - r.height - 14)}px)`; };
const hide = () => tip.classList.remove("on");
function wire(svg) {
  svg.querySelectorAll("[data-tip]").forEach(el => {
    el.addEventListener("pointermove", e => show(el.dataset.tip, e.clientX, e.clientY));
    el.addEventListener("pointerdown", e => show(el.dataset.tip, e.clientX, e.clientY));
    el.addEventListener("pointerleave", hide); el.addEventListener("blur", hide);
    el.addEventListener("focus", () => { const r = el.getBoundingClientRect(); show(el.dataset.tip, r.x + r.width / 2, r.y + 20); });
  });
}
(document.getElementById("scrollRoot") || window).addEventListener("scroll", hide, { passive: true });

const ticks = (max, n = 4) => { const safe = Math.max(1, max || 1), raw = safe / n, p = 10 ** Math.floor(Math.log10(raw));
  const s = [1, 2, 2.5, 5, 10].find(k => k * p >= raw) * p, out = []; for (let v = 0; v < safe + s * .999; v += s) out.push(+v.toFixed(6)); return out; };
const dims = (el, ratio = .56, min = 300) => { const W = Math.max(280, el.clientWidth); return [W, Math.max(min, Math.min(560, W * ratio))]; };
const put = (el, W, H, label, body) => { el.innerHTML = `<svg class="c" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">${body}</svg>`; wire(el.firstChild); };
const ygrid = (t, y, l, r, f) => t.map(v => `<line class="${v ? "grid" : "axis"}" x1="${l}" x2="${r}" y1="${y(v)}" y2="${y(v)}"/><text x="${l - 9}" y="${y(v) + 4}" text-anchor="end">${f(v)}</text>`).join("");
const anim = matchMedia("(prefers-reduced-motion:reduce)").matches ? 0 : 1;

/* columns: rows [{x, y, hot, tip, lo, hi}] */
function columns(el, rows, { label, fmt, xTitle, values }) {
  const [W, H] = dims(el), l = 54, r = W - 4, t = 22, b = H - 48;
  const tk = ticks(Math.max(...rows.map(d => d.hi || d.y))), max = tk.at(-1), y = v => b - (b - t) * v / max, bw = (r - l) / rows.length;
  const every = Math.ceil(44 / bw);
  put(el, W, H, label, ygrid(tk, y, l, r, fmt) + rows.map((d, i) => { const x = l + i * bw, w = Math.min(bw * .74, 86), cx = x + bw / 2;
    return `<rect class="b" x="${cx - w / 2}" width="${w}" y="${y(d.y)}" height="${b - y(d.y)}" fill="${d.hot ? HOT : DIM}"/>`
      + (d.lo ? `<line x1="${cx}" x2="${cx}" y1="${y(d.lo)}" y2="${y(d.hi)}" stroke="${INK}" stroke-width="2"/><line x1="${cx - 7}" x2="${cx + 7}" y1="${y(d.hi)}" y2="${y(d.hi)}" stroke="${INK}" stroke-width="2"/><line x1="${cx - 7}" x2="${cx + 7}" y1="${y(d.lo)}" y2="${y(d.lo)}" stroke="#080808" stroke-width="2"/>` : "")
      + (values && bw > 46 ? `<text class="v" x="${cx}" y="${y(d.y) + 20}" text-anchor="middle" style="${d.hot ? "fill:#080808" : ""}">${values(d)}</text>` : "")
      + ((rows.length - 1 - i) % every ? "" : `<text x="${cx}" y="${b + 20}" text-anchor="middle">${d.x}</text>`)
      + `<rect class="hit" tabindex="0" x="${x}" width="${bw}" y="${t}" height="${b - t}" data-tip="${esc(d.tip)}"/>`; }).join("")
    + `<text x="${(l + r) / 2}" y="${H - 6}" text-anchor="middle">${xTitle}</text>`);
}

/* lines: series [{name, color, pts:[[x,y,lo,hi,tip]]}] */
function lines(el, series, { label, fmt, xTitle, xfmt = v => v, area, mark }) {
  const [W, H] = dims(el), l = 54, r = W - 20, t = 22, b = H - 48, all = series.flatMap(s => s.pts);
  const tk = ticks(Math.max(...all.map(p => p[3] || p[1]))), max = tk.at(-1), xs = all.map(p => p[0]), x0 = Math.min(...xs), x1 = Math.max(...xs);
  const y = v => b - (b - t) * v / max, x = v => l + 12 + (r - l - 24) * (x1 > x0 ? (v - x0) / (x1 - x0) : .5);
  const path = pts => pts.map((p, i) => (i ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1)).join("");
  let body = ygrid(tk, y, l, r, fmt);
  const step = Math.ceil((x1 - x0) / Math.max(3, Math.floor((r - l) / 62))) || 1;
  for (let v = x0; v <= x1; v += step) body += `<text x="${x(v)}" y="${b + 20}" text-anchor="middle">${xfmt(v)}</text>`;
  series.forEach(s => { const P = s.pts;
    if (s.band) body += `<path fill="${s.color}" opacity=".2" d="${P.map((p, i) => (i ? "L" : "M") + x(p[0]) + " " + y(p[3])).join("")}${[...P].reverse().map(p => "L" + x(p[0]) + " " + y(p[2])).join("")}Z"/>`;
    if (area) body += `<path fill="${s.color}" opacity=".22" d="${path(P)}L${x(P.at(-1)[0])} ${b}L${x(P[0][0])} ${b}Z"/>`;
    body += `<path class="ln" pathLength="1" d="${path(P)}" fill="none" stroke="${s.color}" stroke-width="${s.thin ? 2 : 4}" stroke-linejoin="round"/>`;
    if (!s.thin) body += P.map(p => `<circle cx="${x(p[0])}" cy="${y(p[1])}" r="${mark === p[0] ? 9 : 4}" fill="${mark === p[0] ? LIME : s.color}"/>`).join("");
  });
  const m = series[0].pts, w = (r - l) / m.length;
  body += m.map(p => `<rect class="hit" tabindex="0" x="${x(p[0]) - w / 2}" width="${w}" y="${t}" height="${b - t}" data-tip="${esc(p[4])}"/>`).join("");
  put(el, W, H, label, body + `<text x="${(l + r) / 2}" y="${H - 6}" text-anchor="middle">${xTitle}</text>`);
}

/* horizontal bars with a reference line */
function hbars(el, rows, { label, ref, refLabel }) {
  const W = Math.max(280, el.clientWidth), rh = 31, t = 34, H = t + rows.length * rh + 8, l = W < 520 ? 112 : 136, r = W - 46, max = Math.max(...rows.map(d => d.v)), x = v => l + (r - l) * v / max;
  put(el, W, H, label, rows.map((d, i) => { const y = t + i * rh;
    return `<text class="v" x="${l - 12}" y="${y + 20}" text-anchor="end">${esc(d.name)}</text><rect class="b" x="${l}" y="${y + 5}" height="21" width="${x(d.v) - l}" fill="${d.v >= ref ? HOT : DIM}"/><text class="v" x="${x(d.v) + (d.v < ref && d.v > ref * .5 ? -8 : 8)}" y="${y + 20}" text-anchor="${d.v < ref && d.v > ref * .5 ? "end" : "start"}">${d.v}</text><rect class="hit" tabindex="0" x="0" y="${y}" width="${W}" height="${rh}" data-tip="${esc(d.tip)}"/>`; }).join("")
    + `<line x1="${x(ref)}" x2="${x(ref)}" y1="${t - 8}" y2="${H - 8}" stroke="${INK}" stroke-width="2" stroke-dasharray="3 4"/><text class="v" x="${x(ref)}" y="${t - 16}" text-anchor="middle">${refLabel}</text>`);
}

/* scatter: pts [[x,y,tip]] */
function scatter(el, pts, { label, xfmt, fmt, xTitle, yTitle, you, diag }) {
  const [W, H] = dims(el, .62, 330), l = 58, r = W - 12, t = 30, b = H - 48, A = you ? [...pts, you] : pts;
  let xt = ticks(Math.max(...A.map(p => p[0])) || 1), yt = ticks(Math.max(...A.map(p => p[1]))); if (diag) xt = yt = xt.at(-1) > yt.at(-1) ? xt : yt;
  if (W < 480) xt = xt.filter((_, i) => i % 2 === 0 || i === xt.length - 1 && xt.length % 2);
  const X = Math.max(...xt, diag ? yt.at(-1) : Math.max(...A.map(p => p[0]))), Y = yt.at(-1), x = v => l + (r - l) * v / X, y = v => b - (b - t) * v / Y;
  put(el, W, H, label, ygrid(yt, y, l, r, fmt) + xt.map(v => `<text x="${x(v)}" y="${b + 20}" text-anchor="middle">${xfmt(v)}</text>`).join("")
    + (diag ? `<line x1="${x(0)}" y1="${y(0)}" x2="${x(Math.min(X, Y))}" y2="${y(Math.min(X, Y))}" stroke="${INK}" stroke-width="2" stroke-dasharray="3 5"/>` : "")
    + pts.map(p => `<circle cx="${x(p[0])}" cy="${y(p[1])}" r="${diag ? 3.5 : 5.5}" fill="${diag ? HOT : "#8f887e"}" opacity=".7" data-tip="${esc(p[2])}"/>`).join("")
    + (you ? `<circle cx="${x(you[0])}" cy="${y(you[1])}" r="11" fill="${LIME}" stroke="#080808" stroke-width="3" data-tip="${esc(you[2])}"/><text class="v" x="${x(you[0]) + (x(you[0]) > W * .75 ? -18 : 18)}" y="${y(you[1]) + 5}" text-anchor="${x(you[0]) > W * .75 ? "end" : "start"}" style="fill:${LIME};paint-order:stroke;stroke:#080808;stroke-width:5px">Your car</text>` : "")
    + `<text x="${(l + r) / 2}" y="${H - 6}" text-anchor="middle">${xTitle}</text><text x="0" y="12">${yTitle}</text>`);
}

const table = (head, rows) => `<details class="tabl"><summary>Show as table</summary><div><table><thead><tr>${head.map(h => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div></details>`;
window.Charts = { num, inr, lakh, L, esc, columns, lines, hbars, scatter, table, HOT, INK, DIM, LIME, anim };
})();
