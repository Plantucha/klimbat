# klimbat_nets.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""The networks of the Klimbat sleep stagers, and a loader for their weight files.

Four network types. The class bodies are the ones the fits used.

  SeqNet     the feature network: reads the table of per-epoch inputs made by the feature code
  WaveNet    the waveform network: reads one ECG lead at 128 samples a second
  UNet       the raw-seconds network: reads two to six series at one value a second
  GRUNet     the smallest EEG network: three of them are averaged

Every network gives four numbers per 30 s epoch, in the order wake, light, deep, REM. softmax() of them is the
posterior. A line is a plain mean of posteriors; README.md in this folder says which.

Needs numpy and torch. The weight files are safetensors files; this module reads them itself.
"""
import json
import math
import struct

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

CLASSES = ("wake", "light", "deep", "rem")
K = 4
EPOCH_S = 30

# ---------------------------------------------------------------- weight files

_DTYPES = {"F16": np.float16, "F32": np.float32, "F64": np.float64, "I32": np.int32, "I64": np.int64, "BOOL": np.bool_}


def read_weights(path):
    """A safetensors file -> (dict of name -> torch tensor, dict of its text metadata)."""
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        head = json.loads(f.read(n).decode("utf-8"))
        data = f.read()
    meta = head.pop("__metadata__", {})
    out = {}
    for name, d in head.items():
        a, b = d["data_offsets"]
        out[name] = torch.from_numpy(np.frombuffer(data[a:b], dtype=_DTYPES[d["dtype"]]).reshape(d["shape"]).copy())
    return out, meta


# ---------------------------------------------------------------- the feature network

class Block(nn.Module):
    def __init__(self, ch, dil, k=5, p=0.1):
        super().__init__(); self.c1 = nn.Conv1d(ch, ch, k, padding=dil * (k - 1) // 2, dilation=dil); self.c2 = nn.Conv1d(ch, ch, 1)
        self.n = nn.GroupNorm(8, ch); self.d = nn.Dropout(p)
    def forward(self, x): return x + self.c2(self.d(F.gelu(self.n(self.c1(x)))))


class SeqNet(nn.Module):
    def __init__(self, kin, ch=64):
        super().__init__(); self.stem = nn.Conv1d(kin, ch, 1)
        self.blocks = nn.Sequential(*[Block(ch, d) for d in (1, 2, 4, 8, 16, 32)])   # receptive field about 253 epochs (about 2 h)
        self.gru = nn.GRU(ch, ch, batch_first=True, bidirectional=True); self.out = nn.Linear(2 * ch, K)
    def forward(self, x):                      # x: B x T x kin
        h = self.blocks(self.stem(x.transpose(1, 2))).transpose(1, 2)
        h, _ = self.gru(h); return self.out(h)  # B x T x K logits


def prepare_inputs(table, block_columns):
    """The per-epoch input table (n x k, NaN = not measured) -> what the feature network reads (n x (k + 1 + blocks)).

    Values: NaN and infinities to 0, cut to [-8, 8]. Then `miss`, the share of the epoch's k values that are not
    measured. Then one flag per block of inputs: 1 if any value of the block is measured anywhere in the night."""
    X = np.asarray(table, np.float32)
    miss = np.isnan(X).mean(1, keepdims=True).astype(np.float32)
    pres = np.ones((X.shape[0], len(block_columns)), np.float32) * np.array(
        [[0.0 if np.isnan(X[:, cols]).all() else 1.0 for cols in block_columns]], np.float32)
    X = np.clip(np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0), -8, 8)
    return np.concatenate([X, miss, pres], 1)


def load_feature_net(path, config):
    """config = the config.json beside the weight file (inputs, input_block_columns, presence_flags)."""
    kin = len(config["inputs"]) + 1 + (len(config["input_block_columns"]) if config["presence_flags"] else 0)
    net = SeqNet(kin); net.load_state_dict(read_weights(path)[0], strict=True); return net.eval()


# ---------------------------------------------------------------- the waveform network

WAVE_FS = 128
WAVE_EP = EPOCH_S * WAVE_FS
_CHUNK = 512


class Enc(nn.Module):
    def __init__(self, ch=64):
        super().__init__()
        def cb(i, o, k, st): return nn.Sequential(nn.Conv1d(i, o, k, stride=st, padding=k // 2), nn.GroupNorm(8, o), nn.GELU())
        self.net = nn.Sequential(cb(1, 16, 9, 4), cb(16, 32, 7, 4), cb(32, 64, 7, 4), cb(64, 64, 5, 2)); self.fc = nn.Linear(128, ch)
    def forward(self, x):                       # x: N x EP -> N x ch
        h = self.net(x.unsqueeze(1)); return self.fc(torch.cat([h.mean(-1), h.amax(-1)], 1))


class WaveNet(nn.Module):
    def __init__(self): super().__init__(); self.enc = Enc(); self.seq = SeqNet(64)
    def forward(self, x):                       # x: B x T x EP -> B x T x K logits
        B, T, _ = x.shape; flat = x.reshape(B * T, -1); pad = (-B * T) % _CHUNK   # whole chunks only: one input shape for the encoder
        if pad: flat = torch.cat([flat, flat.new_zeros(pad, flat.shape[1])], 0)
        e = torch.cat([self.enc(flat[i:i + _CHUNK]) for i in range(0, B * T + pad, _CHUNK)], 0)[:B * T]
        return self.seq(e.reshape(B, T, -1))


def prepare_wave(x, fs, n_epochs, dtype=np.float32):
    """One ECG lead -> n_epochs x 3840. Non-finite to 0; resampled to 128 Hz; 0.5 Hz high-pass, zero phase; divided by
    the night's 99th percentile of the absolute value; cut to [-4, 4]. Needs scipy.
    dtype: the precision of the result. The steps run in double precision and the result is rounded once.
    reproducibility/clinic_waves.py asks for half precision, the form the scoring of the papers stored."""
    from fractions import Fraction
    from scipy.signal import butter, resample_poly, sosfiltfilt
    x = np.nan_to_num(np.asarray(x, np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    fr = Fraction(WAVE_FS) / Fraction(repr(float(fs)))
    y = resample_poly(x, fr.numerator, fr.denominator) if fr != 1 else x
    y = sosfiltfilt(butter(2, 0.5, "highpass", fs=WAVE_FS, output="sos"), y)
    q = float(np.percentile(np.abs(y), 99))
    y = np.clip(y / q, -4, 4) if q > 0 else y
    need = n_epochs * WAVE_EP
    if abs(len(y) - need) > WAVE_FS: raise ValueError(f"length {len(y)} against {need}")
    if len(y) < need: y = np.concatenate([y, np.zeros(need - len(y))])
    return y[:need].reshape(n_epochs, WAVE_EP).astype(dtype)


def load_wave_net(path):
    net = WaveNet(); net.load_state_dict(read_weights(path)[0], strict=True); return net.eval()


# ---------------------------------------------------------------- the raw-seconds network

def _ublock(ci, co, ns):
    return nn.Sequential(nn.Conv2d(ci, co, (ns, 11), padding="same"), nn.ReLU(), nn.BatchNorm2d(co),
                         nn.Conv2d(co, co, (ns, 11), padding="same"), nn.ReLU(), nn.BatchNorm2d(co))


class UNet(nn.Module):
    """ns series at one value a second, the whole night at once; one posterior per second, averaged per epoch."""
    F = [16, 32, 64, 128]; POOLS = [5, 5, 4, 4]; BOT = 256

    def __init__(self, ns, dropout=0.5):
        super().__init__()
        self.ns = ns; self.enc = nn.ModuleList(); ci = 1
        for f in self.F: self.enc.append(_ublock(ci, f, ns)); ci = f
        self.bot = _ublock(ci, self.BOT, ns); self.drop = nn.Dropout(dropout)
        self.up = nn.ModuleList(); self.dec = nn.ModuleList(); ci = self.BOT
        for f, p in zip(reversed(self.F), reversed(self.POOLS)):
            self.up.append(nn.ConvTranspose2d(ci, f, (1, p), stride=(1, p))); self.dec.append(_ublock(2 * f, f, ns)); ci = f
        self.out = nn.Conv2d(ci, K, (ns, 1))

    def forward(self, x):   # x: B x 1 x ns x L, L a multiple of 400
        skips = []
        for b, p in zip(self.enc, self.POOLS):
            x = b(x); skips.append(x); x = self.drop(F.max_pool2d(x, (1, p)))
        x = self.bot(x)
        for u, d, s in zip(self.up, self.dec, reversed(skips)):
            x = d(torch.cat([u(self.drop(x)), s], 1))
        return self.out(x)[:, :, 0, :]   # B x 4 x L logits per second


def scale_plain(x):
    """Per night: (x - mean) / spread over the measured seconds. Under 600 measured seconds: all not measured."""
    f = np.isfinite(x)
    if f.sum() < 600: return np.full_like(x, np.nan)
    m, s = x[f].mean(), x[f].std()
    return (x - m) / (s if s > 1e-6 else 1.0)


def scale_robust(x):
    """Per night: (x - median) / (1.4826 x median absolute deviation) over the measured seconds, cut to [-6, 6]."""
    f = np.isfinite(x)
    if f.sum() < 600: return np.full_like(x, np.nan)
    m = np.median(x[f]); d = 1.4826 * np.median(np.abs(x[f] - m))
    if not d > 1e-9: d = x[f].std()
    return np.clip((x - m) / (d if d > 1e-9 else 1.0), -6.0, 6.0)


def raw_posterior(net, series):
    """series: ns x seconds, already scaled per night, NaN = not measured. Returns epochs x 4 posteriors."""
    fin = np.asarray(series, np.float64); fin = np.abs(fin[np.isfinite(fin)])
    if fin.size and float(np.median(fin)) > 10:   # a scaled series has a median magnitude below 1
        raise ValueError("the series look unscaled (median magnitude %.1f): scale each night first, scale_plain or scale_robust" % float(np.median(fin)))
    sig = np.asarray(series).astype(np.float16).astype(np.float32)   # the fits kept the scaled series in half precision
    n = sig.shape[1]; L = int(math.ceil(n / 400.0) * 400)
    x = np.zeros((1, 1, net.ns, L), np.float32); x[0, 0, :, :n] = np.nan_to_num(sig, nan=0.0)
    with torch.no_grad():
        p = torch.softmax(net(torch.from_numpy(x)), 1)[0, :, :n].float().numpy()   # 4 x seconds
    ne = n // EPOCH_S
    return p[:, :ne * EPOCH_S].reshape(K, ne, EPOCH_S).mean(2).T.astype(np.float32)


def load_raw_net(path):
    w = read_weights(path)[0]
    net = UNet(ns=int(w["enc.0.0.weight"].shape[2])); net.load_state_dict(w, strict=True); return net.eval()


# ---------------------------------------------------------------- the smallest EEG network

class GRUNet(nn.Module):
    def __init__(self, nin=38, h=14):
        super().__init__(); self.g = nn.GRU(nin, h, batch_first=True, bidirectional=True); self.o = nn.Linear(2 * h, 4)
    def forward(self, x):                       # x: B x T x nin
        h, _ = self.g(x); return self.o(h)


def load_small_net(path):
    """Returns (list of three nets, input mean, input spread)."""
    w = read_weights(path)[0]; nets = []
    for i in range(3):
        st = {k[len("net%d." % i):]: v for k, v in w.items() if k.startswith("net%d." % i)}
        net = GRUNet(nin=int(st["g.weight_ih_l0"].shape[1]), h=int(st["g.weight_hh_l0"].shape[1]))
        net.load_state_dict(st, strict=True); nets.append(net.eval())
    return nets, w["input_mean"].numpy(), w["input_spread"].numpy()


def small_net_posterior(nets, mean, spread, inputs):
    """inputs: epochs x 38 (the 35 EEG columns, the position in the night, miss, present). Returns epochs x 4."""
    x = torch.from_numpy(((np.asarray(inputs, np.float32) - mean) / spread).astype(np.float32))[None]
    with torch.no_grad():
        return torch.stack([torch.softmax(n(x)[0].double(), -1) for n in nets]).mean(0).numpy().astype(np.float32)


# ---------------------------------------------------------------- helpers

def posterior(net, x):
    """softmax of a feature or waveform network on one night (x: epochs x columns). Returns epochs x 4."""
    with torch.no_grad():
        return torch.softmax(net(torch.from_numpy(np.asarray(x, np.float32))[None]), -1)[0].numpy()


def posterior_batch(net, nights):
    """softmax of a feature network on several nights scored TOGETHER (a list of epochs x columns arrays).

    The nights are padded with zero rows to the longest one. The padding changes the output for the other nights,
    because the normalisation layers and the recurrent layer read the padded rows too. The feature networks of the
    heart, strap and oximeter lines were scored this way for the papers, in batches of 32 nights in file-name order;
    see README.md in this folder. Returns a list of epochs x 4 arrays."""
    T = max(len(x) for x in nights); X = np.zeros((len(nights), T) + np.asarray(nights[0]).shape[1:], np.float32)
    for b, x in enumerate(nights): X[b, :len(x)] = x
    with torch.no_grad(): P = torch.softmax(net(torch.from_numpy(X)), -1).numpy()
    return [P[b, :len(x)] for b, x in enumerate(nights)]


def posterior_padded(net, x, padded_epochs):
    """softmax of a feature network on one night, scored as it was inside a batch whose longest night had
    padded_epochs epochs. A night's output depends on that length only, not on which nights shared the batch.
    scoring-batches.json lists the length of every batch of the papers' scoring; see batch_of."""
    x = np.asarray(x, np.float32)
    if int(padded_epochs) < len(x): raise ValueError("padded_epochs %d is below the night's own %d epochs: not its batch" % (int(padded_epochs), len(x)))
    X = np.zeros((1, int(padded_epochs), x.shape[1]), np.float32); X[0, :len(x)] = x
    with torch.no_grad(): return torch.softmax(net(torch.from_numpy(X)), -1)[0, :len(x)].numpy()


