import os; os.makedirs("img", exist_ok=True)
import cv2, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams["font.family"]="DejaVu Serif"

# ---------- Gambar 2.1: model lubang jarum ----------
fig,ax=plt.subplots(figsize=(6.0,2.75))
ax.set_xlim(-0.5,10.5); ax.set_ylim(-2.6,2.9); ax.axis("off")
ax.plot([0,10],[0,0],color="#888",lw=0.8,ls="--")            # sumbu optik
ax.plot([0,0],[-2.3,2.3],color="k",lw=1.2)                   # bidang objek
ax.plot([9,9],[-2.3,2.3],color="k",lw=1.2)                   # bidang citra
ax.annotate("",xy=(0,1.8),xytext=(0,0),arrowprops=dict(arrowstyle="-|>",color="#1f4e9c",lw=2))
ax.annotate("",xy=(9,-0.9),xytext=(9,0),arrowprops=dict(arrowstyle="-|>",color="#b03a2e",lw=2))
ax.plot([0,9],[1.8,-0.9],color="#444",lw=0.9)                # sinar melalui lubang jarum (x = 6)
ax.plot([0,9],[0,0],color="#444",lw=0.9)
ax.plot([6,6],[-0.6,0.6],color="k",lw=0)                      # titik pusat proyeksi
ax.plot(6,0.0,"ko",ms=5)
# koreksi: lubang jarum pada x=6 -> skala 6:3 ; sinar dari (0,1.8) ke (9,-0.9) melewati (6,0)
ax.text(-0.15,0.9,"X",ha="right",va="center",fontsize=12,color="#1f4e9c",style="italic")
ax.text(9.2,-0.45,"x",ha="left",va="center",fontsize=12,color="#b03a2e",style="italic")
ax.annotate("",xy=(0,-1.6),xytext=(6,-1.6),arrowprops=dict(arrowstyle="<->",lw=1))
ax.text(3,-1.95,"Z (jarak objek)",ha="center",fontsize=10)
ax.annotate("",xy=(6,-1.6),xytext=(9,-1.6),arrowprops=dict(arrowstyle="<->",lw=1))
ax.text(7.5,-1.95,"f",ha="center",fontsize=11,style="italic")
ax.text(0,2.55,"bidang objek",ha="center",fontsize=9.5)
ax.text(9,2.55,"bidang citra\n(sensor)",ha="center",fontsize=9.5)
ax.text(6,0.45,"pusat proyeksi\n(lensa)",ha="center",fontsize=9)
fig.tight_layout(); fig.savefig("img/pinhole.png",dpi=200); plt.close(fig)

# ---------- Gambar 3.1: diagram alir ----------
steps=["Akuisisi citra\n(foto kamera ponsel)","Praproses\n(skala abu-abu,\nGaussian blur)","Segmentasi\n(ambang Otsu)","Deteksi kontur\n(findContours)",
       "Ukuran piksel\n(kotak pembatas\nterkecil)","Konversi ke cm\n(faktor konversi k)","Pelaporan\n(nilai dan\nketidakpastian)"]
fig,ax=plt.subplots(figsize=(5.6,2.7)); ax.set_xlim(0,10); ax.set_ylim(0,5); ax.axis("off")
bw,bh=2.1,1.35
pos=[(0.15+i*2.55,3.2) for i in range(4)]+[(0.15+i*2.55,0.6) for i in range(3)]
for i,(x,y) in enumerate(pos):
    ax.add_patch(FancyBboxPatch((x,y),bw,bh,boxstyle="round,pad=0.04,rounding_size=0.12",fc="#eaf1fb" if i<6 else "#fdf2d8",ec="#1f4e9c",lw=1.2))
    ax.text(x+bw/2,y+bh/2,f"{i+1}. "+steps[i],ha="center",va="center",multialignment="center",fontsize=7.4)
def arr(p,q,**k): ax.add_patch(FancyArrowPatch(p,q,arrowstyle="-|>",mutation_scale=12,color="#333",lw=1.2,**k))
for i in range(3): arr((pos[i][0]+bw+0.04,pos[i][1]+bh/2),(pos[i+1][0]-0.04,pos[i+1][1]+bh/2))
for i in range(4,6): arr((pos[i][0]+bw+0.04,pos[i][1]+bh/2),(pos[i+1][0]-0.04,pos[i+1][1]+bh/2))
# sambungan dari kotak 4 ke kotak 5
xs=pos[3][0]+bw/2; ym=2.9
ax.plot([xs,xs],[pos[3][1]-0.04,ym],color="#333",lw=1.2); ax.plot([xs,pos[4][0]+bw/2],[ym,ym],color="#333",lw=1.2)
ax.plot([pos[4][0]+bw/2]*2,[ym,pos[4][1]+bh+0.12],color="#333",lw=1.2)
arr((pos[4][0]+bw/2,pos[4][1]+bh+0.25),(pos[4][0]+bw/2,pos[4][1]+bh+0.04))
fig.tight_layout(); fig.savefig("img/alur.png",dpi=200); plt.close(fig)

# ---------- Gambar 3.2: tiga panel ----------
a=cv2.imread("img/sintetis.png"); g=cv2.GaussianBlur(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY),(5,5),0)
_,b=cv2.threshold(g,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
c=cv2.imread("img/hasil.png")
fig,axs=plt.subplots(1,3,figsize=(6.2,2.5))
for ax_,im,t in zip(axs,[cv2.cvtColor(a,cv2.COLOR_BGR2RGB),b,cv2.cvtColor(c,cv2.COLOR_BGR2RGB)],
        ["(a) Citra masukan","(b) Hasil ambang Otsu","(c) Kontur dan kotak ukur"]):
    ax_.imshow(im,cmap="gray" if im.ndim==2 else None); ax_.set_title(t,fontsize=8); ax_.axis("off")
axs[2].text(70+320,30,"640 px",color="#00c800",fontsize=7.5,ha="center",va="bottom",fontweight="bold")
axs[2].text(100+290,185,"580 px",color="#ff3030",fontsize=7.5,ha="center",va="bottom",fontweight="bold")
fig.tight_layout(); fig.savefig("img/tiga_panel.png",dpi=200); plt.close(fig)
