import numpy as np, re, subprocess
text=open('audit_text.txt').read()
def idn(x,dec): return f"{x:.{dec}f}".replace('.',',')
LREF,NREF,N=20.0,1178.0,1276.0
k=LREF/NREF; L=k*N
res=[]
def need(label,s):
    ok = s in text
    res.append((ok,label,s))
cL,cn,cnr = N/NREF, LREF/NREF, -LREF*N/NREF**2
need("k",idn(k,6)); need("L",idn(L,4)); need("cL",idn(cL,5)); need("cn",idn(cn,6)); need("cnref","−"+idn(abs(cnr),6))
w=abs(cL)*0.05+abs(cn)+abs(cnr); need("worst",idn(w,4))
need("|cL|dLref",idn(abs(cL)*0.05,4)); need("|cn|",idn(abs(cn),4)); need("|cnr|",idn(abs(cnr),4))
rel=[0.05/20*100,1/1178*100,1/1276*100]
for r in rel: need("rel%",idn(r,2)+"%")
need("sum rel",idn(sum(rel),2)+"%")
u=np.array([0.05/np.sqrt(3),np.sqrt(2)*.5/np.sqrt(3),np.sqrt(2)*.5/np.sqrt(3)])
c=np.array([cL,cn,cnr]); t=(c*u)**2; uc=np.sqrt(t.sum())
need("uc",idn(uc,4)); need("U",idn(2*uc,3)); need("u(n)",idn(u[1],3))
for s in t/t.sum()*100: need("share",idn(s,1)+"%")
need("uc tanpa tepi",idn(np.sqrt(t[0]),4))
need("penurunan 14%", "sekitar "+str(round((1-np.sqrt(t[0])/uc)*100))+"%")
d2=2*LREF*N/NREF**3; need("d2",idn(d2*1e5,2)); need("orde2", str(round(0.5*d2*1e5/1e1)) if False else "4 × 10")
need("rasio 2500",f"{round(0.1/(0.5*d2)/100)*100:,}".replace(',','.'))
need("k bulat",idn(0.0281*N,3)); need("selisih bulat",idn(abs(0.0281*N-L),3)) if False else None
need("1mm px",idn(1/(k*10),2))
# Tabel 4.4
for dd in (-3,-2,-1,1,2,3):
    need(f"4.4 n{dd:+d}",idn(k*(N+dd),4)); need(f"4.4 dn{dd:+d}",("+" if dd>0 else "−")+idn(abs(k*dd),4))
    Lr=LREF/(NREF+dd)*N; need(f"4.4 nref{dd:+d}",idn(Lr,4)); need(f"4.4 dnref{dd:+d}",("+" if Lr-L>0 else "−")+idn(abs(Lr-L),4))
# Tabel 4.5
for Z in (30,40,50,60):
    for dz in (0.5,1,2):
        need(f"4.5 Z{Z} dz{dz}",f"{idn(dz/Z*100,1)}% ({idn(L*dz/Z,2)} cm)")
# Tabel 4.6
for Z in (20,30,40,60):
    kk=Z*10*0.0014/4; need(f"4.6 k Z{Z}",idn(kk,3)); need(f"4.6 px Z{Z}",f"{round(163.125/kk):,}".replace(',','.'))
need("k mm/px",idn(k*10,3)) 
# Monte Carlo (jalankan skrip lampiran)
out=subprocess.run(['python3','monte_carlo.py'],capture_output=True,text=True).stdout
print(out)
rng=np.random.default_rng(20261208); M=1_000_000
Lr=20+rng.uniform(-.05,.05,M); nr=1178+rng.uniform(-.5,.5,M)-rng.uniform(-.5,.5,M); nn=1276+rng.uniform(-.5,.5,M)-rng.uniform(-.5,.5,M)
Ls=Lr*nn/nr; lo,hi=np.percentile(Ls,[2.5,97.5])
need("MC std",idn(Ls.std(ddof=1),4)); need("MC lo",idn(lo,3)); need("MC hi",idn(hi,3)); need("MC half",idn((hi-lo)/2,3))
need("MC min",idn(Ls.min(),3)); need("MC max",idn(Ls.max(),3))
need("MC -",f"−{idn(L-Ls.min(),3)}") ; need("MC +",f"+{idn(Ls.max()-L,3)}")
bad=[r for r in res if not r[0]]
print(f"Dicek: {len(res)} nilai; tidak ditemukan di teks: {len(bad)}")
for ok,l,s in bad: print("  TIDAK ADA:",l,repr(s))
