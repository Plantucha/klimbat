# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# The figures of the four papers. Every number is typed from a table of a paper (figures of whole cohorts only); no data file is read.
# Usage: python make_figures.py   (writes the PNG files beside this script; needs matplotlib)
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT = os.path.dirname(os.path.abspath(__file__))
INK = '#1f2933'; A = '#2b6cb0'; B = '#c05621'; G = '#718096'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': INK, 'text.color': INK, 'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK, 'figure.dpi': 200})
def save(fig, name):
    p = os.path.join(OUT, name); fig.savefig(p, bbox_inches='tight'); plt.close(fig); print('wrote', name)

def forest(rows, title, name, xlabel='difference in kappa (95 % interval)'):
    fig, ax = plt.subplots(figsize=(6.6, 0.42 * len(rows) + 1.0))
    for i, (lab, d, lo, hi, kind) in enumerate(rows):
        y = len(rows) - 1 - i; c = A if kind == 'blind' else G
        if lo is not None: ax.plot([lo, hi], [y, y], color=c, lw=2, solid_capstyle='butt')
        ax.plot([d], [y], 'o', color=c, ms=5, mfc=c if lo is not None else 'white')
        ax.text(hi if lo is not None else d, y, f'  {d:+.3f}', va='center', ha='left', fontsize=8)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows][::-1])
    ax.set_xlabel(xlabel); ax.set_title(title, loc='left', fontsize=10)
    ax.plot([], [], '-', color=A, lw=2, label='read on unseen nights'); ax.plot([], [], '-', color=G, lw=2, label='fit side, out of fold')
    ax.legend(frameon=False, fontsize=8, loc='upper left', bbox_to_anchor=(0.0, -0.16), ncol=2)
    ax.margins(x=0.18); save(fig, name)

# Figure, ECG paper: every tested change with its interval (experiments with thirteen heart corpora)
forest([
 ('raw-seconds net added to the feature net', 0.0119, 0.0064, 0.0181, 'blind'),
 ('waveform net added to the heart line', 0.0131, 0.0064, 0.0198, 'blind'),
 ('waveform net added to the strap line', 0.0109, 0.0058, 0.0165, 'blind'),
 ('breathing belt removed (strap line)', -0.0294, -0.0356, -0.0232, 'blind'),
 ('oximetry net added (body line)', 0.0306, 0.0255, 0.0357, 'blind'),
 ('clinic set added to the fit (restricted pool)', -0.0065, -0.0081, -0.0048, 'blind'),
 ('one net on all inputs, against the plain mean', -0.0396, -0.0498, -0.0298, 'fit'),
 ('pretrained sleep encoder, ECG alone', 0.0009, -0.0067, 0.0086, 'fit'),
 ('clinical-ECG encoder mixed into the line', -0.0103, -0.0147, -0.0059, 'fit'),
 ('breathing from the R-wave height', 0.0035, None, None, 'fit'),
], 'Heart line: each tested change', 'ecg-fig-levers.png')

# Figure, body-line paper
forest([
 ('body line minus heart line', 0.0306, 0.0255, 0.0357, 'blind'),
 ('body line minus oximetry line', 0.0499, 0.0435, 0.0561, 'blind'),
 ('formula body line minus heart formula', 0.0301, 0.0254, 0.0348, 'blind'),
 ('formula body line minus oximetry formula', 0.0608, 0.0552, 0.0667, 'blind'),
 ('waveform member inside the body line', -0.0021, -0.0064, 0.0021, 'blind'),
 ('ring pair minus oximetry line, 2,029 nights', -0.0164, None, None, 'blind'),
 ('ring pair minus oximetry line, 66 open nights', 0.0794, 0.0570, 0.1006, 'fit'),
 ('one net on all inputs, against the plain mean', -0.0396, -0.0498, -0.0298, 'fit'),
 ('pulse-beat nights in the fit', 0.0032, -0.0210, 0.0247, 'fit'),
 ('wrist motion added to pulse rate', 0.0002, -0.0107, 0.0110, 'fit'),
], 'Two body signals: each tested combination', 'body-fig-combinations.png')

# Figure, ECG and oximetry papers: how much night a net uses
fig, axs = plt.subplots(1, 2, figsize=(6.6, 2.6), sharey=True)
w = [5, 20, 40, 80]
for ax, (ttl, e, o) in zip(axs, [('REM', [0.23, 0.55, 0.76, 0.92], [0.07, 0.31, 0.71, 0.85]), ('deep sleep', [0.09, 0.30, 0.61, 0.78], [0.20, 0.41, 0.69, 0.83])]):
    ax.plot(w, e, '-o', color=A, ms=4, label='heart net'); ax.plot(w, o, '-s', color=B, ms=4, label='oximetry net')
    ax.set_title(ttl, loc='left', fontsize=10); ax.set_xlabel('window each side of the epoch (minutes)'); ax.set_xticks(w); ax.set_ylim(0, 1)
axs[0].set_ylabel('share of whole-night calls kept'); axs[0].legend(frameon=False, fontsize=8)
save(fig, 'context-fig.png')

