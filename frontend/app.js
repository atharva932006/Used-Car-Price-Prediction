(() => {
const C = window.Charts, { num, inr, lakh, L, esc } = C, $ = id => document.getElementById(id);
const post = (type, o = {}) => parent.postMessage({ isStreamlitMessage: true, type, ...o }, "*");
const OWNERS = ["First", "Second", "Third", "Fourth+"];
const FEATURE = { car: "Car model", age: "Age", brand: "Brand", transmission: "Gearbox", km_driven: "Kilometres", fuel: "Fuel", previous_owners: "Owners" };
const scroller = $("scrollRoot") || document.documentElement;
let M, K, started = false, pending = null, timer, redraw = [];
const car = { brand: null, model: null, year: 2020, km: 50000, fuel: null, gear: null, owners: null };

/* ---------- Streamlit bridge ---------- */
addEventListener("message", e => {
  if (e.source !== parent || !e.data || e.data.type !== "streamlit:render") return;
  const { page, reply } = e.data.args;
  if (!started && page) { started = true; M = page.metrics; K = page.market; boot(); }
  if (pending && reply && reply.id === pending) finish(reply);
});
post("streamlit:componentReady", { apiVersion: 1 });
const syncHeight = () => post("streamlit:setFrameHeight", { height: innerHeight || 800 });
syncHeight();
addEventListener("resize", syncHeight);

/* ---------- form ---------- */
const radios = (box, name, opts, cur, pick) => {
  box.innerHTML = opts.map(([v, t], i) => `<label><input type="radio" name="${name}" value="${esc(v)}" ${String(v) === String(cur) ? "checked" : ""}><span>${esc(t)}</span></label>`).join("");
  box.onchange = e => pick(e.target.value);
};
const info = () => car.model && M.form[car.brand][car.model];
const clearErr = f => { const e = $("e-" + f); if (e) e.textContent = ""; };
const fill = r => r.style.setProperty("--f", (r.value - r.min) / (r.max - r.min || 1) * 100 + "%");

function setBrand(b) { car.brand = b; car.model = null; car.fuel = car.gear = null; clearErr("brand");
  radios($("models"), "model", Object.keys(M.form[b]).sort((x, y) => M.form[b][y].n - M.form[b][x].n).map(m => [m, m]), null, setModel);
  $("fuels").innerHTML = $("gears").innerHTML = `<p class="hint">Choose a model first.</p>`; $("yearHint").textContent = "Choose a model to see its years."; plate(); }
function setModel(m) { car.model = m; clearErr("model"); const i = info(), y = $("year");
  y.min = i.years[0]; y.max = Math.min(i.years[1], M.reference_year); car.year = Math.max(+y.min, Math.min(+y.max, car.year)); y.value = car.year; setYear();
  $("yearHint").textContent = `${num(i.n)} ${m} listings, built ${i.years[0]} to ${i.years[1]}.`;
  if (!i.fuels.includes(car.fuel)) car.fuel = i.fuels.length === 1 ? i.fuels[0] : null;
  if (!i.gears.includes(car.gear)) car.gear = i.gears.length === 1 ? i.gears[0] : null;
  radios($("fuels"), "fuel", i.fuels.map(f => [f, f]), car.fuel, v => { car.fuel = v; clearErr("fuel"); plate(); });
  radios($("gears"), "gear", i.gears.map(f => [f, f]), car.gear, v => { car.gear = v; clearErr("gear"); plate(); });
  clearErr("fuel"); clearErr("gear"); plate(); }
function setYear() { car.year = +$("year").value; $("yearOut").textContent = car.year; fill($("year")); clearErr("year"); }
function setKm(v, from) { car.km = v; clearErr("km"); if (from !== "text") $("km").value = v == null ? "" : num(v); if (from !== "range") $("kmRange").value = Math.min(200000, v || 0); fill($("kmRange")); plate(); }
function plate() {
  $("plateName").textContent = car.model || car.brand || "YOUR CAR";
  const s = [["Year", car.model && car.year], ["Fuel", car.fuel], ["Gearbox", car.gear], ["Driven", car.model && car.km != null && num(car.km) + " km"], ["Owner", car.owners != null && OWNERS[car.owners]]].filter(x => x[1]);
  $("plateSpecs").innerHTML = s.map(([k, v]) => `<div class="${k === "Owner" ? "own" : ""}"><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("");
  const on = [true, car.model, car.fuel, car.gear, car.owners != null], left = on.filter(x => !x).length;
  [...$("lights").children].forEach((im, i) => im.classList.toggle("lit", !!on[i]));
  $("stageNote").textContent = left ? `Each answer switches on a studio light. ${left} to go. The car shown is a concept, not your model.` : "All lights on. Ready when you are. The car shown is a concept, not your model.";
}
function check() { const e = {};
  if (!car.brand) e.brand = "Choose a brand."; else if (!car.model) e.model = "Choose a model.";
  else { if (!car.fuel) e.fuel = "Choose a fuel type."; if (!car.gear) e.gear = "Choose a gearbox."; }
  if (!(car.km >= 100 && car.km <= 400000)) e.km = "Enter kilometres between 100 and 4,00,000.";
  if (car.owners == null) e.owners = "Choose which owner you are."; return e; }
function errors(e) { ["brand", "model", "year", "fuel", "gear", "km", "owners", "form"].forEach(f => $("e-" + f).textContent = e[f] || "");
  const first = document.querySelector(Object.keys(e).map(f => `[data-field=${f}]`).join(",") || "x"); if (first) { first.scrollIntoView({ block: "center" }); first.querySelector("input")?.focus({ preventScroll: true }); } }
const busy = b => { $("go").setAttribute("aria-busy", b); $("go").firstElementChild.textContent = b ? "VALUING YOUR CAR" : "PREDICT MY CAR VALUE"; $("value").classList.toggle("busy", b); };
function submit(ev) { ev.preventDefault(); if (pending) return; const e = check(); errors(e); if (Object.keys(e).length) return;
  pending = Date.now() + "-" + Math.random().toString(36).slice(2); busy(true);
  post("streamlit:setComponentValue", { value: { id: pending, car }, dataType: "json" });
  clearTimeout(timer); timer = setTimeout(() => { pending = null; busy(false); $("e-form").textContent = "No answer from the server. Check your connection, then try again."; }, 45000); }
function finish(r) { clearTimeout(timer); pending = null; busy(false); if (r.errors) return errors(r.errors); result(r.valuation); }

/* ---------- result ---------- */
function count(el, to) { const t0 = performance.now(), d = C.anim ? 1500 : 0; const f = t => { const k = d ? Math.min(1, (t - t0) / d) : 1, e = 1 - (1 - k) ** 4; el.textContent = inr(Math.round(to * e / 1000) * 1000); if (k < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); }
function result(v) { const c = v.car, s = $("result"), name = `${c.brand} ${c.model}`; s.hidden = false;
  const move = w => Math.abs(w.delta) < v.price * .04 ? `<td class="flat">Little change</td>` : `<td class="${w.delta > 0 ? "up" : "down"}">${w.delta > 0 ? "+" : "−"}${inr(Math.abs(w.delta))}</td>`;
  s.innerHTML = `<div class="reveal"><img src="img/close.webp" alt=""><div><h2 class="r-car" id="h-result">${esc(name)}</h2><ul class="r-specs"><li>${c.year}, ${c.fuel.toLowerCase() === "cng" ? "CNG" : c.fuel.toLowerCase()}, ${c.gear.toLowerCase()}</li><li>${num(c.km)} km, ${v.owner_label.toLowerCase()}</li></ul></div>
   <div><p class="price" style="--n:${inr(v.price).length}"><small>Estimated asking price</small><span id="price" aria-hidden="true">₹0</span></p><p class="sr" style="position:absolute;clip-path:inset(50%)">${inr(v.price)}</p>
   <div class="range"><div class="range-bar"><i style="left:${(v.price - v.low) / (v.high - v.low) * 100}%"></i></div><div class="range-ends"><span>${inr(v.low)}</span><span>${inr(v.high)}</span></div>
   <p>Indicative range. On ${num(M.dataset.test_rows)} cars the model had never seen, ${Math.round(M.range.measured_test_coverage_pct)}% were listed inside a range set this way, so about one in five falls outside. ${v.notes.map(esc).join(" ")}</p></div></div></div>
   <div class="fit"><div>Priced by<b>${esc(v.model_name)}</b></div><div>Typical miss<b>${v.error.median_pct_error}%</b></div><div>Average error (MAE)<b>${inr(v.error.mae)}</b></div><div>RMSE<b>${inr(v.error.rmse)}</b></div><div>R² on unseen cars<b>${v.error.r2.toFixed(3)}</b></div><button class="ghost" id="edit" type="button">CHANGE DETAILS</button></div>
   <div class="r-grid"><div><h3>WHAT WOULD MOVE IT</h3><p>The same model, run again with one thing changed. Listings are uneven, so read these as direction, not exact rupees.</p><table class="moves"><tbody>${v.what_if.map(w => `<tr><th scope="row">${esc(w.label)}</th>${move(w)}</tr>`).join("")}</tbody></table></div>
   <div><h3>REAL LISTINGS NEAR YOURS</h3><p>${v.nearby.n ? `${num(v.nearby.n)} ${esc(c.model)} listings within a year of ${c.year}, ${v.nearby.label}. The middle one asked ${lakh(v.nearby.median)}.${v.nearby.points.length < v.nearby.n ? ` Showing the ${v.nearby.points.length} closest in kilometres.` : ""}` : `No ${esc(c.model)} listing from around ${c.year}.`}</p><div id="near" style="margin-top:26px"></div></div></div>
   <div class="r-grid" style="padding-top:0;display:block"><h3>THE SAME CAR, OTHER YEARS</h3><p>Estimated price of this ${esc(c.model)} if only the year of manufacture changed.</p><div id="years" style="margin-top:26px"></div></div>`;
  const draw = () => { if (v.nearby.n) C.scatter($("near"), v.nearby.points.map(p => [p[0], p[1], `<b>${inr(p[1])}</b>${p[2]}, ${num(p[0])} km`]), { label: "Asking price against kilometres for similar listings", xfmt: n => num(n / 1000) + "k", fmt: L, xTitle: "Kilometres driven", yTitle: "Asking price", you: [c.km, v.price, `<b>${inr(v.price)}</b>Your car, estimated`] });
    C.lines($("years"), [{ color: C.HOT, pts: v.by_year.map(([y, p]) => [y, p, 0, 0, `<b>${inr(p)}</b>If built in ${y}`]) }], { label: "Estimated price by year of manufacture", fmt: L, xTitle: "Year of manufacture", mark: c.year }); };
  redraw = redraw.filter(f => !f.res); draw.res = 1; redraw.push(draw); draw();
  $("edit").onclick = () => $("form").scrollIntoView();
  s.scrollIntoView(); s.focus({ preventScroll: true }); count($("price"), v.price);
}

/* ---------- market ---------- */
const copy = (k, h, p, extra = "") => `<div class="story-copy"><p class="kicker">${k}</p><h3>${h}</h3>${p.map(t => `<p>${t}</p>`).join("")}${extra}</div>`;
const q = d => `<b>${lakh(d.median)} middle price</b>Half ask ${L(d.p25)} to ${L(d.p75)}<br>${num(d.n)} listings`;
// Draw now so the page height never shifts under a scrolling link; animate when first seen.
const later = (el, f) => { f(); redraw.push(f);
  new IntersectionObserver((es, o) => { if (es.some(e => e.isIntersecting)) { o.disconnect(); grow(el); } }, { root: $("scrollRoot"), rootMargin: "0px 0px -12% 0px" }).observe(el); };
function grow(el) { if (!C.anim) return;
  el.querySelectorAll("path.ln").forEach(p => p.animate([{ strokeDasharray: "1", strokeDashoffset: 1 }, { strokeDasharray: "1", strokeDashoffset: 0 }], { duration: 1300, easing: "cubic-bezier(.3,0,.2,1)" }));
  el.querySelectorAll("rect.b").forEach((r, i) => { const wide = +r.getAttribute("width") > +r.getAttribute("height") && el.dataset.h; r.style.transformBox = "fill-box"; r.style.transformOrigin = wide || el.dataset.h ? "left" : "bottom"; r.animate([{ transform: el.dataset.h ? "scaleX(0)" : "scaleY(0)" }, { transform: "none" }], { duration: 700, delay: i * 22, fill: "backwards", easing: "cubic-bezier(.2,.8,.2,1)" }); }); }
const Q4 = ["25th percentile", "Median", "75th percentile", "Listings"], qr = d => [inr(d.p25), inr(d.median), inr(d.p75), num(d.n)];

function market() {
  const o = K.overview, D = M.dataset;
  $("marketIntro").textContent = `${num(o.listings)} real listings from CarDekho, Cars24 and Spinny, collected in 2025 and 2026. Every price here is what a seller asked, not what a buyer paid.`;
  $("heroFact").textContent = `Priced against ${num(o.listings)} real listings from 2025 and 2026.`;
  const set = (id, c, cap, body = "") => { const el = $(id); el.innerHTML = c + `<figure><figcaption>${cap}</figcaption><div class="plot" style="min-height:300px"></div>${body}</figure>`; return el.querySelector(".plot"); };

  let p = set("m-overview", copy("MARKET OVERVIEW", `THE MIDDLE CAR IS ${o.median_age} YEARS OLD AND ASKS ${lakh(o.median_price).toUpperCase()}`, [`It has covered ${num(o.median_km)} km. The data holds ${o.brands} brands and ${o.cars} different cars.`, `${num(o.post_2020)} of them were built after 2020, years the first version of AutoValue had never seen.`]), "Listings by year of manufacture, after 2020 in orange", C.table(["Year", "Listings", "Median price"], o.by_year.map(d => [d.year, num(d.n), inr(d.median)])));
  later(p, () => C.columns(p, o.by_year.map(d => ({ x: d.year, y: d.n, hot: d.year > 2020, tip: `<b>${d.year}: ${num(d.n)} listings</b>Middle price ${lakh(d.median)}` })), { label: "Number of listings by year of manufacture", fmt: num, xTitle: "Year of manufacture" }));

  const B = K.brand_index, top = B[0], low = B.at(-1), toy = B.find(b => b.brand === "Toyota");
  let p2 = set("m-brand", copy("BRAND VALUE INDEX", toy ? `A USED TOYOTA ASKS ${(toy.index / 100).toFixed(1)} TIMES THE MARKET` : `${esc(top.brand.toUpperCase())} LEADS`, [`Index 100 is the middle price of every car aged 3 to 7 years, ${lakh(K.brand_index_base)}. ${top.brand} sits at ${top.index}, ${low.brand} at ${low.index}.`, "This compares asking prices, not how well a brand holds its value. Brands that sell bigger cars score higher."]), "Middle asking price, cars 3 to 7 years old, market = 100", C.table(["Brand", "Index", ...Q4], B.map(d => [d.brand, d.index, ...qr(d)])));
  p2.dataset.h = 1; later(p2, () => C.hbars(p2, B.map(d => ({ name: d.brand, v: d.index, tip: q(d) })), { label: "Brand value index", ref: 100, refLabel: "Market" }));

  const A = K.age["All brands"], at = a => A.find(d => d.age === a), drop = at(1) && at(5) && at(10);
  let sel = "All brands", p3 = set("m-age", copy("AGE VS RESALE VALUE", drop ? `TEN YEARS OLD ASKS ${Math.round(at(10).median / at(1).median * 100)}% OF A ONE-YEAR-OLD` : "PRICE FALLS WITH AGE", [drop ? `The middle asking price goes from ${lakh(at(1).median)} at one year to ${lakh(at(5).median)} at five and ${lakh(at(10).median)} at ten.` : "", "These are different cars at each age, so part of the gap is newer cars being bigger and dearer."], `<label class="label" for="ageBrand">Brand</label><select id="ageBrand">${Object.keys(K.age).map(b => `<option>${esc(b)}</option>`).join("")}</select>`), `<span id="ageCap"></span>`, `<div id="ageTable"></div>`);
  const age = () => { const s = K.age[sel], pts = d => d.map(r => [r.age, r.median, r.p25, r.p75, `<b>${r.age} ${r.age === 1 ? "year" : "years"} old</b>${q(r).replace(/<\/?b>/g, " ")}`]);
    $("ageCap").textContent = `Middle asking price by age, ${sel}. Shaded: the middle half of listings${sel === "All brands" ? "." : ". Grey line: all brands."}`;
    $("ageTable").innerHTML = C.table(["Age", ...Q4], s.map(d => [d.age, ...qr(d)]));
    C.lines(p3, [{ color: C.HOT, band: 1, pts: pts(s) }, ...(sel === "All brands" ? [] : [{ color: "#8f887e", thin: 1, pts: pts(A) }])], { label: "Median price by age for " + sel, fmt: L, xTitle: "Age of car in years" }); };
  $("ageBrand").onchange = e => { sel = e.target.value; age(); grow(p3); }; later(p3, age);

  const km = K.mileage, g = Object.keys(km), same = km[g[2]], f = same.find(d => d.band.startsWith("20")), h = same.find(d => d.band === "1–1.5L");
  let kg = g[0], p4 = set("m-km", copy("MILEAGE IMPACT", "KILOMETRES MATTER LESS THAN YOU THINK", [`Across all cars, price drops steadily with distance. But high-kilometre cars are also older.`, f && h ? `Hold age at 5 to 7 years and the slope goes flat: ${lakh(f.median)} at 20–40k km, ${lakh(h.median)} at 1–1.5 lakh km. Cars that cover big distances are often larger diesels, which hides some of the wear.` : ""], `<div class="seg" id="kmAge" role="radiogroup" aria-label="Age group"></div>`), `<span id="kmCap"></span>`, `<div id="kmTable"></div>`);
  const kmd = () => { $("kmCap").textContent = `Middle asking price by kilometres, ${kg.toLowerCase()}. Lines: the middle half of listings.`; $("kmTable").innerHTML = C.table(["Kilometres", ...Q4], km[kg].map(d => [d.band, ...qr(d)]));
    C.columns(p4, km[kg].map(d => ({ x: d.band, y: d.median, lo: d.p25, hi: d.p75, hot: 1, tip: q(d) })), { label: "Median price by kilometres, " + kg, fmt: L, xTitle: "Kilometres driven" }); };
  radios($("kmAge"), "kmAge", g.map(x => [x, x]), kg, v => { kg = v; kmd(); grow(p4); }); later(p4, kmd);

  const F = K.fuel, pe = F.find(d => d.fuel === "Petrol"), di = F.find(d => d.fuel === "Diesel"), ev = F.find(d => d.fuel === "Electric");
  let p5 = set("m-fuel", copy("FUEL TYPE ANALYSIS", di.median > pe.median ? "DIESEL ASKS MORE, EVEN WITH MORE ROAD BEHIND IT" : "PETROL ASKS MORE THAN DIESEL", [`The middle diesel has covered ${num(di.median_km)} km against ${num(pe.median_km)} for petrol, and asks ${lakh(di.median)} against ${lakh(pe.median)}. Bigger cars tend to be diesel.`, ev ? `Petrol makes up ${pe.share}% of listings, diesel ${di.share}% and electric only ${ev.share}%. Electric’s ${lakh(ev.median)} middle price reflects cars around ${ev.median_age} years old.` : ""]), "Middle asking price by fuel. Lines: the middle half of listings.", C.table(["Fuel", "Share", "Median age", "Median km", ...Q4], F.map(d => [d.fuel, d.share + "%", d.median_age, num(d.median_km), ...qr(d)])));
  later(p5, () => C.columns(p5, F.map(d => ({ x: d.fuel, y: d.median, lo: d.p25, hi: d.p75, hot: 1, tip: q(d) + `<br>${d.share}% of listings. Middle age ${d.median_age} years, ${num(d.median_km)} km` })), { label: "Median price by fuel type", fmt: L, xTitle: "Fuel type" }));

  const T = K.transmission, a0 = T.by_year[0], a1 = T.by_year.at(-1), pp = T.price_3_to_7_years;
  let p6 = set("m-gear", copy("TRANSMISSION TRENDS", `AUTOMATICS WENT FROM ${Math.round(a0.automatic)}% TO ${Math.round(a1.automatic)}%`, [`That is the share of listed cars with an automatic gearbox, for cars built in ${a0.year} and ${a1.year}.`, `Among 3 to 7 year olds, the middle automatic asks ${lakh(pp.Automatic.median)} and the middle manual ${lakh(pp.Manual.median)}. Automatics are more common on dearer cars.`]), "Share of listings that are automatic, by year of manufacture", C.table(["Year", "Automatic", "Listings"], T.by_year.map(d => [d.year, d.automatic + "%", num(d.n)])));
  later(p6, () => C.lines(p6, [{ color: C.HOT, pts: T.by_year.map(d => [d.year, d.automatic, 0, 0, `<b>${d.automatic}% automatic</b>Built ${d.year}, ${num(d.n)} listings`]) }], { label: "Share of automatic cars by year", fmt: v => v + "%", xTitle: "Year of manufacture", area: 1 }));
}

/* ---------- about ---------- */
function about() {
  const D = M.dataset, w = M.models.find(m => m.model === M.selected), R = M.models;
  $("aboutIntro").textContent = `Each model learned from the same ${num(D.train_rows)} cars. We picked the winner by testing on parts of that data held back in turn, then scored all three once on ${num(D.test_rows)} cars none had seen.`;
  const lo = Math.floor(Math.min(...R.flatMap(m => m.cv_folds_r2)) * 50) / 50, hi = Math.ceil(Math.max(...R.flatMap(m => m.cv_folds_r2)) * 50) / 50, x = v => 6 + 208 * (v - lo) / (hi - lo);
  const strip = m => `<svg class="c" viewBox="0 0 220 44" role="img" aria-label="Five cross-validation scores: ${m.cv_folds_r2.join(", ")}"><line class="axis" x1="6" x2="214" y1="16" y2="16"/>${m.cv_folds_r2.map(v => `<circle cx="${x(v)}" cy="16" r="6" fill="${m === w ? C.LIME : "#8f887e"}" opacity=".85"/>`).join("")}<text x="6" y="40">${lo.toFixed(2)}</text><text x="214" y="40" text-anchor="end">${hi.toFixed(2)}</text></svg>`;
  $("models-table").innerHTML = `<table class="mt"><thead><tr><th scope="col">Model</th><th scope="col">MAE</th><th scope="col">RMSE</th><th scope="col">R²</th><th scope="col">Cross-validated R², average and 5 rounds</th></tr></thead><tbody>${R.map(m => `<tr class="${m === w ? "win" : ""}"><th scope="row">${m.model.toUpperCase()}${m === w ? "<small>Selected: best cross-validated score</small>" : ""}</th><td data-l="MAE">${inr(m.mae)}</td><td data-l="RMSE">${inr(m.rmse)}</td><td data-l="R²">${m.r2.toFixed(3)}</td><td class="cv" data-l="Cross-validated R², average and 5 rounds">${m.cv_r2.toFixed(3)}${strip(m)}</td></tr>`).join("")}</tbody></table>`;
  const I = M.importance, mx = I[0].r2_drop, d = $("drivers");
  d.innerHTML = `<h3>${I[0].feature === "car" && I[1].feature === "age" ? "WHICH CAR IT IS, THEN HOW OLD" : FEATURE[I[0].feature].toUpperCase() + " MATTERS MOST"}</h3><p>We scrambled one fact at a time and measured how much R² fell. A longer bar means the estimate leans on that fact more.</p>${I.map(f => `<div class="bar"><span>${FEATURE[f.feature]}</span><i style="--w:${Math.max(.6, f.r2_drop / mx * 100)}%"></i><b>${f.r2_drop.toFixed(3)}</b></div>`).join("")}`;
  d.classList.add("wait"); new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { d.classList.remove("wait"); o.disconnect(); } }, { root: $("scrollRoot"), threshold: .3 }).observe(d);
  const a = $("accuracy"); a.innerHTML = copy("PREDICTED VS ACTUAL", `HALF OF ESTIMATES LAND WITHIN ${w.median_pct_error}%`, ["Each dot is a car the model had never seen. On the dashed line, the estimate matched the asking price exactly.", "The spread widens as cars get dearer, and there are fewer of those to learn from."]) + `<figure><figcaption>${M.test_sample.length} random test cars, up to ₹40 lakh</figcaption><div class="plot"></div></figure>`;
  const pl = a.querySelector(".plot"), pts = M.test_sample.filter(p => Math.max(...p) <= 4e6);
  a.querySelector("figcaption").textContent = `${pts.length} of ${M.test_sample.length} randomly chosen test cars (those up to ₹40 lakh)`;
  later(pl, () => C.scatter(pl, pts.map(p => [p[0], p[1], `<b>Asked ${lakh(p[0])}</b>Estimated ${lakh(p[1])}`]), { label: "Estimated against actual asking price", xfmt: L, fmt: L, xTitle: "Actual asking price", yTitle: "Estimated price", diag: 1 }));
  $("honest").innerHTML = `<div><h3>WHERE PRICES COME FROM</h3><p>Four public datasets of listings from CarDekho, Cars24 and Spinny, gathered in 2025 and up to April 2026. We removed ${num(D.repeat_listings_removed)} repeat listings and ${num(D.out_of_range_removed)} out-of-range rows, leaving ${num(D.cleaned_rows)}.</p></div><div><h3>WHAT IT CAN’T SEE</h3><p>Trim level, city, condition, service history and accidents. Asking prices usually sit above the final deal, so leave room to negotiate.</p></div><div><h3>WHEN TO BE CAREFUL</h3><p>Estimates miss by more on cars under ₹3 lakh, where condition counts for more, and on cars over ₹20 lakh, rare models and cars built in 2025 or later, which have fewer listings. Use the range, not only the headline number. This isn’t financial advice.</p></div>`;
}

/* ---------- boot ---------- */
function boot() {
  const tot = b => Object.values(M.form[b]).reduce((a, m) => a + m.n, 0);
  radios($("brands"), "brand", Object.keys(M.form).sort((a, b) => tot(b) - tot(a)).map(b => [b, b]), null, setBrand);
  $("fuels").innerHTML = $("gears").innerHTML = `<p class="hint">Choose a model first.</p>`;
  radios($("owners"), "owners", OWNERS.map((o, i) => [i, o]), null, v => { car.owners = +v; clearErr("owners"); plate(); });
  $("year").oninput = () => { setYear(); plate(); }; $("kmRange").oninput = e => setKm(Math.max(100, +e.target.value), "range");
  $("km").oninput = e => { const s = e.target.value.replace(/\D/g, ""); setKm(s ? +s : null, "text"); }; $("km").onblur = () => car.km != null && ($("km").value = num(car.km));
  $("form").onsubmit = submit; setYear(); setKm(50000); market(); about();
  $("topCars").innerHTML = K.overview.top_cars.map(t => { const b = Object.keys(M.form).find(b => t.car.startsWith(b + " ")), m = t.car.slice(b.length + 1); return `<li><button type="button" data-b="${esc(b)}" data-m="${esc(m)}"><strong>${esc(t.car.toUpperCase())}</strong><span class="n">${num(t.n)} listings</span><span class="p">${lakh(t.median)}</span><svg viewBox="0 0 30 20" aria-hidden="true"><path d="M0 10h27M18 1l9 9-9 9"/></svg></button></li>`; }).join("");
  $("topCars").onclick = e => { const b = e.target.closest("button"); if (!b) return;
    const bi = document.querySelector(`#brands input[value="${CSS.escape(b.dataset.b)}"]`); if (bi) bi.checked = true;
    setBrand(b.dataset.b);
    const mi = document.querySelector(`#models input[value="${CSS.escape(b.dataset.m)}"]`); if (mi) mi.checked = true;
    setModel(b.dataset.m);
    const step2 = document.querySelectorAll(".step")[1]; if (step2) step2.scrollIntoView({ behavior: C.anim ? "smooth" : "auto" }); };
  if (C.anim) { const io = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && (e.target.classList.add("in"), io.unobserve(e.target))), { root: $("scrollRoot"), threshold: 0 }); ["h-explore", "h-value", "h-market", "h-about"].forEach(i => { $(i).classList.add("wipe"); io.observe($(i)); }); }
  onScroll();
  let w = innerWidth, rt; addEventListener("resize", () => { if (innerWidth === w) return; w = innerWidth; clearTimeout(rt); rt = setTimeout(() => redraw.forEach(f => f()), 150); });
}

