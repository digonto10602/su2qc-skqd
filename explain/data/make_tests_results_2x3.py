"""Collect the 2x3 SKQD test results (report 009, workstream F) into one file for explain/skqd_tests_2x3_results.html.

Run from the repo root (light work, no physics is recomputed; it only reads JSON):
    nice -n 10 taskset -c 15-17 python explain/data/make_tests_results_2x3.py
writes explain/data/tests_results_2x3.json and explain/data/tests_results_2x3.js (window.TRES = ..., '<' escaped).

Inputs (read-only):
    noisy_encodings_skqd_v1/results/f/*.json      (made by noisy_encodings_skqd_v1/scripts/f_*.py, report 009)
    explain/data/tests_justification_numbers.json (exact reference numbers, explain/data/tests_justification_verify.py)

Every block of the output carries 'src': the list of "file#json/path" strings of every value it holds.  Values marked
'derived' are simple arithmetic on those values (a difference to the exact E0, a ratio), with the formula written next to
them.  Nothing is typed by hand; nothing is estimated.
"""
import json, hashlib, subprocess, pathlib, datetime, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
F = 'noisy_encodings_skqd_v1/results/f/'
FILES = {
    'physics': F + 'physics.json', 'b1': F + 'methods_b1.json', 'b2': F + 'methods_b2.json',
    'b2n': F + 'b2_noisy_summary.json', 'b3': F + 'methods_b3.json', 'b4': F + 'methods_b4.json',
    'b5': F + 'methods_b5.json', 'b6': F + 'methods_b6.json', 'b7': F + 'methods_b7.json',
    'b89': F + 'methods_b8b9.json', 'b10': F + 'b10_repair.json', 'b11': F + 'methods_b11.json',
    'b12': F + 'methods_b12.json', 'b13': F + 'methods_b13.json', 'b14': F + 'b14_nn.json',
    'a8': F + 'a8_static.json', 'exact': 'explain/data/tests_justification_numbers.json',
}
J = {k: json.loads((ROOT / p).read_text()) for k, p in FILES.items()}
DS = ['noiseless', 'quantinuum_h2_2', 'quantinuum_helios_1']
DEV = ['quantinuum_h2_2', 'quantinuum_helios_1']
LABEL = {'noiseless': 'noiseless', 'quantinuum_h2_2': 'H2-2', 'quantinuum_helios_1': 'Helios-1'}


class Block:
    """Collects the source path of every value read for one output block."""
    def __init__(self):
        self.src = []

    def g(self, f, *path):
        o = J[f]
        for p in path:
            o = o[p]
        s = FILES[f] + '#' + '/'.join(str(p) for p in path)
        if s not in self.src:
            self.src.append(s)
        return o

    def out(self, **kw):
        kw['src'] = self.src
        return kw


def ci(b, f, *path):
    return b.g(f, *path, 'ci95')


R = {}

# ---------------------------------------------------------------- exact reference values (two independent files)
b = Block()
R['exact'] = b.out(
    E0={'B=0': b.g('physics', 'exact', 'B=0', 'E', 0), 'B=1': b.g('physics', 'exact', 'B=1', 'E', 0)},
    E1={'B=0': b.g('physics', 'exact', 'B=0', 'E', 1), 'B=1': b.g('physics', 'exact', 'B=1', 'E', 1)},
    gap={'B=0': b.g('physics', 'exact', 'B=0', 'splitting_E1_minus_E0'),
         'B=1': b.g('physics', 'exact', 'B=1', 'splitting_E1_minus_E0')},
    dim={'B=0': b.g('physics', 'exact', 'B=0', 'dim'), 'B=1': b.g('physics', 'exact', 'B=1', 'dim')},
    MB=b.g('physics', 'exact', 'baryon_mass_exact'),
    E0_justification={'B=0': b.g('exact', 'sectors', 'B0', 'E', 0), 'B=1': b.g('exact', 'sectors', 'B1', 'E', 0)},
    MB_justification=b.g('exact', 'MB'),
    MB_E3=b.g('physics', 'crosscheck', 'E3_MB'),
    params={'g2': b.g('physics', 'params', 'g2'), 'm': b.g('physics', 'params', 'm'),
            'NBOOT': b.g('physics', 'params', 'NBOOT')},
    dt={'B=0': b.g('b4', 'B=0', 'dt_pi_over_W'), 'B=1': b.g('b4', 'B=1', 'dt_pi_over_W')},
    W={'B=0': b.g('b4', 'B=0', 'W_B'), 'B=1': b.g('b4', 'B=1', 'W_B')},
)

