"""Perambatan ketidakpastian panjang buku (diferensial + Monte Carlo).

Model: L = L_ref * n / n_ref  (L_ref: cm; n, n_ref: piksel)
"""
import numpy as np

L_REF, N_REF, N = 20.0, 1178.0, 1276.0   # data studi kasus
A_L, A_E = 0.05, 0.5     # setengah lebar: L_ref (cm), satu tepi (piksel)

k = L_REF / N_REF
L = k * N

# --- 1) diferensial total: koefisien sensitivitas dan anggaran ---
c = np.array([N / N_REF, L_REF / N_REF, -L_REF * N / N_REF**2])
maks = np.array([0.05, 1.0, 1.0])          # L_ref, n, n_ref (batas maks.)
u = np.array([A_L / np.sqrt(3),            # persegi panjang
              np.sqrt(2) * A_E / np.sqrt(3),   # selisih dua tepi
              np.sqrt(2) * A_E / np.sqrt(3)])
print("L =", round(L, 4), "cm")
print("c_i =", c.round(6))
print("batas maksimum =", round(float(np.abs(c) @ maks), 4), "cm")
uc = np.sqrt(((c * u) ** 2).sum())
print("u_c =", round(float(uc), 4), "cm; U(k=2) =", round(2 * uc, 3))
print("kontribusi u^2 (%) =", ((c * u) ** 2 / uc**2 * 100).round(1))

# --- 2) Monte Carlo (10^6 percobaan) ---
rng = np.random.default_rng(20261208)
M = 1_000_000
Lr = L_REF + rng.uniform(-A_L, A_L, M)
nr = N_REF + rng.uniform(-A_E, A_E, M) - rng.uniform(-A_E, A_E, M)
nn = N + rng.uniform(-A_E, A_E, M) - rng.uniform(-A_E, A_E, M)
Ls = Lr * nn / nr
lo, hi = np.percentile(Ls, [2.5, 97.5])
print("MC: rata-rata =", round(Ls.mean(), 4),
      " std =", round(Ls.std(ddof=1), 4))
print("MC: interval 95% =", round(lo, 3), "-", round(hi, 3), "cm")
