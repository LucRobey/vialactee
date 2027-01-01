"""Writes music/StyleRule.npz: what music/StyleSignal.py needs besides the network (the 96 bands, the family of each style, the techno rule of
style_techno.py folded into one weight per style).     PY research/analyzer_trials/style_export.py"""
import json
import librosa
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from run_style import BANDS, FRAME, SR
from style_techno import D, ELECTRONIC, FAM, FAMILIES, learn

L = [s for s in json.loads((D / "list.json").read_text(encoding="utf-8")) if s["use"] == "set"]
P, Y = np.stack([np.load(D / "answers" / f"{s['style']} {s['track']}.npz")["p"].mean(0) for s in L]), np.array([FAMILIES.index(s["style"]) for s in L])
k = (Y == 2) | (Y == 3)
z = StandardScaler().fit(np.sqrt(P[k][:, ELECTRONIC])); r = LogisticRegression(C=0.01, max_iter=5000).fit(z.transform(np.sqrt(P[k][:, ELECTRONIC])), Y[k] == 3)
w = np.zeros(400); w[ELECTRONIC] = r.coef_[0] / z.scale_; b = float(r.intercept_[0] - (r.coef_[0] * z.mean_ / z.scale_).sum())
rule = learn(P, Y); assert all((rule(p) == 3) == (w @ np.sqrt(p) + b > 0) for p in P[k])
bands = librosa.filters.mel(sr=SR, n_fft=FRAME, n_mels=BANDS, fmax=8000.0, htk=False, norm="slaney").T
np.savez_compressed("music/StyleRule.npz", bands=bands.astype(np.float32), family=FAM.astype(np.int8), w=w, b=b)