def batch_of(k, line):
    """Padded length of the batch of clinic night k (0-based, records sorted by name); line is one entry of
    scoring-batches.json, e.g. json.load(open("scoring-batches.json"))["lines"]["heart feature networks"].
    The strap entry holds one such entry per file: pass ["lines"]["strap feature networks"]["s1-f0"] for the file s1-f0."""
    return line["padded_epochs_per_batch"][(k + line["nights_ahead_in_the_first_batch"]) // 32]


def measured_table(table, names):
    """Which epochs of a per-epoch input table hold a measured value of their own: one True or False per epoch.

    names = the "inputs" list of the config.json beside the weight file. Columns that describe other epochs (names
    with "@±" or "-ctx"), the position in the night, the coverage columns and a column of the measured share of the
    epoch (name ends in ".meas") do not count: they hold a value in an epoch where the sensor gave nothing. This is the rule of measured() in the formula evaluators."""
    own = [j for j, n in enumerate(names) if "@±" not in n and "-ctx" not in n and n != "time_of_night" and "coverage" not in n and not n.endswith(".meas")]
    return np.isfinite(np.asarray(table, np.float32)[:, own]).any(1)


def measured_series(series, per_epoch=EPOCH_S):
    """Which epochs of raw series hold a measured value: one True or False per epoch.

    series: ns x samples, or one series; NaN = not measured; before or after the scaling. per_epoch = samples in
    an epoch: 30 for the raw-seconds networks, 30 x the sampling rate for the ECG lead of the waveform network.
    Give the lead as recorded, BEFORE prepare_wave, which turns NaN into 0. A recording that stores a number
    during a drop-out (zeros, or the last value) is not seen as a drop-out here."""
    f = np.isfinite(np.atleast_2d(np.asarray(series, np.float64))).any(0); n = int(per_epoch); ne = f.size // n
    return f[:ne * n].reshape(ne, n).any(1)


def stages(p, measured=None):
    """Posterior (epochs x 4) -> one letter per epoch: W wake, L light, D deep, R REM.

    measured (optional, one True or False per epoch): an epoch that is False gets "-", not scored. For a line of
    several members give the epochs in which ANY member's input was measured (measured_table and measured_series,
    joined with "or")."""
    s = ["WLDR"[k] for k in np.asarray(p).argmax(1)]
    if measured is not None:
        m = np.asarray(measured, bool)
        if len(m) != len(s): raise ValueError("measured has %d epochs, the posterior has %d" % (len(m), len(s)))
        s = [c if ok else "-" for c, ok in zip(s, m)]
    return "".join(s)


def deep_minutes(p, measured=None, summed=False):
    """Posterior (epochs x 4) -> minutes of deep sleep of the night.

    summed=False: 0.5 x the number of epochs whose stage is deep (the count).
    summed=True:  0.5 x the sum of the deep probability over the epochs; no decision is made for any single epoch.

    The EEG line reports summed=True and gives the count beside it: on the 994 clinic nights its mean error is 22.3
    minutes from the sum and 23.3 from the count. Every other line and the smallest EEG network report the count.
    For the smallest EEG network the sum is the worse of the two (benchmarks/n3-duration/README.md). The stages do
    not change with this choice.

    measured: as in stages(). An epoch that is False is not scored and adds nothing."""
    p = np.asarray(p, np.float64)
    m = np.ones(len(p), bool) if measured is None else np.asarray(measured, bool)
    if len(m) != len(p): raise ValueError("measured has %d epochs, the posterior has %d" % (len(m), len(p)))
    return EPOCH_S / 60.0 * float(p[m, 2].sum() if summed else (p[m].argmax(1) == 2).sum())
