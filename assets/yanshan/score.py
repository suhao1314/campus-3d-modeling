"""追风 • 144 BPM • 60 beats • 25 seconds • instrumental and Foley."""
from pathlib import Path
import math, wave, sys
import numpy as np
from numpy import exp,sin,cos,pi
base=Path(__file__).parent
out=base/'work'/'audio'
out.mkdir(parents=True,exist_ok=True)
sr=48000
T=25
length=T*sr
rng=np.random.default_rng(20261212)
uniform=rng.uniform
P=2*pi
tracks={k:np.zeros((length,2),dtype=np.float64) for k in ('harmonies','melody','rhythm','effects')}
def pitch(n):
    return 440*2**((n-69)/12)
def wave_time(dur):
    return np.arange(round(dur*sr))/sr
def smoothstep(t):
    x=np.clip(t,0,1)
    return x*x*(3-2*x)
def shape(t,rise,release):
    return smoothstep(t/rise)*smoothstep((t[-1]-t)/release)
def noise(t,f=8000):
    # Band-limited, with a different realization for each partial.
    if f>=sr:return rng.standard_normal(len(t))
    count=math.ceil(len(t)*f/sr)+2
    return np.interp(t*f,np.arange(count),rng.standard_normal(count))
def filtered(x,low=28,high=20000,order=2):
    bins=np.fft.rfftfreq(len(x),1/sr)
    spectrum=np.fft.rfft(x)
    hp=(1+(low/np.maximum(bins,.1))**(order*2))**-.5
    lp=(1+(bins/high)**(order*2))**-.5
    return np.fft.irfft(spectrum*lp*hp,n=len(x))
def note(bus,at,x,level=1.,pan=0.):
    start=round(at*sr)
    a=max(0,-start)
    b=min(len(x),length-start)
    if a>=b:return
    g=np.array([math.sqrt(1.-pan),math.sqrt(1.+pan)])*level
    tracks[bus][start+a:start+b]+=x[a:b,None]*g[None,:]
def tom(at,f=55,level=.27,pan=0,main=False):
    t=wave_time(2.5 if main else 1.53)
    x=np.zeros_like(t)
    for k,a,d in [(1,1,4.23),(1.49,.31,5.59),(1.887,.23,7.44),(2.128,.093,8.35),(2.54,.15,9.82),(3.156,.128,10.33),(4.13,.061,14.7)]:
        phase=P*f*k*(t+.0127*(1-exp(-94*t))+.0162*(1-exp(-27*t)))
        x+=sin(phase)*a*exp(-t*d*(.78 if main else 1.35))
    x+=.235*noise(t,380)*exp(-t*21)+.132*noise(t,3200)*exp(-t*58)
    x*=shape(t,.002,.07)
    note('rhythm',at,x,level,pan)
    if main:
        sub=sin(P*(36.71*t+1.029*(1-exp(-t*22))))*exp(-t*2.31)
        note('rhythm',at+.006,sub*shape(t,.028,.23),level*.44)
def snare(at,amp,pan=0):
    t=wave_time(.63)
    skin=sin(P*183*t+.9*exp(-120*t))*exp(-t*19)+.33*sin(P*316*t)*exp(-t*19.3)
    s=.293*skin+noise(t,9700)*exp(-t*18)+.36*noise(t,16000)*exp(-t*24)
    note('rhythm',at,filtered(s,134,7000)*shape(t,.0013,.067),amp,pan)
def ticks(at,level,pan):
    t=wave_time(.194)
    x=filtered(noise(t,44100),4900,14500)*exp(-t*41)*shape(t,.001,.02)
    note('rhythm',at,x,level,pan)
def sweep(at,rise,fall,amp,pan=0.,speed=1.,airy=False):
    t=wave_time(rise+fall)
    span=t-rise
    env=np.where(span<0,(1+span/rise)**2.12,exp(-4.3*span/fall))*shape(t,.026,.097)
    for sgn in [-1,1]:
        hiss=.36*noise(t,6800*speed)+.582*noise(t,1290*speed)
        if not airy:hiss+=.88*noise(t,245*speed)
        x=filtered(hiss,84 if not airy else 725,4600 if not airy else 9300,3)*env
        note('effects',at-rise+.009*sgn,x,amp,np.clip(pan+.534*sgn,-.94,.94))