/* ---------- navigation and scroll ---------- */
const nav = $("nav"), burger = $("burger"), menu = o => { nav.classList.toggle("open", o); burger.setAttribute("aria-expanded", o); burger.lastElementChild.textContent = o ? "Close" : "Menu"; };
burger.onclick = () => menu(!nav.classList.contains("open")); addEventListener("keydown", e => { if (e.key === "Escape" && nav.classList.contains("open")) { menu(false); burger.focus(); } });
document.addEventListener("click", e => { const a = e.target.closest('a[href^="#"]'); if (!a) return; e.preventDefault(); menu(false); const t = $(a.hash.slice(1)); if (t) t.scrollIntoView({ behavior: C.anim ? "smooth" : "auto", block: "start" }); if (a.classList.contains("skip")) t?.querySelector("input")?.focus({ preventScroll: true }); });
const links = [...document.querySelectorAll("#menu a")], jumps = [...document.querySelectorAll(".jump a")];
const current = (as, y) => { let hit = null; as.forEach(a => { const t = $(a.hash.slice(1)); if (t && t.getBoundingClientRect().top <= y) hit = a; }); as.forEach(a => a === hit ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current")); return hit; };
let last, tick = false;
function onScroll() { tick = false; const sy = scroller.scrollTop, vh = scroller.clientHeight || innerHeight;
  nav.classList.toggle("solid", sy > 40); current(links, vh * .4);
  const j = current(jumps, 200); if (j && j !== last) { last = j; const b = j.parentElement; b.scrollTo({ left: j.offsetLeft - b.clientWidth / 2 + j.clientWidth / 2 }); }
  if (C.anim) { if (sy < vh) $("heroCar").style.transform = `translate3d(${sy * .1}px,${sy * .28}px,0) scale(${1 + sy / 9000})`;
    document.querySelectorAll("[data-drift]").forEach(i => { const r = i.parentElement.getBoundingClientRect(); if (r.bottom > 0 && r.top < vh) i.style.transform = `translate3d(${r.top * .12}px,0,0)`; }); } }
scroller.addEventListener("scroll", () => { if (!tick) { tick = true; requestAnimationFrame(onScroll); } }, { passive: true }); onScroll();
})();
