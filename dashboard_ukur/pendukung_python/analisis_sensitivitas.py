"""Analisis ketidakpastian panjang buku: diferensial total + Monte Carlo (JCGM 101:2008)."""
import numpy as np

L_REF, N_REF, N = 20.0, 1178.0, 1276.0        # data studi kasus
A_L = 0.05      # setengah lebar distribusi persegi panjang untuk L_ref (cm)
A_E = 0.5       # setengah lebar untuk posisi satu tepi (piksel)

k = L_REF / N_REF
L = k * N
# ---- koefisien sensitivitas (turunan parsial) ----
c_L = N / N_REF                    # dL/dL_ref
c_n = L_REF / N_REF                # dL/dn           (cm/px)
c_nref = -L_REF * N / N_REF**2     # dL/dn_ref       (cm/px)
# ketidakpastian mutlak (batas maksimum, setengah lebar)
dLref, dn, dnref = 0.05, 1.0, 1.0
worst = abs(c_L)*dLref + abs(c_n)*dn + abs(c_nref)*dnref
quad = np.sqrt((c_L*dLref)**2 + (c_n*dn)**2 + (c_nref*dnref)**2)
# ---- standar (distribusi persegi panjang / segitiga) ----
u_Lref = A_L/np.sqrt(3)
u_n = np.sqrt(2)*A_E/np.sqrt(3)          # selisih dua tepi
u_nref = u_n
terms = np.array([(c_L*u_Lref)**2, (c_n*u_n)**2, (c_nref*u_nref)**2])
u_c = np.sqrt(terms.sum())
share = terms / terms.sum() * 100
# orde-2 (uji kelinieran): d2L/dn_ref2 = 2 L_ref n / n_ref^3
d2 = 2*L_REF*N/N_REF**3
orde2 = 0.5*d2*1.0**2
# ---- Monte Carlo ----
rng = np.random.default_rng(20261208)
M = 1_000_000
Lr = L_REF + rng.uniform(-A_L, A_L, M)
nr = N_REF + rng.uniform(-A_E, A_E, M) - rng.uniform(-A_E, A_E, M)
nn = N + rng.uniform(-A_E, A_E, M) - rng.uniform(-A_E, A_E, M)
Ls = Lr * nn / nr
lo, hi = np.percentile(Ls, [2.5, 97.5])
out = dict(k=k, L=L, c_L=c_L, c_n=c_n, c_nref=c_nref, worst=worst, quad=quad, u_c=u_c, U95=2*u_c,
           share=share.tolist(), orde2=orde2, mc_mean=Ls.mean(), mc_std=Ls.std(ddof=1), mc_lo=lo, mc_hi=hi,
           mc_min=Ls.min(), mc_max=Ls.max(), mc_half=(hi-lo)/2)
for a, b in out.items(): print(a, b)
import os; os.makedirs("img", exist_ok=True); np.save("img/mc_samples.npy", Ls[:200000])

print("\n-- Sensitivitas pergeseran piksel --")
for d in [-3,-2,-1,0,1,2,3]:
    print(f"dn_buku={d:+d}px  L={k*(N+d):.4f} cm  dL={k*d:+.4f} cm  ({k*d/L*100:+.2f}%)")
for d in [-3,-2,-1,0,1,2,3]:
    print(f"dn_ref={d:+d}px  L={L_REF/(N_REF+d)*N:.4f} cm  dL={L_REF/(N_REF+d)*N-L:+.4f} cm  ({(L_REF/(N_REF+d)*N-L)/L*100:+.2f}%)")
print("\n-- Skenario kedalaman: galat L = L*dZ/Z --")
for Z in [30,40,50,60]:
    print(Z, [f"{dz}cm:{dz/Z*100:.1f}%={L*dz/Z:.2f}cm" for dz in [0.5,1.0,2.0]])
print("\n-- GSD model (iPhone 12 Tabel 1 Patonis: f=4 mm, piksel 1,4 um) --")
for Z in [20,30,40,60]:
    print(Z, f"{Z*10*0.0014/4:.3f} mm/px")
print("1 px =", k*10, "mm; 1 mm ruler =", 1/(k*10), "px")
