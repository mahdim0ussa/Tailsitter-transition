"""Reproduce the flight-test and CFD figures of the paper from the files in this repository.

Usage (from the repository root):
    python scripts/make_figures.py            # writes the figures into figures/
Requires: numpy, matplotlib.
"""
import os, sys, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from dataflash import parse

OUT = os.path.join(ROOT, 'figures')
B, O, K = '#257de0', '#f47230', '#333333'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e4e4e4', 'grid.linewidth': 0.6,
                     'legend.frameon': False, 'pdf.fonttype': 42})

# Log times (s since boot) of the events used in the paper, read from the MODE and MSG messages.
#   tc: transition command (QSTABILIZE -> STABILIZE), fw: "Transition FW done",
#   vt: "Transition VTOL done" (back transition), ev: mode change after the transition.
FLIGHTS = {
    '3s': dict(log='flight1_intended_3s.bin', tc=107.22, fw=111.08, vt=None, ev=(111.28, 'MANUAL'), xl=(-10, 10)),
    '5s': dict(log='flight2_intended_5s.bin', tc=199.43, fw=203.51, vt=206.43, ev=(204.33, 'QLAND'), xl=(-10, 41)),
}


def series(r, msg, col, tc):
    return r[msg]['TimeUS'] / 1e6 - tc, r[msg][col]


def marks(ax, d, label=False):
    for t, nm in [(0.0, 'STABILIZE'), (d['ev'][0] - d['tc'], d['ev'][1])]:
        ax.axvline(t, color='#888', lw=0.8, ls='--')
        if label:
            ax.text(t - 0.12, 0.97, nm, transform=ax.get_xaxis_transform(), fontsize=7,
                    color='#555', va='top', ha='right', rotation=90)
    ax.axvline(d['fw'] - d['tc'], color='#888', lw=0.8, ls=':')