# ---------------------------------------------------------------- A1-A7 per data set and sector
A1, A2, A3, A4, A5, A6 = (Block() for _ in range(6))
rows1, rows2, rows3, rows4, rows5, rows6 = [], [], [], [], {}, []
for B in ('B=0', 'B=1'):
    E0 = A1.g('physics', 'exact', B, 'E', 0)
    rows5[B] = {'exact': A5.g('physics', 'exact', B, 'observables', 'density_corr')}
    for ds in DS:
        k = ds + '|' + B
        P = ('datasets', k)
        pt = A1.g('physics', *P, 'point')
        bo = ci(A1, 'physics', *P, 'bootstrap', 'stats', 'E_R_minus_E0')
        rows1.append(dict(ds=ds, B=B, shots=A1.g('physics', *P, 'plan_total_shots'),
                          accepted=A1.g('physics', *P, 'accepted'), size=pt['size'], err=pt['E_R_minus_E0'],
                          boot=bo, E_R=pt['E_R'], E0=E0, r_H=pt['r_H'],
                          wein_rel=[pt['weinstein'][0] - E0, pt['weinstein'][1] - E0],
                          kt_rel=[pt['kato_temple_exactE1'][0] - E0, pt['kato_temple_exactE1'][1] - E0],
                          inside=pt['E0_inside_weinstein'],
                          recall=A1.g('physics', *P, 'support', 'recall'),
                          false_pos=A1.g('physics', *P, 'support', 'false_positives')))
        ex = A2.g('physics', 'exact', B, 'observables', 'staggered_occupation')
        rows2.append(dict(ds=ds, B=B, exact=ex, d=A2.g('physics', *P, 'obs_minus_exact', 'staggered_occupation'),
                          sd=A2.g('physics', *P, 'bootstrap', 'stats', 'staggered_occupation', 'sd'),
                          boot_rel=[v - ex for v in ci(A2, 'physics', *P, 'bootstrap', 'stats', 'staggered_occupation')]))
        parts = {}
        for part in ('mass', 'electric', 'hop', 'plaq'):
            exp = A3.g('physics', 'exact', B, 'observables', 'energy_parts', part)
            parts[part] = dict(exact=exp, d=A3.g('physics', *P, 'obs_minus_exact', 'energy_parts', part),
                               boot_rel=[v - exp for v in ci(A3, 'physics', *P, 'bootstrap', 'stats', 'part_' + part)])
        rows3.append(dict(ds=ds, B=B, parts=parts))
        rows5[B][ds] = dict(C=A5.g('physics', *P, 'observables', 'density_corr'),
                            maxabs=A5.g('physics', *P, 'obs_minus_exact', 'density_corr_maxabs'),
                            boot=ci(A5, 'physics', *P, 'bootstrap', 'stats', 'corr_maxabs'))
        a6 = A6.g('physics', *P, 'A6')
        rows6.append(dict(ds=ds, B=B, E_R=pt['E_R'], E0=E0, E1=A6.g('physics', 'exact', B, 'E', 1),
                          E_R1=a6['E_R1'], r_H1=a6['r_H1'], E_R1_minus_E1=a6['E_R1_minus_E1'],
                          split=a6['splitting_R'], split_exact=a6['splitting_exact'],
                          boot_split=ci(A6, 'physics', *P, 'bootstrap', 'stats', 'splitting_R'),
                          boot_ER1=ci(A6, 'physics', *P, 'bootstrap', 'stats', 'E_R1_minus_E1')))
        if B == 'B=1':
            rows4.append(dict(ds=ds, rung=A4.g('physics', *P, 'observables', 'rung_baryon'),
                              boot0=ci(A4, 'physics', *P, 'bootstrap', 'stats', 'rung0'),
                              boot1=ci(A4, 'physics', *P, 'bootstrap', 'stats', 'rung1')))
A1.g('physics', 'datasets', 'quantinuum_h2_2|B=0', 'source')
R['A1'] = A1.out(rows=rows1, derived='wein_rel, kt_rel = interval ends minus exact E0',
                 noisy_source=J['physics']['datasets']['quantinuum_h2_2|B=0']['source'])
