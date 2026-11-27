import numpy as np, sys, wave
SR=44100
def note(f,t,env): return np.sin(2*np.pi*f*t)*env
def mtof(m): return 440*2**((m-69)/12)
def track(dur, root, bpm, seed, out):
    rng=np.random.default_rng(seed); n=int(dur*SR); x=np.zeros((n,2))
    beat=60/bpm; bar=beat*4
    prog=[[0,3,7,10],[-4,0,3,7],[3,7,10,14],[-2,2,5,9]]  # i7 VI III VII
    t_all=np.arange(n)/SR
    # pads
    for b in range(int(dur/bar)+1):
        st=b*bar; ch=prog[b%4]
        L=int(bar*SR); i0=int(st*SR); i1=min(n,i0+L)
        if i0>=n: break
        t=np.arange(i1-i0)/SR
        env=np.minimum(1,t/0.4)*np.minimum(1,(bar-t)/0.3)
        for k,iv in enumerate(ch):
            f=mtof(root+12+iv)
            s=0.06*(note(f,t,env)+0.3*note(2*f*1.002,t,env)+0.15*note(3*f,t,env))
            pan=0.3+0.4*(k/3)
            x[i0:i1,0]+=s*(1-pan); x[i0:i1,1]+=s*pan
        # bass
        bf=mtof(root-12+ch[0])
        for q in [0,2.5]:
            j0=int((st+q*beat)*SR); j1=min(n,j0+int(beat*1.4*SR))
            if j0>=n: continue
            tt=np.arange(j1-j0)/SR; e=np.exp(-tt*2.2)*np.minimum(1,tt/0.01)
            s=0.22*np.tanh(1.5*note(bf,tt,e)); x[j0:j1]+=s[:,None]
    # drums
    nb=int(dur/beat)+1
    for i in range(nb):
        st=i*beat; j0=int(st*SR)
        if j0>=n: break
        if i%2==0:
            L=int(0.3*SR); j1=min(n,j0+L); tt=np.arange(j1-j0)/SR
            f=50+70*np.exp(-tt*30); k=0.5*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*9); x[j0:j1]+=k[:,None]
        else:
            L=int(0.2*SR); j1=min(n,j0+L); tt=np.arange(j1-j0)/SR
            sn=0.12*rng.standard_normal(j1-j0)*np.exp(-tt*18); x[j0:j1]+=sn[:,None]
        for h in [0,0.5]:
            h0=int((st+h*beat)*SR); h1=min(n,h0+int(0.05*SR))
            if h0>=n: continue
            tt=np.arange(h1-h0)/SR; hn=rng.standard_normal(h1-h0); hn=np.diff(np.concatenate([[0],hn]))
            x[h0:h1,0]+=0.035*hn*np.exp(-tt*60); x[h0:h1,1]+=0.03*hn*np.exp(-tt*60)
    # fades
    fi=int(0.5*SR); fo=int(1.8*SR)
    x[:fi]*=np.linspace(0,1,fi)[:,None]; x[-fo:]*=np.linspace(1,0,fo)[:,None]
    x=np.tanh(x*1.2); x/=np.max(np.abs(x))/0.85
    with wave.open(out,'w') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype('<i2').tobytes())
dur=float(sys.argv[1]); root=int(sys.argv[2]); bpm=float(sys.argv[3]); seed=int(sys.argv[4]); track(dur,root,bpm,seed,sys.argv[5])
