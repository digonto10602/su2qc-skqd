// Shared renderer: noiseless vs H2-2 vs Helios-1 at the SAME shots and at each device's OWN plan shots
// (2x3, dupflux class A).  Reads window.EQS (data/equal_shots_2x3.js, made by make_equal_shots_2x3.py); no number is
// typed here.  Used by index.html and skqd_tests_2x3_results_v2.html:  renderShotsCompare('elementId')
(function () {
  const DV = [
    ['noiseless', 'Noiseless', '#8a8f99'],
    ['quantinuum_h2_2', 'H2-2', '#3d85d1'],
    ['quantinuum_helios_1', 'Helios-1', '#e0702f']];
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const n = x => Math.round(x).toLocaleString('en-US');
  const e = x => x.toExponential(2);
  function rows(E, sec) {
    const eq = E.headline_equal_total_shots[sec], own = E.own_plan_point[sec], base = eq.noiseless.err.mean;
    const out = [];
    DV.forEach(([k, lab, col]) => {
      const v = eq[k];
      out.push({ lab: k === 'noiseless' ? 'Noiseless (its plan)' : lab + ', same shots', col, kind: 'same', v, base });
    });
    DV.slice(1).forEach(([k, lab, col]) => {
      out.push({ lab: lab + ', own plan', col, kind: 'own', v: own[k], base });
    });
    return out;
  }
  function chart(E, sec, rs) {
    const W = 640, rowH = 26, top = 28, left = 190, right = 30, H = top + rs.length * rowH + 30;
    const xmax = Math.max(...rs.map(r => r.v.err.mean + r.v.err.sd)) * 1.12;
    const sx = x => left + (W - left - right) * x / xmax;
    let g = `<text x="${left}" y="16" font-size="12" class="mut">E_R − E_0 for sector ${esc(sec)} (mean ± sd over ${E.meta.R} subsamples; shorter is better)</text>`;
    const ticks = 5;
    for (let i = 0; i <= ticks; i++) {
      const x = xmax * i / ticks;
      g += `<line x1="${sx(x)}" x2="${sx(x)}" y1="${top - 4}" y2="${H - 26}" stroke="var(--line)"/>` +
        `<text x="${sx(x)}" y="${H - 10}" font-size="11" text-anchor="middle" class="mut">${x === 0 ? '0' : x.toExponential(1)}</text>`;
    }
    rs.forEach((r, i) => {
      const y = top + i * rowH + 4, m = r.v.err.mean, s = r.v.err.sd;
      g += `<text x="${left - 8}" y="${y + 13}" font-size="12.5" text-anchor="end">${esc(r.lab)}</text>` +
        `<rect x="${left}" y="${y + 2}" width="${sx(m) - left}" height="15" rx="3" fill="${r.col}" opacity="${r.kind === 'own' ? 0.45 : 0.9}"` +
        `${r.kind === 'own' ? ` stroke="${r.col}" stroke-dasharray="3 2"` : ''}><title>${esc(r.lab)}: ${e(m)} ± ${e(s)}, ${n(r.v.total)} shots</title></rect>` +
        `<line x1="${sx(m - s)}" x2="${sx(m + s)}" y1="${y + 9.5}" y2="${y + 9.5}" stroke="var(--ink)" stroke-width="1.4"/>` +
        `<line x1="${sx(m - s)}" x2="${sx(m - s)}" y1="${y + 5}" y2="${y + 14}" stroke="var(--ink)" stroke-width="1.4"/>` +
        `<line x1="${sx(m + s)}" x2="${sx(m + s)}" y1="${y + 5}" y2="${y + 14}" stroke="var(--ink)" stroke-width="1.4"/>` +
        `<text x="${sx(m + s) + 6}" y="${y + 13}" font-size="11.5" class="mut">${e(m)}</text>`;
      if (i === 2) g += `<line x1="${left - 180}" x2="${W - 6}" y1="${y + rowH - 1}" y2="${y + rowH - 1}" stroke="var(--line)" stroke-dasharray="4 3"/>`;
    });
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="E_R minus E_0 for sector ${esc(sec)}: same shots and own plan" style="max-width:${W}px">${g}</svg>`;
  }
  window.renderShotsCompare = function (id) {
    const E = window.EQS, el = document.getElementById(id);
    if (!E || !el) throw new Error('renderShotsCompare: missing EQS data or element ' + id);
    let t = '<tr><th>sector</th><th>run</th><th>total shots</th><th>accepted shots (share)</th><th>distinct states kept</th>' +
      '<th>E_R − E_0 (mean ± sd)</th><th>÷ noiseless</th></tr>';
    let charts = '';
    ['B=0', 'B=1'].forEach(sec => {
      const rs = rows(E, sec);
      rs.forEach((r, i) => {
        const v = r.v, acc = v.acc_frac ? (typeof v.acc_frac === 'object' ? v.acc_frac.mean : v.acc_frac) : 1;
        const sz = typeof v.size === 'object' ? v.size.mean : v.size;
        t += `<tr${i === 0 ? ' style="border-top:2px solid var(--line)"' : ''}${i === 3 ? ' style="border-top:1px dashed var(--line)"' : ''}>` +
          `<td>${i === 0 ? esc(sec) : ''}</td><td><span style="color:${r.col}">●</span> ${esc(r.lab)}</td><td>${n(v.total)}</td>` +
          `<td>${n(v.total * acc)} (${(100 * acc).toFixed(1)} %)</td><td>${n(sz)}</td>` +
          `<td>${e(v.err.mean)} ± ${e(v.err.sd)}</td><td>${(v.err.mean / r.base).toFixed(2)}×</td></tr>`;
      });
      charts += chart(E, sec, rs);
    });
    el.innerHTML = `<div style="overflow-x:auto"><table class="data">${t}</table></div>` +
      `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin-top:10px">${charts}</div>` +
      `<p class="small" style="margin-top:6px">Solid bars: every run gets exactly the noiseless plan's shots per circuit (${n(E.headline_equal_total_shots['B=0'].noiseless.total)} at B=0, ${n(E.headline_equal_total_shots['B=1'].noiseless.total)} at B=1). ` +
      `Faded dashed bars: H2-2 and Helios-1 at their own real-device plans (noiseless shots ÷ clean fraction f per circuit), which is what report 009 compares. ` +
      `Mean ± standard deviation over ${E.meta.R} random subsamples (without replacement, base seed ${E.meta.seeds.base}); ` +
      `the own-plan points use most of each sample pool, so their sd is too small. ` +
      `Noisy samples: workstream E, class A 2x3; noiseless: compressed_noiseless_v1 samples. ` +
      `Source: <a href="data/equal_shots_2x3.json"><code>explain/data/equal_shots_2x3.json</code></a> (made by <code>explain/data/make_equal_shots_2x3.py</code>, commit <code>${esc(E.meta.repo_git_commit)}</code> + untracked files).</p>`;
  };
})();