R['A2'] = A2.out(rows=rows2, derived='boot_rel = bootstrap ci95 of <O> minus exact <O>')
R['A3'] = A3.out(rows=rows3, derived='boot_rel = bootstrap ci95 of each part minus the exact part')
R['A4'] = A4.out(rows=rows4, exact=A4.g('physics', 'exact', 'B=1', 'observables', 'rung_baryon'),
                 exact_E1=A4.g('exact', 'sectors', 'B1', 'rung_profile_E1'),
                 exact_justification=A4.g('exact', 'sectors', 'B1', 'rung_profile_E0'))
R['A5'] = A5.out(m=rows5)
R['A6'] = A6.out(rows=rows6)

b = Block()
R['A7'] = b.out(exact=b.g('physics', 'exact', 'baryon_mass_exact'), rows=[dict(
    ds=ds, MB=b.g('physics', 'A7', ds, 'M_B'), d=b.g('physics', 'A7', ds, 'M_B_minus_exact'),
    wein=b.g('physics', 'A7', ds, 'interval_weinstein_both'),
    wein_kt=b.g('physics', 'A7', ds, 'interval_weinstein_B1_KTexactE1_B0'),
    inside=b.g('physics', 'A7', ds, 'exact_inside_weinstein_both'),
    boot=b.g('physics', 'A7', ds, 'bootstrap_M_B', 'ci95')) for ds in DS])

# ---------------------------------------------------------------- A8
b = Block()
rows = b.g('a8', 'static', 'r=2', 'classA_check', 'rows')
R['A8'] = b.out(
    V1=b.g('a8', 'static', 'r=1', 'V'), V2=b.g('a8', 'static', 'r=2', 'V'),
    V1_E3=b.g('a8', 'E3_crosscheck', 'V1'), V2_E3=b.g('a8', 'E3_crosscheck', 'V2'),
    V1_just=b.g('exact', 'A8_static', 'r=1', 'V'), V2_just=b.g('exact', 'A8_static', 'r=2', 'V'),
    r1=dict(sites=b.g('a8', 'static', 'r=1', 'static_sites'), qubits=b.g('a8', 'static', 'r=1', 'n_qubits_static_codec'),
            classA_qubits=b.g('a8', 'static', 'r=1', 'n_qubits_classA'),
            reason=b.g('a8', 'static', 'r=1', 'classA_check', 'reason'),
            dim=b.g('a8', 'static', 'r=1', 'dim_sector'),
            skqd=b.g('a8', 'static', 'r=1', 'noiseless_skqd_static_product_formula')),
    r2=dict(sites=b.g('a8', 'static', 'r=2', 'static_sites'), qubits=b.g('a8', 'static', 'r=2', 'n_qubits_static_codec'),
            dim=b.g('a8', 'static', 'r=2', 'dim_sector'),
            skqd=b.g('a8', 'static', 'r=2', 'noiseless_skqd_static_product_formula'),
            rows=[dict(ref=r['reference'], k=r['k'], fid=r['fidelity_vs_static_coarse_state'],
                       dpsi=r['max_abs_dpsi_phase_aligned'], out=r['weight_outside_static_codewords']) for r in rows],
            exact_to_1e9=b.g('a8', 'static', 'r=2', 'classA_check', 'exact_to_1e-9')),
)

# ---------------------------------------------------------------- A9
b = Block()
g2rows, mrows = [], []
for B in ('B=0', 'B=1'):
    for ds in DS:
        a9 = b.g('physics', 'datasets', ds + '|' + B, 'A9')
        for g2, v in a9['g2_at_m0.75'].items():
            g2rows.append(dict(ds=ds, B=B, g2=float(g2), err=v['E_R_minus_E0'], rel=v['rel_err'],
                               recall=v['recall_S999'], E0=v['E0']))
        for m, v in a9['m_at_g2_4'].items():
            mrows.append(dict(ds=ds, B=B, m=float(m), err=v['E_R_minus_E0'], rel=v['rel_err'], recall=v['recall_S999']))
S999g = {g2: {'B=0': b.g('exact', 'A9_E0_vs_g2', g2, 'B0_S999'), 'B=1': b.g('exact', 'A9_E0_vs_g2', g2, 'B1_S999')}
         for g2 in J['exact']['A9_E0_vs_g2']}
R['A9'] = b.out(g2=g2rows, m=mrows, S999_exact=S999g)

