import os; os.makedirs("img", exist_ok=True)
import numpy as np, cv2, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
plt.rcParams["font.family"]="DejaVu Serif"
Ls=np.load("img/mc_samples.npy")

# ---- Gambar: histogram Monte Carlo ----
fig,ax=plt.subplots(figsize=(6.0,3.0))
ax.hist(Ls,bins=120,color="#9db8e0",edgecolor="none",density=True)
ax.axvline(16.3125,color="#1f4e9c",lw=1.5,label="nilai hitung 16,3125 cm")
lo,hi=np.percentile(Ls,[2.5,97.5])
ax.axvspan(lo,hi,color="#2e8b57",alpha=0.18,label="interval cakupan 95% (16,256–16,369)")
for v in (16.3125-0.0989,16.3125+0.0989):
    ax.axvline(v,color="#b03a2e",ls="--",lw=1.3)
ax.plot([],[],color="#b03a2e",ls="--",label="batas maksimum ±0,099 cm")
ax.set_xlabel("Panjang buku L (cm)",fontsize=9); ax.set_ylabel("Kerapatan probabilitas",fontsize=9)
ax.tick_params(labelsize=8); ax.set_ylim(0,16); ax.legend(fontsize=7.5,loc="upper right",frameon=False)
for s in ("top","right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig("img/mc.png",dpi=200); plt.close(fig)

# ---- Gambar: anggaran ketidakpastian ----
fig,ax=plt.subplots(figsize=(6.0,2.0))
names=["Pembacaan panjang\npenggaris acuan (L_ref)","Tepi buku pada citra (n)","Tepi penggaris pada citra (n_ref)"]
vals=[74.0,14.3,11.7]
ax.barh(names[::-1],vals[::-1],color=["#c9d6ea","#9db8e0","#1f4e9c"])
for y,v in enumerate(vals[::-1]): ax.text(v+1,y,f"{v:.1f}%",va="center",fontsize=8.5)
ax.set_xlim(0,90); ax.set_xlabel("Kontribusi terhadap u²(L) (%)",fontsize=9); ax.tick_params(labelsize=8)
for s in ("top","right"): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig("img/budget.png",dpi=200); plt.close(fig)

# ---- Gambar: mockup dashboard ----
fig=plt.figure(figsize=(7.4,4.7)); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,100); ax.set_ylim(0,64); ax.axis("off")
def box(x,y,w,h,fc="white",ec="#c8ccd2",lw=1.0,r=0.8): ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",fc=fc,ec=ec,lw=lw))
ax.add_patch(Rectangle((0,0),100,64,fc="#f3f5f8",ec="none"))
ax.add_patch(Rectangle((0,58.5),100,5.5,fc="#1f4e9c",ec="none"))
ax.text(2,61.2,"Dashboard Pengukuran Objek Berbasis Computer Vision",color="white",fontsize=10.6,va="center",fontweight="bold")
ax.text(98,61.2,"Studi kasus: panjang buku tulis",color="#dbe6f7",fontsize=8.4,va="center",ha="right")
# panel citra
box(2,22,44,34); ax.text(3.5,54,"1. Citra dan hasil deteksi",fontsize=9.0,fontweight="bold",va="center")
im=cv2.cvtColor(cv2.imread("img/hasil.png"),cv2.COLOR_BGR2RGB)
ax.imshow(im,extent=(4,44,24.3,51.5),aspect="auto",zorder=3)
ax.text(24,22.9,"contoh citra sintetis",fontsize=6.7,ha="center",color="#666",style="italic")
# panel parameter input
box(2,2,44,18); ax.text(3.5,18,"2. Masukan",fontsize=9.0,fontweight="bold",va="center")
ax.text(3.5,14.2,"Panjang penggaris acuan L_ref :  18 cm",fontsize=8.5)
ax.text(3.5,11,"Ketelitian penggaris (½ NST)    :  0,05 cm",fontsize=8.5)
ax.text(3.5,7.8,"Ketidakpastian tepi (piksel)     :  ±1 piksel",fontsize=8.5)
ax.text(3.5,4.6,"Ukur manual (opsional)           :  [ belum diisi ]",fontsize=8.5,color="#8a5a00")
# kartu KPI
cards=[("n_ref","640 px"),("n (buku)","580 px"),("k","0,028125 cm/px"),("L (hasil)","16,3 ± 0,1 cm")]
for i,(t,v) in enumerate(cards):
    x=48+i*12.9; box(x,45,12.2,11,fc="white" if i<3 else "#e8f1e4",ec="#c8ccd2" if i<3 else "#2e8b57")
    ax.text(x+6.1,53.2,t,ha="center",fontsize=8.1,color="#555"); ax.text(x+6.1,48.6,v,ha="center",fontsize={0:8.5,1:8.5,2:6.6,3:7.6}[i],fontweight="bold")
# anggaran ketidakpastian
box(48,22,50,21); ax.text(49.5,41,"3. Anggaran ketidakpastian u²(L)",fontsize=9.0,fontweight="bold",va="center")
for j,(n,v) in enumerate([("L_ref",74.0),("n (buku)",14.3),("n_ref",11.7)]):
    y=37.2-j*4.4; ax.text(50,y,n,fontsize=8.3,va="center")
    ax.add_patch(Rectangle((62,y-1.4),v*0.36,2.8,fc=["#1f4e9c","#9db8e0","#c9d6ea"][j],ec="none")); ax.text(62+v*0.36+1,y,f"{v:.1f}%",fontsize=8.1,va="center")
ax.text(49.5,24.3,"Monte Carlo (10⁶): interval 95% = 16,256 – 16,369 cm",fontsize=7.7,color="#333")
# status & peringatan
box(48,2,50,18); ax.text(49.5,18,"4. Pemeriksaan mutu dan perbandingan",fontsize=9.0,fontweight="bold",va="center")
rows=[("Selisih terhadap manual","—  (menunggu data)","#8a5a00"),("Kamera tegak lurus bidang","perlu dikonfirmasi","#8a5a00"),("Penggaris sebidang buku","perlu dikonfirmasi","#8a5a00"),("Galat kedalaman (Z=40, ΔZ=1 cm)","≈ 2,5% (0,41 cm)","#b03a2e")]
for j,(a,b,c) in enumerate(rows):
    y=14-j*3.3; ax.text(49.5,y,a,fontsize=7.7,va="center"); ax.text(96.5,y,b,fontsize=7.7,va="center",ha="right",color=c,fontweight="bold")
fig.savefig("img/dashboard.png",dpi=200); plt.close(fig)
print("ok")
