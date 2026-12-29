"""Unsupervised beat lattice, with explicit ambiguity of bar phase."""
import numpy as np
from scipy import signal, ndimage, optimize
from scipy.io import wavfile


def track(path, bpm_range=(75, 170), meter=4):
    rate, x = wavfile.read(path)
    x = x.astype(float)
    if x.ndim == 2:
        x = x.mean(1)
    x /= abs(x).max()
    step = 200
    hop = round(rate / step)
    f,t,z = signal.stft(x, rate, nperseg=2048, noverlap=2048-hop)
    a = np.abs(z)
    spec = np.log1p(12*a/(np.percentile(a, 95, axis=1, keepdims=True)+.002))
    d = np.maximum(0, np.diff(spec, axis=1))
    bands = np.array([d[(f>=lo)&(f<hi)].mean(0) for lo,hi in
                      [(35,160),(160,2000),(2000,14000)]])
    bands /= np.percentile(bands,95,axis=1)[:,None]
    flux = bands.mean(0)
    t = (t[1:]+t[:-1])/2
    pulse = ndimage.gaussian_filter1d(flux, 2) - ndimage.gaussian_filter1d(flux, 12)
    ac = signal.correlate(pulse,pulse)[len(t)-1:]
    ac /= ac[0]
    lags = np.arange(int(60*step/bpm_range[1]), int(60*step/bpm_range[0])+1)
    score = sum(np.interp(k*lags,np.arange(len(ac)),ac)/k for k in range(1,5))
    lag = lags[score.argmax()]
    peaks = signal.find_peaks(pulse, distance=12, prominence=.07)[0]
    baseline = ndimage.gaussian_filter1d(flux, 4)
    def evaluate(q):
        period, phase = q
        lattice = np.arange(-1, int(t[-1]/period)+2)*period+phase
        return -np.interp(lattice,t,baseline,left=0,right=0).sum()
    seeds = [(k/step, j/step) for k in range(lag-1,lag+2) for j in range(k)]
    seed = min(seeds,key=evaluate)
    period,phase = optimize.minimize(evaluate, seed, method='Nelder-Mead',
                                      options={'xatol':1e-7}).x
    grid = np.arange(phase%period,t[-1],period)
    rows = []
    power = np.sum(a[(f>35)&(f<140)]**2, axis=0)[1:]
    for i,g in enumerate(grid):
        near = peaks[abs(t[peaks]-g)<.08]
        j = max(near,key=lambda j:pulse[j]*np.exp(-.5*((g-t[j])/.035)**2)) if len(near) else None
        rows.append([i,float(g),float(t[j]) if j is not None else None,
                     float(flux[j]) if j is not None else 0.,float(power[(t>=g)&(t<g+.12)].mean())])
    accents = np.array([r[3:] for r in rows])
    accents /= accents.mean(axis=0)
    bars = [float(accents[i::meter].mean()) for i in range(meter)]
    # Check the competing offbeat grid and first full bass entry independently.
    def hits(times):
        return [float(power[(t>=g)&(t<g+.12)].mean()) for g in times if g+.12<t[-1]]
    levels = np.array(hits(grid))
    strong = np.flatnonzero(levels > .5*np.percentile(levels,90))
    bass_phase = [float(np.mean(levels[strong[strong%meter==i]]))
                  if np.any(strong%meter==i) else 0. for i in range(meter)]
    first = int(strong[0]) if len(strong) else None
    return dict(bpm=60/period, period=period, lag=int(lag), ac=float(ac[lag]),
                phase=float(grid[0]), bar_scores=bars, accent_phase=int(np.argmax(bars)),
                bass_phase=bass_phase,first_bass_beat=first,
                bass_on_off_ratio=float(np.mean(levels)/np.mean(hits(grid+period/2))),
                downbeat_hypothesis=first%meter if first is not None else None,
                columns=['index','grid_s','near_onset_s','flux','low_energy'], beats=rows)

if __name__=='__main__':
    import json, sys
    result=track(sys.argv[1])
    print({k:v for k,v in result.items() if k!='beats'})
    for i,g,t,a,p in result['beats']:
        print(i,round(g*30+1,1),round(t*30+1,1) if t else '-',round(a,2),round(p*1000,2))
    with open(sys.argv[2],'w') as stream:
        json.dump(result,stream,indent=2)