def setstone(frame,amp,f,pan):
    t=wave_time(.64)
    x=.417*noise(t,880)*exp(-28*t)+.241*noise(t,4900)*exp(-64*t)
    for k in [1,1.739,2.523,3.05,4.8]:
        x+=sin(P*f*k*t+exp(-t*50))*exp(-(16+8*k)*t)/k**.96
    y=x*shape(t,.00091,.013)
    note('effects',(frame-1)/24,y,amp,pan)
    note('effects',(frame-1)/24+.014,y,amp*.251,-pan)
def write(path,a):
    with wave.open(str(path),'wb') as stream:
        stream.setparams((2,2,sr,len(a),'NONE','NONE'))
        stream.writeframes(np.rint(np.clip(a,-1.,1.)*32767).astype('<i2').tobytes())
def hall(a,seconds,width):
    # Early wall returns and a diffuse stereo field with low-pass damping.
    stereo=np.zeros_like(a)
    for k in range(2):
        t=wave_time(seconds)
        ir=filtered(noise(t,sr),147,6500)
        ir*=exp(-5.4*t/seconds)*shape(t,.072,.15)
        ir/=np.linalg.norm(ir)
        for j in range(14):
            index=round((.022+.0092*j+uniform(-.003,.003))*sr)
            ir[index]+=uniform(.182,.377)*exp(-j*.131)*(-1 if j%4==0 else 1)
        n=1<<math.ceil(math.log2(len(ir)+len(a)-1))
        dry=width*a[:,k]+(1-width)*a[:,1-k]
        wet=np.fft.irfft(np.fft.rfft(dry,n)*np.fft.rfft(ir,n),n)
        stereo[:,k]=wet[:len(a)]
    return stereo
B=60/144
beat=lambda x:x*B
pulses=[]
def kick(q,level):
    t=wave_time(.459)
    x=sin(P*(49*t+1.846*(1-exp(-t*57))+.826*(1-exp(-t*13))))*exp(-t*9.15)
    x+=.24*filtered(noise(t,32000),1200,6900)*exp(-t*235)
    note('rhythm',beat(q),np.tanh(1.43*x)*shape(t,.0009,.03),level)
    pulses.append(beat(q))
def snap(q,level):
    snare(beat(q),.136*level)
    for sgn in [-1,1]:
        t=wave_time(.326)
        hit=sum(exp(-np.maximum(t-z,0)*198)*(t>=z) for z in (0,.011,.021,.036))
        env=(hit+.39*exp(-t*14))*shape(t,.0007,.027)
        note('rhythm',beat(q)+.004*sgn,env*filtered(noise(t,sr),790,9530),.132*level,.532*sgn)
def hihat(q,level,open=False):
    t=wave_time(.274 if open else .116)
    x=filtered(noise(t,sr),6730,14900,3)
    note('rhythm',beat(q)+uniform(-.002,.003),x*exp(-t*(16 if open else 54))*shape(t,.0005,.027),level,uniform(-.47,.47))
def bass(q,n,beats,amp):
    t=wave_time(beat(beats)+.02)
    p=P*(pitch(n)*t+.019*(1-exp(-72*t)))
    x=sin(p)+.266*sin(2*p)+.123*sin(3*p)+.09*sin(4*p)*exp(-7*t)
    note('harmonies',beat(q),np.tanh(1.31*x)*shape(t,.011,.057),amp)
def shimmer(q,notes,beats,amp):
    t=wave_time(beat(beats)+.072)
    for sign in (-1,1):
        x=np.zeros_like(t)
        for i,n in enumerate(notes):
            rate=pitch(n)*(1+sign*uniform(.0015,.0051))
            p=P*(rate*t)+uniform(0,3)+.037*sin(P*4.77*t)
            for k in range(1,11):
                x+=sin(k*p+.015*k)*k**(-1.22)*(.36+.64*exp(-k*t*1.52))
        note('harmonies',beat(q)+.006*sign,x*shape(t,.027,.095)*(.67+.33*exp(-4*t)),amp,.72*sign)