# ---------------------------------------------------------------- B1
b = Block()
R['B1'] = b.out(rows=[dict(B=B, maxdp=b.g('b1', B, 'max_abs_outcome_probability_difference'),
                           with_diag=b.g('b1', B, 'with_diag', 'E_R_minus_E0'),
                           without=b.g('b1', B, 'without_diag', 'E_R_minus_E0'),
                           reps=b.g('b1', B, 'with_diag', 'reps'), plan=b.g('b1', B, 'plan_total'))
                      for B in ('B=0', 'B=1')],
                multistep=b.g('exact', 'coarse_step_checks', 'max_abs_dp_drop_diag_multistep_trotter_k<=4'),
                coarse_just=b.g('exact', 'coarse_step_checks', 'max_abs_dp_drop_diag_coarse'))

# ---------------------------------------------------------------- B2
b = Block()
rows = []
for B in ('B=0', 'B=1'):
    rows.append(dict(B=B, all=b.g('b2', B, 'all_refs_plan', 'E_R_minus_E0'),
                     single=b.g('b2', B, 'single_ref', 'E_R_minus_E0'),
                     single_ref=b.g('b2', B, 'single_ref', 'reference'),
                     single_recall=b.g('b2', B, 'single_ref', 'recall_S999'),
                     single_g0=b.g('b2', B, 'references', str(J['b2'][B]['single_ref']['reference']), 'gamma0_sq'),
                     poor=b.g('b2', B, 'poor_ref', 'E_R_minus_E0'),
                     poor_recall=b.g('b2', B, 'poor_ref', 'recall_S999'),
                     poor_n=b.g('b2', B, 'poor_reference', 'label', 'n'),
                     poor_g0=b.g('b2', B, 'poor_reference', 'gamma0_sq'),
                     plan=b.g('b2', B, 'plan_total')))
noisy = []
for dev in DEV:
    for B in ('B=0', 'B=1'):
        k = dev + '|' + B
        noisy.append(dict(ds=dev, B=B, shots=b.g('b2n', k, 'shots_each'),
                          poor=b.g('b2n', k, 'poor'), first=b.g('b2n', k, 'first_reference'),
                          first_shots_methods_b2=b.g('b2', 'noisy_single_reference_existing_samples', k, 'shots'),
                          max_dpsi=max(c['clean_state_max_abs_dpsi'] for c in b.g('b2n', k, 'poor_circuits'))))
R['B2'] = b.out(rows=rows, noisy=noisy)

# ---------------------------------------------------------------- B3
b = Block()
cur = {}
for B in ('B=0', 'B=1'):
    nl = b.g('b3', B, 'noiseless_product_formula')
    cur[B] = {'noiseless': dict(N=nl['N_eq_per_circuit'],
                                pts=[dict(d=int(d), mean=v['E_R_minus_E0']['mean'], sd=v['E_R_minus_E0']['sd'],
                                          size=v['size']['mean'], shots=v['shots_total']) for d, v in nl['curve'].items()])}
    for dev in DEV:
        c = b.g('b3', B, 'noisy_class_A_samples', dev)
        cur[B][dev] = dict(N=c['N_eq_per_circuit'],
                           pts=[dict(d=int(d), v=v['E_R_minus_E0'], size=v['size'], shots=v['shots_total'])
                                for d, v in c['curve'].items()])
R['B3'] = b.out(curves=cur, reps=b.g('b3', 'B=0', 'noiseless_product_formula', 'reps'))

# ---------------------------------------------------------------- B4
b = Block()
R['B4'] = b.out(scan={B: [dict(x=float(x), mean=v['E_R_minus_E0']['mean'], sd=v['E_R_minus_E0']['sd'],
                               size=v['size']['mean'], dt=v['dt'])
                          for x, v in b.g('b4', B, 'scan').items()] for B in ('B=0', 'B=1')},
                dt={B: b.g('b4', B, 'dt_pi_over_W') for B in ('B=0', 'B=1')})

# ---------------------------------------------------------------- B5
b = Block()
R['B5'] = b.out(sec={B: dict(S=b.g('b5', B, 'S_shannon_nat'), Neff=b.g('b5', B, 'N_eff'), dim=b.g('b5', B, 'dim'),
                             S99=b.g('b5', B, 'S99_size'), S999=b.g('b5', B, 'S999_size'), S9999=b.g('b5', B, 'S9999_size'),
                             cum=[[int(n), w] for n, w in b.g('b5', B, 'cumulative_weight_at').items()],
                             top=b.g('b5', B, 'top_weights'),
                             ordered=[[int(n), v['E_R_minus_E0']] for n, v in b.g('b5', B, 'probability_ordered_curve').items()],
                             skqd=[b.g('physics', 'datasets', 'noiseless|' + B, 'point', 'size'),
                                   b.g('physics', 'datasets', 'noiseless|' + B, 'point', 'E_R_minus_E0')])
                     for B in ('B=0', 'B=1')})

