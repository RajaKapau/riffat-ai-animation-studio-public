"""Read stereo WAV, a frame map, source armature samples and world correction deltas.
Use python beat_audit.py ROOT 'waw 2.wav' B.npz beats.json. No asset writes.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d


def flux(y, rate, fps):
    """Global and low-frequency positive log spectral flux, 2.5 ms hop."""
    n = round(rate * 2048 / 48000)
    hop = round(rate * .0025)
    hz, time, z = signal.stft(y, rate, nperseg=n, noverlap=n-hop)
    logspec = np.log1p(500 * abs(z))
    delta = np.diff(logspec, axis=1)
    def channel(band):
        power = np.maximum(delta[hz <= band], 0).sum(0)
        if power.max() == 0:
            raise ValueError("no measurable onsets")
        return power / power.max()
    return 1 + time[1:] * fps, channel(20000), channel(130)


def pulses(frames, strength, fps, bpm_range=(90, 145)):
    """Infer a plausible quarter grid in a tempo range. Distinguish it from onsets."""
    ac = signal.correlate(strength-strength.mean(), strength-strength.mean())[len(frames)-1:]
    spacing = frames[1]-frames[0]
    bpm = 60*fps/(np.arange(1,len(ac))*spacing)
    lags = np.where((bpm >= bpm_range[0]) & (bpm <= bpm_range[1]))[0]+1
    lag = lags[ac[lags].argmax()]
    period = lag * spacing
    peaks = signal.find_peaks(strength, distance=round(.07*fps/spacing), prominence=.05)[0]
    strong = peaks[strength[peaks] >= .25]
    if len(strong) < 6:
        raise ValueError("too few accents for a stable grid")
    x = frames[strong]
    w = strength[strong]
    start = x[np.argmax(w)]
    # Assign events to the most coherent strong-pulse phase, ignoring subdivisions.
    for _ in range(4):
        indices = np.rint((x-start)/period)
        keep = abs(x-start-indices*period) < .18*period
        period, start = np.polyfit(indices[keep], x[keep], 1, w=w[keep])
    grid = np.arange(np.ceil((1-start)/period), np.floor((frames[-1]-start)/period)+1)*period+start
    return grid, peaks, float(60*fps/period), float(ac[lag]/ac[0])


def gesture(cache, action, shot, fps, head=8, hip=3, arms=((162,166),(225,229))):
    """Estimate center motion in world space without taking derivatives across cuts."""
    with np.load(cache) as src, np.load(action) as edit:
        if not np.array_equal(edit['shot'],shot):
            raise ValueError('mismatched timeline')
        xyz = (src['root'][:,None] @ src['pose'])[:,:,:3,3].copy()
        for anchor, wrist in arms:
            j = list(edit['joints']).index(anchor)
            vector = xyz[:,wrist] - xyz[:,anchor]
            xyz[:,wrist] = xyz[:,anchor] + np.einsum('fij,fj->fi', edit['delta'][:,j], vector)
    wrists = xyz[:,[w for a,w in arms]]
    def speed(x):
        return fps * np.linalg.norm(np.gradient(gaussian_filter1d(x,1,axis=0),axis=0),axis=-1)
    out = []
    for i in np.unique(shot):
        frame = np.flatnonzero(shot == i)
        if (np.diff(frame) != 1).any():
            raise ValueError('shot id must identify a continuous segment')
        hand = speed(wrists[frame]-xyz[frame,head,None]).max(1)
        nod = speed(xyz[frame,head]-xyz[frame,hip])
        def events(series):
            ids = signal.find_peaks(series,distance=max(1,round(fps*.24)))[0]
            return [[int(frame[p])+1,round(float(series[p]),3)] for p in sorted(ids[np.argsort(series[ids])[-4:]])]
        out.append(dict(first=int(frame[0])+1,last=int(frame[-1])+1,
                        wrist_vs_head_m_s=events(hand),head_vs_hip_m_s=events(nod)))
    loop = xyz[:,head]  # head pivot, not a point on the face
    seam = np.r_[np.linalg.norm(loop[-1]-loop[0]), np.linalg.norm(wrists[-1]-wrists[0],axis=1)]
    return out, (seam*1000).round(1).tolist()


def build(root, wav, action, phrases):
    timeline = json.loads((root/'timeline.json').read_text())
    fps = float(timeline['turns']['fps'])
    shot = np.array(timeline['shot'])
    n = len(shot)
    rate, x = wavfile.read(wav)
    if x.dtype != np.int16:
        raise ValueError('Use 16-bit signed PCM')
    x = x.astype(np.float32) / 32768
    y = x.mean(axis=1) if x.ndim == 2 else x
    pad = round(n*rate/fps) - len(y)
    if abs(pad) > rate/fps:
        raise ValueError('check audio length against frame map')
    frames, strength, bass = flux(y,rate,fps)
    grid, peaks, bpm, ac = pulses(frames,strength,fps)
    cut = np.flatnonzero(np.diff(shot))+2
    old = np.array(timeline['music']['beats'])
    strong = peaks[strength[peaks] >= .6]
    nearest = lambda x,t: x[np.argmin(abs(x-t))]
    cuts = []
    for f in cut:
        # Locate a distinct attack in the vicinity of the edit. Use the low
        # frequency attack only when broadband attacks are missing nearby.
        ix = np.where((frames >= f - 1) & (frames <= f + .16*fps))[0]
        event = ix[np.argmax(strength[ix])]
        band = '0-20000'
        if strength[event] < .35:
            event = ix[np.argmax(bass[ix])]
            band = '0-130'
        at = frames[event]
        cuts.append(dict(cut=int(f),previous_grid=int(nearest(old,f)),previous_error=int(f-nearest(old,f)),
                         refit_error=round(float(f-nearest(grid,f)),3),band_hz=band,
                         attack=round(float(at),3),accent=round(float(at)),
                         offset_cut_to_attack=round(float(f-at),3)))
    phrase_stats = []
    for a,b in zip(phrases,phrases[1:]+[n+1]):
        u=x[round((a-1)*rate/fps):round((b-1)*rate/fps)]
        phrase_stats.append(dict(first=a,last=b-1,rms=round(float(np.sqrt(np.mean(u*u))),4)))
    gesture_events, loop = gesture(root/'pose.npz',action,shot,fps)
    return dict(fps=fps,frames=n,sample_rate=rate,source_samples=len(y),pad_samples=pad,
                wav_sha256=hashlib.sha256(wav.read_bytes()).hexdigest(),
                bpm=round(bpm,3),normalized_acf=round(ac,3),
                grid=grid.round(3).tolist(),beats=np.rint(grid).astype(int).tolist(),
                attacks=[dict(frame=round(float(frames[i]),3),flux=round(float(strength[i]),3)) for i in strong],
                cuts=cuts,transition_peaks=[ev['accent'] for ev in cuts],
                phrases=phrase_stats,motion=gesture_events,loop_head_left_right_mm=loop)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    for key in ('root','wav','action','output'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--phrases',nargs='+',type=int,default=[1,77,100,194,327,343,453,539])
    a = cli.parse_args()
    result = build(a.root, a.wav, a.action, a.phrases)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
