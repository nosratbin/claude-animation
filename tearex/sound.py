"""All music and sound effects, made from maths: nothing is downloaded, so nothing can get a copyright claim."""
import re, numpy as np
from scipy import signal
SR = 48000
rng = np.random.default_rng(4)
tt=lambda d: np.arange(int(d*SR))/SR
def f(x,a,b=None,k='low'): return signal.sosfilt(signal.butter(2,[a,b] if b else a,'band' if b else k,fs=SR,output='sos'),x)
nz=lambda d: rng.standard_normal(int(d*SR)); nm=lambda x: x/(np.abs(x).max()+1e-9)
def sw(a,b,d,p=1): t=tt(d); return np.sin(2*np.pi*np.cumsum(b+(a-b)*np.exp(-t/d*5*p))/SR)
def put(buf,x,t,g=1):
    i=int(t*SR); n=min(len(x),len(buf)-i)
    if n>0 and i>=0: buf[i:i+n]+=x[:n]*g
def verb(x,d=.8,m=.18): ir=f(nz(d),3500)*np.exp(-tt(d)*6/d); ir/=np.sqrt((ir**2).sum()); return x+m*signal.fftconvolve(x,ir)[:len(x)]
note=lambda m:440*2**((m-69)/12)
def pluck(m,d=.35): t=tt(d); q=note(m); return (np.sin(2*np.pi*q*t)+.5*np.sin(4*np.pi*q*t)*np.exp(-t*10)+.25*np.sin(6*np.pi*q*t)*np.exp(-t*18))*np.exp(-t*11)
def tok(d=.16,p=1.,**_): t=tt(d); return nm(np.sin(2*np.pi*820*p*t)*np.exp(-t*55)+.7*np.sin(2*np.pi*1330*p*t)*np.exp(-t*80)+.5*np.sin(2*np.pi*240*p*t)*np.exp(-t*38)+.3*f(nz(d),1500)*np.exp(-t*220))