# ---------------------------------------------------------------- B6
b = Block()
R['B6'] = b.out(sec={B: dict(gs=[dict(shots=b.g('b6', B, key, 'shots'), mean=b.g('b6', B, key, 'E_R_minus_E0', 'mean'),
                                      sd=b.g('b6', B, key, 'E_R_minus_E0', 'sd'), size=b.g('b6', B, key, 'size', 'mean'))
                                 for key in ('x0.25', 'noiseless_plan', 'x4')],
                             skqd=dict(shots=b.g('physics', 'datasets', 'noiseless|' + B, 'plan_total_shots'),
                                       v=b.g('physics', 'datasets', 'noiseless|' + B, 'point', 'E_R_minus_E0'),
                                       size=b.g('physics', 'datasets', 'noiseless|' + B, 'point', 'size')),
                             skqd_seeds=b.g('b1', B, 'with_diag', 'E_R_minus_E0'))
                     for B in ('B=0', 'B=1')})

# ---------------------------------------------------------------- B7
b = Block()
sec = {}
for B in ('B=0', 'B=1'):
    sec[B] = dict(dim=b.g('b7', B, 'sector_dim'),
                  noiseless=[[int(n), v['unique']] for n, v in b.g('b7', B, 'noiseless_classA').items()],
                  gs=[[int(n), v['unique']['mean'], v['unique']['sd']] for n, v in b.g('b7', B, 'ideal_ground_state_sampling').items()],
                  **{dev: [[int(n), v['unique_accepted'], v['accepted']] for n, v in b.g('b7', B, dev).items()] for dev in DEV})
R['B7'] = b.out(sec=sec)

# ---------------------------------------------------------------- B8, B9
b = Block()
b8 = {}
for B in ('B=0', 'B=1'):
    bb = b.g('b89', B, 'B8_bound_per_krylov_state')
    b8[B] = dict(L={k: b.g('b89', B, 'L', k) for k in ('S99', 'S999')},
                 g0=b.g('b89', B, 'gamma0_sq_best'), dE1=b.g('b89', B, 'dE1'), dEN=b.g('b89', B, 'dE_N-1'),
                 r=b.g('b89', B, 'r'),
                 plan={ds: b.g('b89', B, ds + '_plan_shots_per_circuit') for ds in DS},
                 bound={k: dict(beta=v['beta_L'], dmin=v.get('smallest_d_with_finite_bound'),
                                at_dmin=v.get('bound_at_smallest_d'), min=v.get('min_bound_over_d'),
                                pts=[[int(d), v[d]] for d in v if d.isdigit()]) for k, v in bb.items()})
b9 = []
for B in ('B=0', 'B=1'):
    for dev in DEV:
        v = b.g('b89', B, 'B9', dev)
        b9.append(dict(B=B, ds=dev, lam=v['lambda_fit_measured'], ci=v['lambda_fit_measured_ci95'],
                       lam_an=v['lambda_fit_analytic'],
                       f_an=[[int(k), x] for k, x in v['analytic_f_by_k'].items()],
                       f_hit=[[int(k), x] for k, x in v['measured_f_hit_by_k'].items()],
                       dstar=v['d_star_coarse_circuits_measured'], dstar_cf=v['d_star_counterfactual']))
R['B8'] = b.out(sec=b8, eta=b.g('b89', 'eta'))
b9b = Block()
for B in ('B=0', 'B=1'):
    for dev in DEV:
        b9b.g('b89', B, 'B9', dev)
R['B9'] = b9b.out(rows=b9)

# ---------------------------------------------------------------- B10
b = Block()
rows = []
for dev in DEV:
    for B in ('B=0', 'B=1'):
        k = dev + '|' + B
        rows.append(dict(ds=dev, B=B, counts=b.g('b10', k, 'counts'), by=b.g('b10', k, 'by_reason'),
                         inside=b.g('b10', k, 'repaired_inside_ideal_support'),
                         rej=b.g('b10', k, 'rejection'), rep=b.g('b10', k, 'repair'),
                         new=b.g('b10', k, 'new_labels_from_repair'),
                         miss_rej=b.g('b10', k, 'ground_state_weight_missed_rejection'),
                         miss_rep=b.g('b10', k, 'ground_state_weight_missed_repair')))