def flight_figures(key, d, r):
    tc = d['tc']
    t, p = series(r, 'ATT', 'Pitch', tc)
    _, pd = series(r, 'ATT', 'DesPitch', tc)
    _, ro = series(r, 'ATT', 'Roll', tc)
    _, rd = series(r, 'ATT', 'DesRoll', tc)
    # ArduPilot logs tailsitter pitch in the VTOL frame (0 = hover) while VTOL control is active
    # and in the fixed-wing frame (0 = level) in between; convert to pitch from the horizon.
    fw_end = d['vt'] if d['vt'] else 1e9
    infw = (t + tc >= d['fw']) & (t + tc < fw_end)
    ph = np.where(infw, p, 90 + p)
    pdh = np.where(infw, pd, 90 + pd)
    for sw in [s for s in (d['fw'], d['vt']) if s]:
        m = (t + tc >= sw - 0.03) & (t + tc < sw + 0.12)
        ph[m] = np.nan
        pdh[m] = np.nan
    if d['ev'][1] == 'MANUAL':  # no desired attitude in MANUAL
        m = t + tc >= d['ev'][0]
        pdh[m] = np.nan
        rd = np.where(m, np.nan, rd)
    w = (t >= d['xl'][0]) & (t <= d['xl'][1])
    xlabel = 'Time from transition command [s]'

    fig, ax = plt.subplots(2, 1, figsize=(6.5, 4.4), sharex=True)
    ax[0].plot(t[w], rd[w], color=K, lw=1, ls='--', label='desired')
    ax[0].plot(t[w], ro[w], color=B, lw=1.3, label='measured')
    ax[1].plot(t[w], pdh[w], color=K, lw=1, ls='--', label='desired')
    ax[1].plot(t[w], ph[w], color=B, lw=1.3, label='measured')
    ax[0].set_ylabel('Roll [deg]')
    ax[1].set_ylabel('Pitch from horizon [deg]\n(90° = hover)')
    ax[1].set_ylim(-20, 110)
    ax[1].set_xlabel(xlabel)
    ax[0].legend(loc='upper left', bbox_to_anchor=(0, 1.18), ncol=2, fontsize=8)
    for a in ax:
        marks(a, d, label=(a is ax[0]))
    ax[0].set_xlim(*d['xl'])
    fig.tight_layout(); fig.savefig(os.path.join(OUT, key + '_att.pdf')); plt.close(fig)

    tb, al = series(r, 'BARO', 'Alt', tc)
    w = (tb >= d['xl'][0]) & (tb <= d['xl'][1])
    fig, ax = plt.subplots(figsize=(6.5, 2.4))
    ax.plot(tb[w], al[w], color=B, lw=1.4)
    marks(ax, d, True)
    ax.set_ylabel('Altitude above take-off [m]'); ax.set_xlabel(xlabel); ax.set_xlim(*d['xl'])
    fig.tight_layout(); fig.savefig(os.path.join(OUT, key + '_alt.pdf')); plt.close(fig)

    # Outputs: SERVO1 left motor, SERVO2 right motor, SERVO3 right elevon, SERVO4 left elevon.
    tr, m1 = series(r, 'RCOU', 'C1', tc)
    _, m2 = series(r, 'RCOU', 'C2', tc)
    w = (tr >= d['xl'][0]) & (tr <= d['xl'][1])
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    ax.plot(tr[w], m1[w], color=B, lw=1.1, label='left')
    ax.plot(tr[w], m2[w], color=O, lw=1.1, label='right')
    ax.axhline(1900, color='#999', lw=0.7); ax.axhline(1100, color='#999', lw=0.7)
    marks(ax, d, True)
    ax.set_ylabel('Motor command [µs]'); ax.set_ylim(1000, 2000); ax.set_xlabel(xlabel)
    ax.legend(loc='upper left', bbox_to_anchor=(0, 1.18), ncol=2, fontsize=8); ax.set_xlim(*d['xl'])
    fig.tight_layout(); fig.savefig(os.path.join(OUT, key + '_mot.pdf')); plt.close(fig)

    # Elevons normalised by servo travel: right 1200-2000 us (trim 1600, reversed), left 1500-2300 us (trim 1900).
    _, er = series(r, 'RCOU', 'C3', tc)
    _, el = series(r, 'RCOU', 'C4', tc)
    ern, eln = -(er - 1600) / 400.0, (el - 1900) / 400.0
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    ax.plot(tr[w], eln[w], color=B, lw=1.1, label='left')
    ax.plot(tr[w], ern[w], color=O, lw=1.1, label='right')
    ax.axhline(1, color='#999', lw=0.7); ax.axhline(-1, color='#999', lw=0.7)
    marks(ax, d, True)
    ax.set_ylabel('Elevon command\n[fraction of travel]'); ax.set_ylim(-1.15, 1.15); ax.set_xlabel(xlabel)
    ax.legend(loc='upper left', bbox_to_anchor=(0, 1.18), ncol=2, fontsize=8); ax.set_xlim(*d['xl'])
    fig.tight_layout(); fig.savefig(os.path.join(OUT, key + '_elv.pdf')); plt.close(fig)


def airspeed_figure(logs):
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    for key, c, lab in [('3s', B, 'Flight 1'), ('5s', O, 'Flight 2')]:
        t, v = series(logs[key], 'ARSP', 'Airspeed', FLIGHTS[key]['tc'])
        w = (t >= -5) & (t <= 8) & (v < 30)
        ax.plot(t[w], v[w], color=c, lw=1.2, label=lab)
    ax.axvline(0, color='#888', lw=0.8, ls='--')
    ax.set_xlabel('Time from transition command [s]'); ax.set_ylabel('Airspeed [m/s]'); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'airspeed_both.pdf')); plt.close(fig)


def cfd_figure():
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'cfd', 'aero_coefficients_25ms.csv'))))
    a = [float(r['alpha_deg']) for r in rows]
    fig, ax = plt.subplots(1, 3, figsize=(7, 2.4))
    for k, (col, lab) in enumerate([('CL', '$C_L$'), ('CD', '$C_D$'), ('Cm', '$C_m$')]):
        ax[k].plot(a, [float(r[col]) for r in rows], '-o', color=B, lw=1.4, ms=5)
        ax[k].set_xlabel('Angle of attack [deg]'); ax[k].set_ylabel(lab); ax[k].set_xticks(a)
    ax[2].axhline(0, color='#999', lw=0.7)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, 'aero_coeffs.pdf')); plt.close(fig)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    logs = {}
    for key, d in FLIGHTS.items():
        print('reading', d['log'])
        logs[key] = parse(os.path.join(ROOT, 'logs', d['log']))
        flight_figures(key, d, logs[key])
    airspeed_figure(logs)
    cfd_figure()
    print('figures written to', OUT)