def pluck(q,n,amp,sustain=1,pan=0):
    t=wave_time(.81*sustain+.122)
    p=P*(pitch(n)*t+.046*(1-exp(-57*t)))
    x=np.zeros_like(t)
    for k in range(1,11):
        x+=(sin(p*k*(1+.000064*k*k))+.45*sin(.9978*p*k+.14)+.49*sin(1.0029*p*k-.11))*sin(pi*k*.22)*k**(-1.24)*exp(-(3.3+k*1.75)*t/sustain)
    x+=.112*filtered(noise(t,15700),480,5200)*exp(-117*t)
    y=x*shape(t,.0022,.047)
    note('melody',beat(q),y,amp,pan)
    for j in (1,2):
        note('melody',beat(q+j*.75),y,amp*.196**j,.648*(-1)**j)
def air(q,n,beats,amp):
    t=wave_time(beat(beats)+.069)
    p=P*(pitch(n)*t-.201*(1-exp(-t*61)))+.062*sin(t*34)
    x=.73*sin(p)+.37*sin(2*p+.6*sin(p)*exp(-t*8))+.086*sin(3*p)+.22*sin(1.003*p)
    x*=shape(t,.023,.084)
    note('melody',beat(q),x,amp,.09)
    note('melody',beat(q+.75),x,amp*.169,-.52)
    note('melody',beat(q+1.5),x,amp*.074,.53)
Eb=(39,[55,58,62,65])
F=(29,[53,57,60,67])
G=(31,[55,58,62,69])
Bb=(34,[53,58,62,65])
D=(38,[53,58,62,70])
bars=[Eb,F,G,Eb,Bb,G,F,Eb,F,G,D,Eb,G,F,Bb]
for i,(root,ch) in enumerate(bars):
    q=i*4
    if i<3:
        for j in range(8 if i!=2 else 6):
            ix=[0,1,2,1,3,2,1,2][j]
            pluck(q+j*.5,ch[ix]+(12 if i>0 or j%3==0 else 0),.061 if j%2==0 else .035,.68,.39*cos(j*2.35))
        for j in ([0,1.5,2.5] if i<2 else [0,1,1.5,2,2.5]):
            kick(q+j,.327 if j==0 else .216)
            bass(q+j,root,.62,.148)
        snap(q+1,.794)
        if i!=2:snap(q+3,.878)
        for j in range(12 if i==2 else 16):
            if j%2==0 or i==2:hihat(q+.25*j,.073 if j%4==2 else .036)
        continue
    if i==14:
        kick(q,.40);tom(beat(q),58,.121,.09,True)
        shimmer(q,ch+[70],3.1,.034)
        bass(q,root,2.47,.199)
        for j,v in enumerate([58,65,70,74,77,82]):pluck(q+j*.156,v,.082,1.29,.71*(j/3-1))
        continue
    if i==9:
        # Clear space for the two low running passes.
        for j in [0,1.5,2.75]:
            kick(q+j,.33);bass(q+j,root,.919,.164)
        snap(q+2,.81)
        shimmer(q,ch,3.8,.019)
        for j in range(6):hihat(q+j*.5,.047)
        continue
    for j in range(4):
        if j==3 and i in (6,10,13):continue
        kick(q+j,.384 if j else .418)
        if j%2:snap(q+j,.94)
        hihat(q+j+.5,.103,True)
        hihat(q+j+.25,.047)
        hihat(q+j+.75,.042)
    for j in [0,.75,1.5,2.5,3.25]:
        bass(q+j,root+(12 if j==3.25 else 0),.67 if j!=1.5 else .88,.188 if j!=3.25 else .132)
    for j,d,gain in [(0,1.14,1),(1.5,.57,.92),(2.25,.331,.61),(2.75,1,.843)]:
        shimmer(q+j,ch,d,.032*gain)
    if i in (6,10,13):
        for j in range(4):snare(beat(q+3+j*.25),.049+j*.024,.23*(j-1))
    for j in (0.25,1.25,2.75,3.5):
        pluck(q+j,ch[int(j)]+12,.028,.64,(-1)**int(j)*.57)