def rhodes(m,d=1.): t=tt(d); q=note(m); return np.sin(2*np.pi*q*t+1.6*np.exp(-t*5)*np.sin(2*np.pi*q*t))*np.exp(-t*2.6)*np.minimum(1,t/.004)*(1+.15*np.sin(2*np.pi*5*t))
def lounge(dur=8,at=0,**_):
    x=np.zeros(int((dur+2)*SR)); b=60/104; ch=[[53,60,64,67,69],[55,59,65,69,71],[52,59,62,67,71],[57,60,64,67,71]]; mel=[76,None,74,72,None,69,72,None,74,None,71,69,None,67,None,None,74,None,71,67,None,66,67,None,72,None,71,67,None,64,None,None]; k=0
    while k*b/2<dur:
        t=k*b/2; c=ch[(k//8)%4]
        if k%8 in(0,3,6): [put(x,rhodes(m,.9),t,.13) for m in c[1:]]
        if k%8 in(0,3,4,7): put(x,np.sin(2*np.pi*note(c[0]-12)*tt(.4))*np.exp(-tt(.4)*5),t,.42)
        if mel[k%32]: put(x,rhodes(mel[k%32]+12,.6),t,.17)
        put(x,nm(f(nz(.05),5000,10000))*np.exp(-tt(.05)*70),t,.05 if k%2 else .03)
        if k%8 in(2,5): put(x,tok(p=1.6),t,.09)
        k+=1
    x=x[:int(dur*SR)]; x[-3000:]*=np.linspace(1,0,3000); return verb(x,1.0,.2)*.75
def organ(dur=6,**_):
    x=np.zeros(int((dur+1)*SR)); ch=[[45,57,60,64],[41,57,60,65],[43,55,59,62],[40,56,59,64]]; mel=[72,71,69,68]
    for i in range(int(dur/1.55)+1):
        t=tt(1.7); e=np.minimum(1,t/.06)*np.minimum(1,(1.7-t)/.15)
        for m in ch[i%4]+[mel[i%4]]: q=note(m); put(x,sum(np.sin(2*np.pi*q*h*t*(1+.0008*j))/(h**.9) for h in(1,2,3,4,6) for j in(-1,1))*e,i*1.55,.045)
    x=x[:int(dur*SR)]; x[-1500:]*=np.linspace(1,0,1500); return verb(x,2.4,.4)*.9
def tension(dur=3,**_): t=tt(dur); u=t/dur; return f(sum(signal.sawtooth(2*np.pi*q*t*(1+.02*u)) for q in(110,116.5,220.7,233)),500+0,k='low')*u**.7*.13*np.minimum(1,(dur-t)/.02)
def heart(dur=2,**_):
    x=np.zeros(int((dur+.5)*SR)); i=0
    while i*.62<dur-.2: put(x,sw(90,42,.16)*np.exp(-tt(.16)*22),i*.62,1); put(x,sw(80,40,.16)*np.exp(-tt(.16)*26),i*.62+.17,.7); i+=1
    return x*.95
def piano(dur=4,**_):
    x=np.zeros(int((dur+2)*SR)); b=.36
    for i,m in enumerate([69,72,76,72,65,69,72,69,64,68,71,68,64,68,71,76]):
        if i*b<dur: put(x,rhodes(m,1.4),i*b,.34)
    x=x[:int(dur*SR)]; x[-6000:]*=np.linspace(1,0,6000); return verb(x,1.6,.35)
def pop(d=.12,**_): t=tt(d); return np.sin(2*np.pi*np.cumsum(420+1500*t/d)/SR)*np.exp(-t*26)*.7
def crunch(d=.24,**_):
    x=np.zeros(int(d*SR)); [put(x,nm(f(nz(.02),1200,7500))*np.exp(-tt(.02)*180),abs(rng.normal(0,.05)),.3+.6*rng.random()) for _ in range(20)]; return nm(x)*.62
def slide(d=.35,**_): t=tt(d); return nm(f(nz(d),700,3200))*np.sin(np.pi*t/d)*.32+clink(d)*.4
def clink(d=.4,**_): t=tt(d); return (np.sin(2*np.pi*2900*t)+.6*np.sin(2*np.pi*4310*t))*np.exp(-t*24)*.4
def whoosh(d=.35,**_): t=tt(d); return nm(f(nz(d),350,2600)*np.sin(np.pi*t/d)**2)*.42
def buzzer(d=.5,**_): t=tt(d); return np.tanh((signal.square(2*np.pi*155*t)+signal.square(2*np.pi*163*t))*.7)*np.minimum(1,(d-t)/.02)*.36
def ding(d=1.,**_): t=tt(d); return (np.sin(2*np.pi*1568*t)+.5*np.sin(2*np.pi*3136*t)+.4*np.sin(2*np.pi*2349*t))*np.exp(-t*5)*.3
def scribble(d=.36,**_): t=tt(d); return nm(f(nz(d),2500,7000)*(.4+.6*np.abs(np.sin(2*np.pi*7*t))))*.3
def drip(d=.2,**_): t=tt(d); return np.sin(2*np.pi*np.cumsum(700+1400*np.exp(-t*40))/SR)*np.exp(-t*20)*.4
def bell(d=3.,**_): t=tt(d); return nm(sum(g*np.sin(2*np.pi*q*t)*np.exp(-t*k) for q,g,k in[(196,1,1.2),(233,.7,1.6),(392,.8,2),(494,.4,2.6),(784,.35,4)]))*.6
def sob(dur=3,**_):
    x=np.zeros(int((dur+.6)*SR)); i=0
    while i*.78+.2<dur: 
        t=tt(.34); q=290-70*t/.34+14*np.sin(2*np.pi*9*t); y=f(signal.sawtooth(2*np.pi*np.cumsum(q)/SR),500,1500)*np.sin(np.pi*t/.34)**.6; put(x,nm(y),i*.78+.15,.2); put(x,nm(f(nz(.16),900,3000))*np.sin(np.pi*tt(.16)/.16),i*.78+.55,.1); i+=1
    return x
def pat(d=.18,**_): return sw(170,70,d)*np.exp(-tt(d)*28)*.8+nm(f(nz(d),1200))*np.exp(-tt(d)*50)*.3
def cut(d=.3,**_): t=tt(d); return nm(f(nz(d),1500,6000)*np.sin(2*np.pi*(9+20*t)*t))*np.exp(-t*9)*.4
def creak(d=.4,**_): t=tt(d); im=np.diff(np.floor(np.cumsum(28+50*t)/SR),prepend=0); return nm(sum(f(im,q*.97,q*1.03) for q in(420,760,1250)))*.42
def gasp(d=.4,**_): t=tt(d); return nm(f(nz(d),900,4200))*np.sin(np.pi*np.minimum(1,t/d))**1.4*.36+np.sin(2*np.pi*np.cumsum(500+500*t/d)/SR)*np.sin(np.pi*t/d)*.09
def music(dur=8,**_):
    x=np.zeros(int((dur+.5)*SR)); b=60/126; ch=[[60,64,67],[57,60,64],[65,69,72],[55,59,62]]; mel=[79,None,76,79,81,None,79,76,77,None,81,77,74,79,78,74]
    k=0
    while k*b/2<dur:
        t=k*b/2; c=ch[(k//8)%4]
        if k%2==0: put(x,pluck(c[0]-24,.4),t,.75)
        else: [put(x,pluck(m,.16),t,.23) for m in c]
        m=mel[k%16]
        if m: put(x,pluck(m,.3),t,.34)
        if k%4==2: put(x,nm(f(nz(.08),1800,7000))*np.exp(-tt(.08)*60),t,.14)
        k+=1
    x=x[:int(dur*SR)]; x[-2000:]*=np.linspace(1,0,2000); return verb(x,.6,.12)*.42
def beat(dur=3.6,**_):
    x=np.zeros(int((dur+1)*SR)); b=60/150; k=0
    while k*b/4<dur:
        t=k*b/4
        if k%4==0 or k%8==3: put(x,np.tanh(sw(190,46,.26,2)*2.4)*np.exp(-tt(.26)*9),t,.9)
        if k%8==4: put(x,nm(f(nz(.2),900,6000))*np.exp(-tt(.2)*18),t,.5)
        put(x,nm(f(nz(.04),6000,11000))*np.exp(-tt(.04)*90),t,.1)
        if k%2==0:
            m=[33,33,36,33,31,31,38,36][(k//2)%8]; u=tt(b/2); y=signal.sawtooth(2*np.pi*note(m)*u)+signal.sawtooth(2*np.pi*note(m)*1.006*u)+signal.square(2*np.pi*note(m+12)*u)*.5; put(x,np.tanh(f(y,1500)*1.6)*np.minimum(1,(u[-1]-u)/.01)*.42,t)
        k+=1
    return x[:int(dur*SR)]*.62
def crack(d=.4,**_):
    x=np.zeros(int(d*SR)); [put(x,tok(p=.4+.7*rng.random()),abs(rng.normal(0,.07)),.4+.5*rng.random()) for _ in range(9)]; return nm(x+.5*nm(f(nz(d),700,5000))*np.exp(-tt(d)*22))*.6
def crash(d=1.4,**_):
    x=nm(f(nz(d),2200))*np.exp(-tt(d)*3)*.6; [put(x,tok(p=.3+.6*rng.random()),rng.random()*.9,.5) for _ in range(34)]; return x*.75
def thud(d=.6,**_): return (sw(120,38,d,1.6)*np.exp(-tt(d)*7)+.4*nm(f(nz(d),900))*np.exp(-tt(d)*16))*.95
def alarm(dur=2,**_): t=tt(dur); return signal.square(2*np.pi*980*t)*((t*4%1)<.5)*((t*16%1)<.6)*.1
def buzz(d=.6,**_): t=tt(d); return np.tanh((signal.square(2*np.pi*140*t)+signal.square(2*np.pi*148*t))*.7)*np.minimum(1,(d-t)/.02)*.3
def click(d=.06,**_): return nm(f(nz(d),1800,8000))*np.exp(-tt(d)*120)*.5
def chime(d=.9,**_):
    x=np.zeros(int(d*SR)); [put(x,pluck(m,.5),i*.09,.3) for i,m in enumerate([76,81,88])]; return x
def servo(dur=.4,**_): t=tt(dur); return f(signal.sawtooth(2*np.pi*np.cumsum(240+520*np.sin(np.pi*t/dur))/SR),500,3500)*np.sin(np.pi*t/dur)**.4*.2
def clunk(d=.3,**_): t=tt(d); return nm(np.sin(2*np.pi*240*t)*np.exp(-t*32)+.7*np.sin(2*np.pi*1100*t)*np.exp(-t*28)+f(nz(d),2500)*np.exp(-t*160)*.5)*.6
def zipb(dur=.3,**_): t=tt(dur); return nm(f(nz(dur),1500,6500))*(.5+.5*np.sign(np.sin(2*np.pi*(60+140*t/dur)*t)))*.3
def engine(dur=1,**_): t=tt(dur); q=48+26*np.minimum(1,t/.6); return np.tanh((signal.sawtooth(2*np.pi*np.cumsum(q)/SR)+.5*signal.sawtooth(2*np.pi*np.cumsum(q*1.5)/SR)))*np.minimum(1,t/.05)*np.minimum(1,(dur-t)/.05)*.2
def scrub(dur=.8,**_): t=tt(dur); return nm(f(nz(dur),2500,8000))*np.abs(np.sin(2*np.pi*7.3*t))*.26
def swish(d=.2,**_): t=tt(d); return nm(f(nz(d),1200,5000)*np.sin(np.pi*t/d)**2)*.3
def ting(d=1.,**_): t=tt(d); return (np.sin(2*np.pi*3136*t)+.5*np.sin(2*np.pi*4699*t))*np.exp(-t*6)*.24
def honk(dur=.8,**_): t=tt(dur); return np.tanh((signal.sawtooth(2*np.pi*349*t)+signal.sawtooth(2*np.pi*440*t)+signal.square(2*np.pi*349*t)*.5)*.8)*np.minimum(1,t/.01)*np.minimum(1,(dur-t)/.04)*.42
def cannon(d=.8,**_): t=tt(d); return np.tanh(sw(240,45,d,2.4)*2.4)*np.exp(-t*6)+nm(f(nz(d),900))*np.exp(-t*14)*.5
def splat(d=.5,**_): t=tt(d); return nm(f(nz(d),1400))*np.exp(-t*15)*.8+sw(180,70,d)*np.exp(-t*14)*.6
def screech(d=.6,**_): t=tt(d); return f(signal.sawtooth(2*np.pi*np.cumsum(1150-350*t/d+40*np.sin(2*np.pi*31*t))/SR)+.4*nz(d),800,3800)*np.sin(np.pi*np.minimum(1,t/d))**.5*.16
def hush(d=1.3,**_): t=tt(d); return np.sin(2*np.pi*3900*t)*(np.sin(2*np.pi*28*t)>0)*((t%.5)<.25)*.05
def coin(d=.5,**_): t=tt(d); return (np.sin(2*np.pi*1319*t)*(t<.08)+np.sin(2*np.pi*1760*t)*(t>=.08))*np.exp(-np.maximum(0,t-.08)*9)*.24
def kaching(d=.9,**_): t=tt(d); return clunk(.3).tolist()and np.pad(clunk(.3),(0,int(d*SR)-len(clunk(.3))))*.8+(np.sin(2*np.pi*2637*t)+np.sin(2*np.pi*3520*t))*np.exp(-t*7)*(t>.09)*.17
def thunder(d=1.6,**_): t=tt(d); return nm(f(nz(d),160)*(.5+.5*rng.random()))*np.exp(-t*2.4)*.8+sum(signal.sawtooth(2*np.pi*q*t) for q in(98,104,196,208))*np.exp(-t*4)*.07
def reveal(d=1.4,**_):
    x=np.zeros(int((d+.6)*SR)); [put(x,rhodes(m,1.2),i*.05,.3) for i,m in enumerate([53,60,65,69,72,77])]; return verb(x,1.2,.3)
def snore(dur=1.2,**_):
    x=np.zeros(int((dur+.3)*SR)); i=0
    while i*.95<dur: t=tt(.6); y=f(signal.sawtooth(2*np.pi*(52+16*t)*t)*(.6+.4*np.sin(2*np.pi*23*t))+.5*nz(.6),110,900)*np.sin(np.pi*t/.6); put(x,nm(y),i*.95,.42); t=tt(.28); put(x,np.sin(2*np.pi*np.cumsum(900-300*t/.28)/SR)*np.sin(np.pi*t/.28),i*.95+.62,.12); i+=1
    return x
def lull(dur=6,**_):
    x=np.zeros(int((dur+2)*SR)); b=.42
    for i,m in enumerate([72,76,79,76,74,77,81,77,71,74,79,74,72,76,79,84]*3):
        if i*b<dur: put(x,rhodes(m,1.3),i*b,.2); 
        if i%4==0 and i*b<dur: put(x,rhodes([48,53,55,48][(i//4)%4],1.7),i*b,.3)
    x=x[:int(dur*SR)]; return verb(x,1.4,.3)

def pour(dur=1.,**_):
    t=tt(dur); x=nm(f(nz(dur),500,3800))*.16
    for _ in range(int(dur*34)): put(x,np.sin(2*np.pi*np.cumsum((500+900*rng.random())*(1+2.2*tt(.07)/.07))/SR)*np.exp(-tt(.07)*42),rng.random()*max(.05,dur-.1),.24)
    return x*np.minimum(1,t/.08)*np.minimum(1,(dur-t)/.1)
def sizzle(dur=1.,**_): t=tt(dur); return nm(f(nz(dur),3500,9500))*(.6+.4*np.sin(2*np.pi*3*t))*np.minimum(1,t/.15)*np.minimum(1,(dur-t)/.15)*.17
def stirs(dur=1.,**_):
    x=np.zeros(int(dur*SR)); i=0
    while i*.27<dur-.25: put(x,nm(f(nz(.24),400,1700))*np.sin(np.pi*tt(.24)/.24)**2,i*.27,.24); put(x,tok(p=.62),i*.27+.1,.22); i+=1
    return x
def squish(d=.36,**_): t=tt(d); q=np.cumsum(170+260*np.abs(np.sin(2*np.pi*3.2*t)))/SR; return nm(f(signal.sawtooth(2*np.pi*q)*.5+nz(d),250,1700)*np.sin(np.pi*t/d)**.7*(.5+.5*np.sin(2*np.pi*24*t)))*.55
def curdle(dur=1.2,**_):
    x=np.zeros(int((dur+.3)*SR)); [put(x,np.sin(2*np.pi*np.cumsum((180+260*rng.random())*(1+1.6*tt(.09)/.09))/SR)*np.exp(-tt(.09)*26),rng.random()*dur,.34) for _ in range(30)]; return x
def splash(d=.6,**_): t=tt(d); return nm(f(nz(d),500,4500))*np.exp(-t*9)*.4+np.pad(pour(.4),(int(.05*SR),int(d*SR)-int(.4*SR)-int(.05*SR)))*.8
def dribble(dur=.7,**_):
    x=np.zeros(int((dur+.3)*SR)); [put(x,drip(),i*.085+.02*rng.random(),.45) for i in range(int(dur/.085))]; return x
def ticks(dur=1.5,**_):
    x=np.zeros(int((dur+.2)*SR)); [put(x,tok(p=2.3 if i%2 else 1.9),i*.125,.42) for i in range(int(dur/.125))]; return x
def vox(q,d,F,rough=0,br=.1):
    s=signal.sawtooth(2*np.pi*np.cumsum(q)/SR)+br*nz(d)
    if rough: s=s*(1+rough*np.sign(np.sin(2*np.pi*np.cumsum(q*.5)/SR)))+rough*.7*signal.sawtooth(2*np.pi*np.cumsum(q*.503)/SR)
    return nm(sum(g*f(s,a*.86,a*1.16) for a,g in F))
def moo(dur=.8,**_): t=tt(dur); u=t/dur; q=150+42*np.sin(np.pi*np.minimum(1,u*1.3))-22*u; k=np.minimum(1,u*4)[:,None]; return (vox(q,dur,[(260,1),(700,.25)])*(1-np.minimum(1,u*3))+vox(q,dur,[(430,1),(800,.7),(2300,.15)])*np.minimum(1,u*3))*np.minimum(1,t/.05)*np.minimum(1,(dur-t)/.18)*.75
def roar(dur=1.,**_):
    t=tt(dur); u=t/dur; q=128*(1+.45*np.exp(-t*9))*(1-.42*u)*(1+.05*np.sin(2*np.pi*27*t)); y=vox(q,dur,[(520,1),(980,.9),(1750,.5),(2900,.25)],rough=.7,br=1.3)+.8*nm(f(signal.sawtooth(2*np.pi*np.cumsum(q*.5)/SR)+nz(dur),60,260))
    return verb(np.tanh(y*1.8)*np.minimum(1,t/.03)*np.minimum(1,(dur-t)/.25),1.1,.25)*.8
def scream(dur=.6,**_): t=tt(dur); u=t/dur; q=430+330*np.minimum(1,u*3)-130*u+22*np.sin(2*np.pi*9*t); return vox(q,dur,[(850,1),(1300,.8),(2900,.5)],br=.25)*np.minimum(1,t/.03)*np.minimum(1,(dur-t)/.12)*.5
def slam(d=.8,**_): t=tt(d); return thud(d)*1.1+nm(f(nz(d),2600))*np.exp(-t*24)*.7+np.pad(clink(.4),(int(.05*SR),int(d*SR)-int(.4*SR)-int(.05*SR)))*.35
def night(dur=3.,**_):
    x=np.zeros(int((dur+1.5)*SR)); b=.29
    for i,m in enumerate([45,None,48,None,52,51,None,48,45,None,44,None,45,None,None,None]*2):
        if m and i*b<dur: put(x,pluck(m,.3),i*b,.8); put(x,pluck(m+24,.12),i*b,.16)
    t=tt(dur); x[:len(t)]+=np.sin(2*np.pi*62*t)*.12*np.minimum(1,t/.4); x=x[:int(dur*SR)]; x[-1500:]*=np.linspace(1,0,1500); return x

def sad(dur=3.,**_):
    x=np.zeros(int((dur+1)*SR)); b=.42
    for i,m in enumerate([57,60,64,60,55,59,62,59,53,57,60,57]):
        if i*b<dur-.05: put(x,pluck(m,.5),i*b,.5); put(x,rhodes(m-12,1.),i*b,.16 if i%4==0 else 0)
    x=x[:int(dur*SR)]; x[-2000:]*=np.linspace(1,0,2000); return verb(x,1.,.25)*.8
def mutter(dur=2.,**_):
    x=np.zeros(int((dur+.6)*SR))
    for i in range(int(dur*9)):
        d=.12+.1*rng.random(); t=tt(d); q=(95+90*rng.random())*(1+.12*np.sin(2*np.pi*3*t)); put(x,vox(q,d,[(480+240*rng.random(),1),(1250,.35)],br=.2)*np.sin(np.pi*t/d),rng.random()*max(.1,dur-.2),.07)
    return x
def inflate(dur=.5,**_): t=tt(dur+.15); u=np.minimum(1,t/dur); return nm(f(nz(dur+.15),600,6500)*(.3+u))*np.minimum(1,t/.02)*np.where(t<dur,1,np.exp(-(t-dur)*40))*.42+.3*np.sin(2*np.pi*np.cumsum(90+330*u**1.5)/SR)*np.minimum(1,t/.03)*np.where(t<dur,1,np.exp(-(t-dur)*30))+np.pad(pop(.12),(int(dur*SR*.92),max(0,len(t)-int(dur*SR*.92)-int(.12*SR))))[:len(t)]*.5
def squeak(d=0,**_):
    d=d or .13+.1*rng.random(); t=tt(d); u=t/d; b=780+520*rng.random(); q=b*(1+.38*np.sin(np.pi*u*(1+rng.random())))*(1+.02*np.sign(np.sin(2*np.pi*70*t))); return f(np.tanh(2.2*np.sin(2*np.pi*np.cumsum(q)/SR)*(.6+.4*np.sin(2*np.pi*85*t))),600,5200)*np.sin(np.pi*u)**.5*.3
def crowd(dur=1.5,**_):
    d=dur+.3; t=tt(d); x=nm(f(nz(d),500,3200))*.22
    for i in range(26): 
        e=.35+.5*rng.random(); u=tt(e); q=(210+260*rng.random())*(1+.35*np.sin(np.pi*u/e)); put(x,vox(q,e,[(750+200*rng.random(),1),(1300,.7),(2700,.3)],br=.3)*np.sin(np.pi*u/e)**.6,rng.random()*max(.05,dur-.4),.13)
    for i in range(int(dur*42)): put(x,nm(f(nz(.03),900,4200))*np.exp(-tt(.03)*130),rng.random()*dur,.14)
    return x*np.minimum(1,t/.12)*np.minimum(1,(d-t)/.35)*.95
def scratch(d=.42,**_): t=tt(d); q=np.abs(1500*np.cos(2*np.pi*3.1*t)*np.exp(-t*2.2))+120; return nm(f(signal.sawtooth(2*np.pi*np.cumsum(q)/SR)*.6+nz(d)*np.abs(np.cos(2*np.pi*3.1*t)),400,5200))*np.minimum(1,(d-t)/.05)*.45
def eerie(dur=3.,**_):
    t=tt(dur); u=np.minimum(1,t/.4)*np.minimum(1,(dur-t)/.5); x=sum(np.sin(2*np.pi*q*t+2.2*np.sin(2*np.pi*5.2*t+j)) for j,q in enumerate((311.1,440,466.2)))*.07+np.sin(2*np.pi*58*t)*.22
    for i,m in enumerate([76,82,75,81]*3):
        if i*.42<dur-.1: put(x,pluck(m,.5),i*.42,.2)
    return verb(x*u,1.6,.4)
def riser(dur=1.5,**_): t=tt(dur); u=t/dur; return (nm(f(nz(dur),700,7000))*u**2*.4+.16*signal.sawtooth(2*np.pi*np.cumsum(110*2**(2*u))/SR)*u*(.5+.5*np.sin(2*np.pi*np.cumsum(6+18*u)/SR)))*np.minimum(1,(dur-t)/.03)
def tread(dur=.8,**_):
    t=tt(dur); x=f(signal.sawtooth(2*np.pi*92*t),700)*.14; i=0
    while i*.165<dur-.1: put(x,pat(.14),i*.165,.45); put(x,squeak(.07),i*.165+.05,.3); i+=1
    return x*np.minimum(1,(dur-t)/.04)
def deflate(dur=1.6,**_): t=tt(dur); u=t/dur; q=(620-400*u**.7)*(1+.09*np.sign(np.sin(2*np.pi*np.cumsum(34-20*u)/SR))); return (np.tanh(1.8*f(signal.sawtooth(2*np.pi*np.cumsum(q)/SR),350,2600))*(.65+.35*np.sin(2*np.pi*np.cumsum(38-24*u)/SR))*.4+nm(f(nz(dur),1200,6500))*.13)*np.minimum(1,t/.03)*np.minimum(1,(1-u)/.25)**.8
def chimeS(d=.9,**_):
    x=np.zeros(int(d*SR)); [put(x,ding(.7),i*.34,.7-.1*i) for i in range(2)]; return x

def bird(d=1.,**_):
    x=np.zeros(int(d*SR)); [put(x,np.sin(2*np.pi*np.cumsum(2900+900*np.sin(2*np.pi*14*tt(.12))+k*160)/SR)*np.sin(np.pi*tt(.12)/.12)*.22,k*.17) for k in range(int(d/.17)-1)]; return x
def wind(dur=2.,**_): t=tt(dur); return nm(f(nz(dur),180,900)*(.55+.45*np.sin(2*np.pi*.6*t)))*np.minimum(1,t/.3)*np.minimum(1,(dur-t)/.3)*.3
def rainfx(dur=2.,**_): t=tt(dur); return nm(f(nz(dur),1500,9000))*np.minimum(1,t/.2)*np.minimum(1,(dur-t)/.2)*.16
def waves(dur=3.,**_): t=tt(dur); return nm(f(nz(dur),200,2600))*(.35+.65*np.abs(np.sin(np.pi*t/2.6)))*np.minimum(1,t/.3)*np.minimum(1,(dur-t)/.3)*.26
def steps(dur=1.,rate=3.4,**_):
    x=np.zeros(int((dur+.2)*SR)); [put(x,pat(.12)*.5,i/rate) for i in range(max(1,int(dur*rate)))]; return x
def typing(dur=1.,**_):
    x=np.zeros(int((dur+.2)*SR)); [put(x,click()*(.5+.5*rng.random()),i*.085+.02*rng.random()) for i in range(int(dur/.085))]; return x
def bark(d=.5,**_): return np.concatenate([vox(np.linspace(520,300,int(.13*SR)),.13,[(700,1),(1500,.8),(2600,.4)],rough=.5,br=.6)*np.sin(np.pi*tt(.13)/.13)*.5,np.zeros(int(.09*SR)),vox(np.linspace(560,300,int(.14*SR)),.14,[(700,1),(1500,.8),(2600,.4)],rough=.5,br=.6)*np.sin(np.pi*tt(.14)/.14)*.55])
def meow(dur=.7,**_): t=tt(dur); u=t/dur; return vox(520+330*np.sin(np.pi*u)**1.4,dur,[(900,1),(1700,.9),(3000,.4)],br=.1)*np.sin(np.pi*u)**.6*.38
def ring(dur=1.2,**_): t=tt(dur); return (np.sin(2*np.pi*1200*t)+np.sin(2*np.pi*1500*t))*((t*18%1)<.5)*((t%1.2)<.8)*.13
def laser(d=.3,**_): t=tt(d); return signal.square(2*np.pi*np.cumsum(2600*np.exp(-t*12)+180)/SR)*np.exp(-t*9)*.22
def spring(d=.7,**_): t=tt(d); return np.sin(2*np.pi*np.cumsum(330+190*np.sin(2*np.pi*(15-9*t/d)*t))/SR)*np.exp(-t*4.5)*.5
def boom(d=1.4,**_): return cannon(min(d,.8)).tolist() and np.pad(cannon(.8),(0,int(d*SR)-int(.8*SR)))+thud(.6)[0:0].sum()+crash(d)[:int(d*SR)]*.6
def fail(d=1.6,**_):
    x=np.zeros(int((d+.4)*SR)); [put(x,f(signal.sawtooth(2*np.pi*note(m)*tt(l)*(1+(.006*np.sin(2*np.pi*6*tt(l)) if i==3 else 0))),1300)*np.minimum(1,tt(l)/.02)*np.minimum(1,(l-tt(l))/.06)*.3,i*.32) for i,(m,l) in enumerate([(58,.3),(57,.3),(56,.3),(55,.75)])]; return x
def tada(d=1.4,**_):
    x=np.zeros(int((d+.6)*SR)); [put(x,f(signal.sawtooth(2*np.pi*note(m)*tt(l)),2600)*np.minimum(1,tt(l)/.015)*np.exp(-tt(l)*2.2)*.13,s) for s,l in((0,.16),(.17,1.1)) for m in(60,64,67,72)]; return verb(x,1.,.2)
def drumroll(dur=1.5,**_):
    x=np.zeros(int((dur+.2)*SR)); n=int(dur/.045); [put(x,nm(f(nz(.07),700,6000))*np.exp(-tt(.07)*42)*(.15+.3*i/n),i*.045) for i in range(n)]; return x
def epic(dur=8,**_):
    x=np.zeros(int((dur+1.5)*SR)); b=60/100; ch=[[45,57,60,64],[41,53,57,60],[48,55,60,64],[43,55,59,62]]
    for k in range(int(dur/(b/2))+1):
        t=k*b/2; c=ch[(k//8)%4]
        if k%8==0:
            q=tt(b*4); e=np.minimum(1,q/.12)*np.minimum(1,(q[-1]-q)/.2); [put(x,f(signal.sawtooth(2*np.pi*note(m)*q)+signal.sawtooth(2*np.pi*note(m)*1.005*q),1500)*e,t,.085) for m in c]
        put(x,pluck(c[1+k%3]+12,.3),t,.24)
        if k%4==0 or k%8==6: put(x,thud(.5),t,.6)
    x=x[:int(dur*SR)]; x[-3000:]*=np.linspace(1,0,3000); return verb(x,1.4,.25)*.7
def sneaky(dur=8,**_):
    x=np.zeros(int((dur+1)*SR)); b=60/112; L=[45,None,48,None,50,None,51,50,48,None,45,None,43,None,44,None]
    for k in range(int(dur/(b/2))+1):
        m=L[k%16]; t=k*b/2
        if m: put(x,pluck(m,.35),t,.8); 
        if m and k%4==0: put(x,pluck(m+24,.14),t+b/4,.2)
        if k%4==2: put(x,tok(p=1.7),t,.16)
    x=x[:int(dur*SR)]; x[-2000:]*=np.linspace(1,0,2000); return verb(x,.6,.14)*.62
def tribal(dur=8,**_):
    """stone age: log drums, a shaker, a bone flute and a low hum"""
    n=int(dur*SR); b=np.zeros(n+SR); q=60/104; t=np.arange(n+SR)/SR
    drum=lambda f0,d=.32,g=1.: (np.sin(2*np.pi*np.cumsum(f0*(1+.55*np.exp(-tt(d)*34)))/SR)*np.exp(-tt(d)*(13 if f0<100 else 17))+.16*nm(f(nz(d),1800))*np.exp(-tt(d)*70))*g
    put1=lambda x,a,g=1.: put(b,x,a,g) if a<dur-.05 else None
    for k in range(int(dur/(q*4))+1):
        o=k*q*4
        for s,p,g in [(0,68,1.),(1.5,68,.7),(2,68,.85),(3.5,68,.5),(.75,150,.5),(1,185,.62),(2.5,150,.5),(2.75,150,.35),(3,185,.66),(3.25,210,.3)]: put1(drum(p),o+s*q,g*.8)
        for s in range(8): put1(nm(f(nz(.07),4200,10500))*np.exp(-tt(.07)*48),o+s*q/2,.14 if s%2 else .08)
        for s,m,L in ([(0,74,.7),(1,77,.4),(1.5,74,.4),(2,72,1.2)] if k%4==1 else [(0,69,.7),(1,72,.4),(1.5,74,1.6)] if k%4==3 else []):
            d=L*q*1.15; T=tt(d); fr=note(m)*(1+.006*np.sin(2*np.pi*5.2*T)*np.minimum(1,T*4)); put1((np.sin(2*np.pi*np.cumsum(fr)/SR)+.18*np.sin(4*np.pi*np.cumsum(fr)/SR)+.05*nm(f(nz(d),2000,6000)))*np.minimum(1,T/.03)*np.minimum(1,(d-T)/.06),o+s*q,.17)
    hum=f(signal.sawtooth(2*np.pi*note(38)*t)+.6*signal.sawtooth(2*np.pi*note(38)*1.004*t),320)*(.7+.3*np.sin(2*np.pi*t/(q*4))); b+=hum*.05
    return verb(b)[:n]
MUSIC = {'tribal': tribal, 'happy': music, 'lounge': lounge, 'funky': beat, 'sad': sad, 'piano': piano, 'calm': lull, 'spooky': eerie, 'organ': organ, 'night': night, 'epic': epic, 'sneaky': sneaky, 'tense': tension}
SOUNDS = {'whoosh': whoosh, 'swish': swish, 'pop': pop, 'thud': thud, 'boom': boom, 'crash': crash, 'crack': crack, 'crunch': crunch, 'squeak': squeak, 'inflate': inflate, 'deflate': deflate, 'splash': splash, 'splat': splat, 'squish': squish, 'pour': pour, 'drip': drip, 'ding': ding, 'chime': chime, 'ting': ting, 'tada': tada, 'fail': fail, 'buzzer': buzzer, 'alarm': alarm, 'ring': ring, 'click': click, 'typing': typing, 'cash': kaching, 'coin': coin, 'honk': honk, 'engine': engine, 'screech': screech, 'door': creak, 'slam': slam, 'gasp': gasp, 'scream': scream, 'cheer': crowd, 'crying': sob, 'snore': snore, 'heartbeat': heart, 'record scratch': scratch, 'riser': riser, 'reveal': reveal, 'thunder': thunder, 'drumroll': drumroll, 'roar': roar, 'moo': moo, 'bark': bark, 'meow': meow, 'bird': bird, 'wind': wind, 'rain': rainfx, 'waves': waves, 'steps': steps, 'laser': laser, 'spring': spring, 'cannon': cannon, 'zip': zipb, 'magic': chime, 'bell': bell, 'ticking': ticks, 'mumble': mutter}
ALIAS = {'explosion': 'boom', 'explode': 'boom', 'bang': 'cannon', 'applause': 'cheer', 'crowd': 'cheer', 'laugh': 'cheer', 'money': 'cash', 'kaching': 'cash', 'cha-ching': 'cash', 'car': 'engine', 'horn': 'honk', 'beep': 'ting', 'phone': 'ring', 'boing': 'spring', 'bounce': 'spring', 'hit': 'thud', 'impact': 'thud', 'punch': 'thud', 'creak': 'door', 'sad trombone': 'fail', 'trombone': 'fail', 'footsteps': 'steps', 'keyboard': 'typing', 'dog': 'bark', 'cat': 'meow', 'cow': 'moo', 'sparkle': 'chime', 'success': 'tada', 'wrong': 'buzzer', 'error': 'buzzer', 'glass': 'crash', 'water': 'splash', 'suspense': 'riser', 'scratch': 'record scratch', 'swoosh': 'whoosh', 'bubble': 'pop', 'balloon': 'squeak', 'clock': 'ticking', 'heart': 'heartbeat', 'shout': 'scream', 'yell': 'scream', 'sparkles': 'chime'}
SUSTAIN = {'inflate', 'deflate', 'alarm', 'ring', 'typing', 'engine', 'cheer', 'crying', 'snore', 'heartbeat', 'riser', 'drumroll', 'wind', 'rain', 'waves', 'steps', 'ticking', 'mumble', 'pour', 'honk'}
MOOD = {'fun': 'happy', 'upbeat': 'happy', 'playful': 'happy', 'cheerful': 'happy', 'comedy': 'sneaky', 'funny': 'sneaky', 'mystery': 'night', 'mysterious': 'night', 'dark': 'spooky', 'scary': 'spooky', 'horror': 'spooky', 'creepy': 'spooky', 'suspense': 'tense', 'emotional': 'piano', 'romantic': 'piano', 'dramatic': 'epic', 'action': 'funky', 'hype': 'funky', 'energetic': 'funky', 'rock': 'funky', 'chill': 'lounge', 'jazz': 'lounge', 'relaxed': 'calm', 'lullaby': 'calm', 'funeral': 'organ', 'heroic': 'epic'}


def find(name):
    k = str(name or '').lower().strip(); k = k if k in SOUNDS else ALIAS.get(k, k)
    return k if k in SOUNDS else next((a for a in SOUNDS if a in k), None) or next((b for a, b in ALIAS.items() if a in k), None)


def find_music(name):
    k = str(name or '').lower().strip()
    if k in ('none', 'off', 'no', 'silence', 'silent', 'stop'): return None
    return k if k in MUSIC else MOOD.get(k) or next((a for a in MUSIC if a in k), None) or next((b for a, b in MOOD.items() if a in k), 'happy')


ACTION = {'cheer': ('cheer', .5), 'fall': ('thud', .8), 'trip': ('thud', .8), 'jump': ('spring', .5), 'run': ('steps', .7), 'walk': ('steps', .35), 'type': ('typing', .7), 'cry': ('crying', .6), 'scream': ('scream', .7), 'panic': ('scream', .5), 'sleep': ('snore', .5), 'in bed': ('snore', .4), 'drive': ('engine', .6), 'eat': ('crunch', .7), 'punch': ('thud', .7), 'zombie': ('steps', .4)}
EFFECT = {'explosion': 'boom', 'poof': 'pop', 'confetti': 'tada', 'lightning': 'thunder', 'x': 'buzzer', 'check': 'ding', 'idea': 'ding', 'money': 'cash', 'fireworks': 'cannon', 'rain': 'rain', 'exclamation': 'ting', 'hearts': 'chime', 'sparkles': 'chime'}
MOVE = {'drop in': ('thud', .32, .7), 'pop in': ('pop', 0, .8), 'slide in': ('swish', 0, .8), 'rise': ('whoosh', 0, .6), 'grow': ('riser', 0, .5), 'fly': ('whoosh', 0, .7), 'launch': ('cannon', 0, .7), 'fall over': ('thud', .4, .8), 'disappear': ('pop', 0, .7)}


def when(scene, on, d=0.0):
    """same rule as the picture engine: a word, seconds, start, middle or end"""
    if on in (None, ''): return d
    try: return float(on)
    except (TypeError, ValueError): pass
    n = lambda w: re.sub(r"[^\w']+", '', str(w).lower(), flags=re.U); L = scene['end'] - scene['start']; o = str(on).lower().strip()
    if o == 'start': return 0.0
    if o == 'middle': return L / 2
    if o == 'end': return max(0.0, L - .5)
    q = n(o.split()[0]) if o.split() else ''; w = next((x for x in scene['words'] if n(x['w']) == q), None) or next((x for x in scene['words'] if len(q) > 2 and n(x['w']).startswith(q)), None)
    return max(0.0, w['s'] - scene['start'] - .04) if w else d


def cues(p, T):
    """every sound and music change, placed on the narration's clock"""
    C, M, last, auto = [], [], None, (p.get('sound') or {}).get('auto', True) is not False; as_l = lambda v: v if isinstance(v, list) else [v] if v else []
    add = lambda t, k, g=1.0, d=None: C.append((max(0.0, t), k, g, d)) if k else None; base = (p.get('music') or {}).get('style', 'happy')
    for i, (s, t) in enumerate(zip(p['scenes'], T['scenes'])):
        a, L = t['start'], t['end'] - t['start']; mine = as_l(s.get('sounds')); m = find_music(s.get('music') or (base if last is None else last))
        if i == 0 or (s.get('music') and m != last): M.append([a, m]); last = m or 'none'
        for x in mine:
            o = x if isinstance(x, dict) else {'name': x}; k = find(o.get('name')); w = when(t, o.get('on'))
            try: g = max(0, min(2, float(o.get('volume', 1))))
            except (TypeError, ValueError): g = 1.0
            add(a + w, k, g, min(o.get('seconds') or 9, L - w + .2) if k in SUSTAIN else None)
        if not auto: continue
        if i and s.get('cut') != 'smooth': add(a - .04, 'whoosh' if s.get('cut') in ('whip', 'flash') or i % 4 == 0 else 'swish', .34 if s.get('cut') not in ('whip', 'flash') else .8)
        named = {find(x.get('name') if isinstance(x, dict) else x) for x in mine}; seen = set()
        for x in as_l(s.get('text')):
            o = x if isinstance(x, dict) else {}; add(a + when(t, o.get('on')), 'pop' if o.get('style') in ('label', 'clean') else 'thud', .55)
        for x in as_l(s.get('fx')):
            o = x if isinstance(x, dict) else {'name': x}; k = EFFECT.get(str(o.get('name')).lower())
            if k and k not in named: w = when(t, o.get('on')); add(a + w, k, .6, L - w if k in SUSTAIN else None); seen.add(k)
        for x in s.get('actors') or []:
            for y in [x] + list(x.get('then') or []):
                k, g = ACTION.get(str(y.get('do') or ('walk' if y.get('to') else '')).lower(), (None, 0))
                if k and k not in named and k not in seen: w = when(t, y.get('on')); add(a + w + (.3 if k == 'thud' else 0), k, g, L - w if k in SUSTAIN else None); seen.add(k)
        for x in s.get('props') or []:
            k = MOVE.get(str(x.get('move') or ('pop in' if x.get('on') else '')).lower())
            if k and k[0] not in named: add(a + when(t, x.get('on')) + k[1], k[0], k[2])
        if i + 1 < len(T['scenes']) and str((s.get('camera') or {}).get('move', '')).startswith('crash'): add(a + .1, 'whoosh', .7)
    return C, M


def mix(p, T, voice, own_music=None):
    """voice: mono float at 48 kHz. Returns the finished (not yet loudness-matched) soundtrack."""
    global rng
    rng = np.random.default_rng(4); D = T['duration']; N = int(D * SR); fx = np.zeros(N + 4 * SR); mu = np.zeros(N + 4 * SR); C, M = cues(p, T); mv = p.get('music') or {}; mg = float(mv.get('volume', 1) if mv.get('volume') is not None else 1); sg = float((p.get('sound') or {}).get('volume', 1) or 0)
    for t, k, g, d in C:
        try: put(fx, np.asarray(SOUNDS[k](**({'dur': max(.25, d)} if d and k in SUSTAIN else {})), float), t, g)
        except Exception as e: print('sound skipped:', k, e)
    if own_music is not None and len(own_music):
        x = np.tile(own_music, int(np.ceil(N / len(own_music))))[:N].copy(); x /= np.sqrt((x ** 2).mean()) + 1e-9; x[-SR:] *= np.linspace(1, 0, min(SR, len(x)))[-len(x[-SR:]):]; mu[:N] += x * .075
    else:
        for i, (t, k) in enumerate(M):
            end = M[i + 1][0] if i + 1 < len(M) else D; d = end - t - .05
            if k and d > .3:
                x = np.asarray(MUSIC[k](dur=d), float)[:int(d * SR)]; r = np.sqrt((x ** 2).mean()) + 1e-9; x = x / r * .085; n = min(len(x), int(.03 * SR)); x[-n:] *= np.linspace(1, 0, n); put(mu, x, t)
    fx = verb(fx, .7, .1)[:N]; mu = mu[:N]; v = np.pad(voice, (0, max(0, N - len(voice))))[:N]; e = np.sqrt(np.maximum(0, f(v ** 2, 6))); k = np.clip(e / .07, 0, 1); y = v + mu * .72 * mg * (1 - .45 * k) + fx * .42 * sg * (1 - .4 * k); y = np.tanh(y * 1.1) / 1.1; return y / max(1, np.abs(y).max())