# Figure, all papers: per-class recall and precision on the 994 clinic nights, the released models
lines = [('EEG network line', [0.857, 0.855, 0.611, 0.855], [0.746, 0.855, 0.807, 0.845]),
         ('body line', [0.8188, 0.7611, 0.5760, 0.6070], [0.5945, 0.7914, 0.6459, 0.8054]),
         ('heart line', [0.7194, 0.7948, 0.5477, 0.5873], [0.6331, 0.7616, 0.6315, 0.7935]),
         ('oximetry line', [0.696, 0.738, 0.642, 0.576], [0.622, 0.772, 0.531, 0.676]),
         ('formula body line', [0.6497, 0.7581, 0.5774, 0.4524], [0.5599, 0.7398, 0.5664, 0.6881]),
         ('heart formula', [0.6527, 0.7435, 0.5223, 0.4231], [0.5134, 0.7261, 0.5701, 0.7032]),
         ('oximetry formula', [0.565, 0.704, 0.604, 0.437], [0.528, 0.728, 0.486, 0.522])]
fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.9), sharey=True)
for k, (ax, cls) in enumerate(zip(axs, ['wake', 'light', 'deep', 'REM'])):
    for i, (lab, r, p) in enumerate(lines):
        y = len(lines) - 1 - i
        ax.plot([r[k], r[k]], [y - 0.14, y + 0.14], color=A, lw=0.6); ax.plot(r[k], y + 0.14, 'o', color=A, ms=4); ax.plot(p[k], y - 0.14, 's', color=B, ms=4); ax.axhline(y, color='#e2e8f0', lw=0.5, zorder=0)
    ax.set_title(cls, loc='left', fontsize=10); ax.set_xlim(0.35, 1.0); ax.set_xticks([0.4, 0.6, 0.8, 1.0])
axs[0].set_yticks(range(len(lines))); axs[0].set_yticklabels([l[0] for l in lines][::-1])
axs[0].plot([], [], 'o', color=A, ms=4, label='recall'); axs[0].plot([], [], 's', color=B, ms=4, label='precision'); fig.legend(frameon=False, fontsize=8, loc='lower center', ncol=2, bbox_to_anchor=(0.5, -0.08))
save(fig, 'perclass-fig.png')

# Figure, EEG paper: each corpus view held out of every fit
views = [('sleep-clinic database', 0.545, 0.555), ('high-density, central', 0.736, 0.755), ('high-density, frontal', 0.660, 0.688), ('around-the-ear set', 0.738, 0.774), ('clinical set 1', 0.642, 0.665), ('clinical set 2', 0.630, 0.641), ('clinical set 2, central', 0.619, 0.640), ('cyclic-pattern database', 0.603, 0.680), ('university apnoea database', 0.308, 0.357), ('headband corpus, headband', 0.572, 0.585), ('headband corpus, laboratory', 0.644, 0.654), ('all 14 views pooled', 0.597, 0.620)]
fig, ax = plt.subplots(figsize=(6.2, 3.6))
for i, (lab, f, nn) in enumerate(views):
    y = len(views) - 1 - i; ax.plot([f, nn], [y, y], color=G, lw=1); ax.plot(f, y, 's', color=B, ms=5); ax.plot(nn, y, 'o', color=A, ms=5)
ax.set_yticks(range(len(views))); ax.set_yticklabels([v[0] for v in views][::-1]); ax.set_xlabel('kappa when the corpus is held out of every fit')
ax.plot([], [], 's', color=B, ms=5, label='formula, 6,716 coefficients'); ax.plot([], [], 'o', color=A, ms=5, label='network, 4,652 parameters'); ax.legend(frameon=False, fontsize=8, loc='lower left')
save(fig, 'eeg-fig-heldout.png')

# Figure, EEG paper: deep share scored by the clinic against deep share called by the formula
pts = [('held out', 0.194, 0.039), ('', 0.194, 0.077), ('', 0.182, 0.116), ('', 0.237, 0.173), ('', 0.116, 0.105), ('', 0.101, 0.088), ('', 0.082, 0.066), ('', 0.128, 0.160), ('', 0.044, 0.085), ('', 0.044, 0.057)]
fig, ax = plt.subplots(figsize=(3.6, 3.4))
ax.plot([0, 0.26], [0, 0.26], color=G, lw=0.8)
for i, (lab, x, y) in enumerate(pts):
    ax.plot(x, y, 'o', color=B if i == 0 else A, ms=5)
ax.annotate('same clinic,\nheld out', (0.194, 0.039), xytext=(0.12, 0.012), fontsize=7, arrowprops=dict(arrowstyle='-', color=G, lw=0.6))
ax.annotate('in the fit', (0.194, 0.077), xytext=(0.205, 0.09), fontsize=7)
ax.set_xlabel('share of the night scored deep by the scorers (one point per corpus view)'); ax.set_ylabel('share called deep by the formula'); ax.set_xlim(0, 0.26); ax.set_ylim(0, 0.26)
save(fig, 'eeg-fig-deepshare.png')