R['B10'] = b.out(rows=rows)

# ---------------------------------------------------------------- B11
b = Block()
fam = {}
for dev in DEV:
    fam[dev] = {}
    for f in ('frozen', 'classA', 'classB'):
        v = b.g('b11', dev, f)
        fam[dev][f] = dict(n2q=v['n_2q_native_mean'], f=v['f_mean_k_le_4'],
                           factor=b.g('b11', dev, 'shot_factor_vs_classA', f),
                           plan=v['noisy_plan_point_from_file'], equal=v['equal_shots_as_classA_plan'])
R['B11'] = b.out(fam=fam)

# ---------------------------------------------------------------- B12
b = Block()
R['B12'] = b.out(rows=[dict(B=B, ds=ds, **{var: b.g('b12', B, ds + '|' + var)
                                           for var in ('unfiltered', 'my_variant_sector_size', 'literal_2^20')})
                       for B in ('B=0', 'B=1') for ds in DS])

# ---------------------------------------------------------------- B13
b = Block()
R['B13'] = b.out(rows=[dict(B=B, case=c, N=b.g('b13', B, 'N_tot'), d=b.g('b13', B, c, 'd'),
                            M=b.g('b13', B, c, 'shots_per_real_number'),
                            kqd0=b.g('b13', B, c, 'KQD_noiseless_E_minus_E0'),
                            kqd=b.g('b13', B, c, 'KQD_noisy_E_minus_E0'),
                            below=b.g('b13', B, c, 'KQD_below_E0_fraction'),
                            skqd=b.g('b13', B, c, 'SKQD_same_budget', 'E_R_minus_E0'),
                            skqd_size=b.g('b13', B, c, 'SKQD_same_budget', 'size', 'mean'))
                       for B in ('B=0', 'B=1') for c in ('single_ref_d5', 'all_refs_k0_4')])

# ---------------------------------------------------------------- B14
b = Block()
pts = [dict(g2=v['g2'], E_R=v['E_R'], E0=v['E0'], O_R=v['stagg_R'], O=v['stagg_exact'], size=v['size'])
       for v in b.g('b14', 'points').values()]
mods = {}
for q in ('E_R', 'stagg_R'):
    mods[q] = dict(held=[dict(g2=float(g), **v) for g, v in b.g('b14', 'models', q, 'held_out').items()],
                   max_nn=b.g('b14', 'models', q, 'max_abs_nn_minus_exact'),
                   max_spline=b.g('b14', 'models', q, 'max_abs_spline_minus_exact'),
                   max_skqd=b.g('b14', 'models', q, 'max_abs_skqd_minus_exact'))
R['B14'] = b.out(points=pts, train=b.g('b14', 'train'), test=b.g('b14', 'test'), models=mods)

# ---------------------------------------------------------------- provenance
def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:16]


meta = dict(
    generated_utc=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    generator='explain/data/make_tests_results_2x3.py',
    command='nice -n 10 taskset -c 15-17 python explain/data/make_tests_results_2x3.py',
    repo_git_commit=subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True,
                                   text=True).stdout.strip(),
    report='noisy_encodings_skqd_v1/reports/009-skqd-tests-2x3-class-a.md',
    sources={k: dict(path=p, sha256_16=sha(p),
                     git_commit=(J[k].get('provenance') or {}).get('git_commit', J[k].get('git_commit')),
                     utc=(J[k].get('provenance') or {}).get('utc', J[k].get('utc')),
                     command=(J[k].get('provenance') or {}).get('command'))
             for k, p in FILES.items()},
    labels=LABEL,
)
out = dict(meta=meta, **R)
txt = json.dumps(out, indent=1)
(ROOT / 'explain/data/tests_results_2x3.json').write_text(txt + '\n')
(ROOT / 'explain/data/tests_results_2x3.js').write_text(
    '// generated by make_tests_results_2x3.py; do not edit\nwindow.TRES = ' + json.dumps(out).replace('<', '\\u003c') + ';\n')
n_src = sum(len(v['src']) for v in R.values())
print(f'wrote tests_results_2x3.json / .js: {len(R)} blocks, {n_src} source paths, repo {meta["repo_git_commit"]}')