theme=[
[(0,77,1.06),(1.5,74,.44),(2,72,.41),(2.75,70,.63),(3.5,72,.42)],
[(0,74,.72),(.75,70,.48),(1.5,65,.7),(2.75,67,.36),(3.25,70,.59)],
[(0,74,.84),(1,72,.42),(1.5,74,.68),(2.5,77,.67),(3.25,79,.71)],
[(0,77,1.29),(1.5,72,1.13),(3,69,.31),(3.5,70,.42)],
[(0,70,.73),(.75,72,.43),(1.5,74,1.09),(2.75,77,.7),(3.5,79,.5)],
[(0,81,.97),(1.5,77,.72),(2.25,72,.66),(3.25,69,.64)],
[(0,70,.48),(.75,74,.54),(1.5,79,1.18),(3,77,.78)],
[(0,74,.82),(1,70,.31),(1.5,72,.6),(2.25,74,.5),(3,77,.83)],
[(0,82,1.3),(1.5,79,.61),(2.25,77,.64),(3,74,.82)],
[(0,79,1.16),(1.5,77,.43),(2,74,.48),(2.75,70,.65),(3.5,74,.48)],
[(0,72,.88),(1,69,.44),(1.5,65,.58),(2.25,67,.44),(3,69,.57)]]
for i,mel in enumerate(theme,3):
    for j,p,d in mel:
        pluck(i*4+j,p,.107 if j==0 else .09,.66+d*.41,.17*sin(j*3.1))
        if i!=9:air(i*4+j,p,d,.069 if i not in (7,8) else .054)
for j in range(6):
    snare(beat(9.75+.25*j),.045+.015*j,.148*(-1)**j)
for frame in [6,9,12,16,19,25,31,37,42,45,50,53,56,61,65,69,72,76,80,84,86,91,97,103,109]:
    setstone(frame,.099 if frame%5==1 else .072,uniform(167,441),uniform(-.63,.63))
for q,rise,fall,v in [(2.4,.28,.31,.069),(6,.32,.28,.07),(9,.42,.3,.085),(11.74,1.23,.14,.132),(12,.038,1.33,.139),(16,.36,.33,.079),(18.7,.31,.36,.159),(22,.27,.39,.066),(26,.17,.24,.064),(30,.24,.19,.062),(34,.29,.26,.092),(38,.22,.21,.062),(40,.3,.28,.101),(44,.73,.71,.13),(50,.38,.28,.099),(53.3,.24,.37,.11),(56,.5,1.29,.088)]:
    sweep(beat(q),rise,fall,v,uniform(-.31,.31),1.25,q in (6,26,34,11.74,56))
for q in (0,6,12,22,34,40,44,54):tom(beat(q),58.27,.13,.0,q in (12,44))
for q in (12,16,28,40,44,56):
    for side in (-1,1):
        t=wave_time(1.49)
        splash=filtered(noise(t,sr),4910,14500)*shape(t,.008,.28)*exp(-t*4.7)
        note('rhythm',beat(q),splash,.062,side*.74)
for j in range(7):
    t=wave_time(.153)
    note('effects',beat(38)+j*.134,filtered(noise(t,1730),119,870)*shape(t,.004,.03)*exp(-38*t),.088,-.7+j*.19)
t=wave_time(T)
fade=shape(t,.004,.88)
for name,rev,gain in [('harmonies',.116,.94),('melody',.245,.97),('rhythm',.078,1.),('effects',.157,.923)]:
    a=tracks[name]
    if name in ('harmonies','melody'):
        factor=np.ones_like(t)
        for at in pulses:
            factor-=(.49 if name=='harmonies' else .155)*exp(-np.maximum(t-at,0)*14.6)*smoothstep((t-at+.01)/.012)
        a*=factor[:,None]
    a[:]=(a+rev*hall(a,1.51 if name!='rhythm' else .694,.71))*gain
    a*=fade[:,None]
    for k in [0,1]:a[:,k]=filtered(a[:,k],29 if name in ['harmonies','rhythm'] else 77,16400)
    write(out/(name+'.wav'),a)
premix=sum(tracks.values())
song=.90*np.tanh(1.56*premix)
write(base/'追风.wav',song)
print('seconds, peak, rms',len(song)/sr,np.max(np.abs(song)),np.sqrt(np.mean(song**2)))
