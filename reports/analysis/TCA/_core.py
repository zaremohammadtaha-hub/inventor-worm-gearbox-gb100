# -*- coding: utf-8 -*-
"""Core TCA geometry for Rev B2 worm gear set (ZA worm, LH, 2-start)."""
import math
import numpy as np

# ---------------- parameters (mm, rad) ----------------
M_AX = 2.0
Q_D = 12.0
Z1 = 2
Z2 = 20
RATIO = Z2 / Z1
A_C = (Q_D + Z2) * M_AX / 2.0          # 32.0
D1 = Q_D * M_AX                         # 24.0
R1 = D1 / 2.0
RA1 = R1 + M_AX                         # 14.0
RF1 = R1 - 1.2 * M_AX                   # 9.6
D2 = Z2 * M_AX                          # 40.0
R2 = D2 / 2.0
RA2 = 21.2
RF2 = 17.65
B1 = 28.0
B2 = 18.0
ALPHA_X_DEG = 20.0                      # ZA axial profile angle (matches Rev B2 worm groove)
ALPHA_X = math.radians(ALPHA_X_DEG)
TAN_AX = math.tan(ALPHA_X)
SEC2_AX = 1.0 + TAN_AX ** 2
GAMMA = math.atan(Z1 / Q_D)
LEAD = Z1 * math.pi * M_AX
K_HELIX = LEAD / (2.0 * math.pi)        # 2.0 mm/rad
PITCH_X = math.pi * M_AX                # 6.283185 mm
HELIX_K_WHEEL = math.tan(GAMMA) / R2    # simplified CAD twist per mm
BACKLASH = 0.38
GROOVE_HALF_PITCH = math.pi * M_AX / 4.0 + BACKLASH / 2.0   # 1.7608 (CAD worm groove at pitch)
H_RIDGE_PITCH = PITCH_X / 2.0 - GROOVE_HALF_PITCH           # 1.3808 (CAD worm ridge at pitch)
PITCH_ANG = 2.0 * math.pi / Z2
SPACE_CENTER_TOP = math.pi / 2.0

# materials
E1 = 210000.0; NU1 = 0.30
E2 = 110000.0; NU2 = 0.33
E_STAR = 1.0 / ((1 - NU1 ** 2) / E1 + (1 - NU2 ** 2) / E2)
N_IN_RPM = 1400.0
OMEGA_IN = 2.0 * math.pi * N_IN_RPM / 60.0
ETA_MESH = 0.80
LOADS = {"rated_0p21kW": 0.21, "reference_0p25kW": 0.25}

def load_torque_kW(P_kW):
    T1 = 9550.0 * P_kW / N_IN_RPM * 1000.0       # N.mm
    T2 = T1 * RATIO * ETA_MESH                    # N.mm
    Ft2 = 2.0 * T2 / D2                           # N
    return T1, T2, Ft2

def wrap_pi(x):
    return (x + np.pi) % (2.0 * np.pi) - np.pi

def wheel_space_coords(Y, beta, helix_twist=True):
    """Map body coordinates (Y,beta) to wheel tooth-space index m and flank offset beta_rel.
    Canonical space m=0 centre is at beta=90deg at Y=0, twisting with simplified helix K_wheel*Y."""
    shift = HELIX_K_WHEEL * Y if helix_twist else 0.0
    m = np.round((beta - (SPACE_CENTER_TOP + shift)) / PITCH_ANG)
    brel = beta - (SPACE_CENTER_TOP + shift + m * PITCH_ANG)
    return m, brel

def worm_N(r, psi, s=1.0):
    c = np.cos(psi); sn = np.sin(psi)
    return np.stack([np.broadcast_to(r, np.shape(c)), -K_HELIX * sn + s * r * TAN_AX * c,
                     K_HELIX * c + s * r * TAN_AX * sn], axis=-1)

def worm_normal_unit(r, psi, s=1.0):
    N = worm_N(r, psi, s)
    W = np.sqrt(r * r * SEC2_AX + K_HELIX ** 2)
    return N / W[..., None], W

def spatial_vel_rel(r, psi, x, s=1.0):
    Z = A_C + r * np.sin(psi)
    return np.stack([-Z / RATIO, A_C - Z,
                     r * np.cos(psi) + x / RATIO], axis=-1)

def mesh_M(r, psi, theta, s=1.0, u0=0.0):
    r = np.asarray(r, float); psi = np.asarray(psi, float)
    c = np.cos(psi); sn = np.sin(psi)
    x = u0 + s * (H_RIDGE_PITCH - (r - R1) * TAN_AX) - K_HELIX * (psi - theta)
    N = worm_N(r, psi, s)
    v = spatial_vel_rel(r, psi, x, s)
    return np.sum(N * v, axis=-1)

def theta_envelope(r, psi, s=1.0, u0=0.0):
    r = np.asarray(r, float); psi = np.asarray(psi, float)
    c = np.cos(psi); sn = np.sin(psi)
    x0 = u0 + s * (H_RIDGE_PITCH - (r - R1) * TAN_AX) - K_HELIX * psi
    Z = A_C + r * sn; Y = r * c
    Nz = K_HELIX * c + s * r * TAN_AX * sn
    Ny = -K_HELIX * sn + s * r * TAN_AX * c
    vX = -Z / RATIO; vY = -r * sn; vZ = Y + x0 / RATIO
    M0 = r * vX + Ny * vY + Nz * vZ
    return -M0 * RATIO / (K_HELIX * Nz)

def envelope_map(r, psi, s=1.0, u0=0.0):
    """Envelope point in wheel body frame; returns dict of arrays."""
    r = np.asarray(r, float); psi = np.asarray(psi, float)
    th = theta_envelope(r, psi, s, u0)
    c = np.cos(psi); sn = np.sin(psi)
    x0 = u0 + s * (H_RIDGE_PITCH - (r - R1) * TAN_AX) - K_HELIX * psi
    x = x0 + K_HELIX * th
    Y = r * c; Z = A_C + r * sn
    th2 = th / RATIO
    c2 = np.cos(th2); s2 = np.sin(th2)
    Xb = x * c2 - Z * s2
    Zb = x * s2 + Z * c2
    rho = np.hypot(Xb, Zb); beta = np.arctan2(Zb, Xb)
    return dict(r=r, psi=psi, theta=th, x=x, Y=Y, Z=Z, Xb=Xb, Zb=Zb, rho=rho, beta=beta, th2=th2)

def contact_points(theta, s=1.0, n=0, npsi=2881, clip=True):
    psi = np.linspace(-np.pi, np.pi, npsi, endpoint=False)
    c = np.cos(psi); sn = np.sin(psi)
    u0 = n * PITCH_X
    A0 = u0 + s * (H_RIDGE_PITCH + R1 * TAN_AX) - K_HELIX * (psi - theta)
    cc = (K_HELIX * A0 * c) / RATIO
    bb = K_HELIX - A_C / RATIO + (s * TAN_AX / RATIO) * (A0 * sn - K_HELIX * c)
    aa = -SEC2_AX * sn / RATIO
    disc = bb * bb - 4.0 * aa * cc
    ok0 = disc >= 0.0
    r = (-bb + np.sqrt(np.maximum(disc, 0.0))) / (2.0 * aa)
    good = ok0 & (r >= RF1) & (r <= RA1)
    if not np.any(good):
        return np.zeros((0, 9))
    ps = psi[good]; rr = r[good]
    x = u0 + s * (H_RIDGE_PITCH - (rr - R1) * TAN_AX) - K_HELIX * (ps - theta)
    Y = rr * np.cos(ps); Z = A_C + rr * np.sin(ps)
    th2 = theta / RATIO
    Xb = x * np.cos(th2) - Z * np.sin(th2)
    Zb = x * np.sin(th2) + Z * np.cos(th2)
    rho = np.hypot(Xb, Zb); beta = np.arctan2(Zb, Xb)
    valid = np.ones(len(rr), bool)
    if clip:
        valid = (np.abs(x) <= B1 / 2.0 + 1e-9) & (np.abs(Y) <= B2 / 2.0 + 1e-9) & (rho >= RF2 - 1e-9) & (rho <= RA2 + 1e-9)
    return np.column_stack([rr, ps, x, Y, Z, rho, beta, np.arange(len(rr)), np.where(valid, 1.0, 0.0)])[valid]

def segments_at(theta, s=1.0, nrange=range(-4, 3), npsi=2881, min_len=0.0):
    psi = np.linspace(-np.pi, np.pi, npsi, endpoint=False)
    c = np.cos(psi); sn = np.sin(psi)
    segs = []
    for n in nrange:
        u0 = n * PITCH_X
        A0 = u0 + s * (H_RIDGE_PITCH + R1 * TAN_AX) - K_HELIX * (psi - theta)
        cc = (K_HELIX * A0 * c) / RATIO
        bb = K_HELIX - A_C / RATIO + (s * TAN_AX / RATIO) * (A0 * sn - K_HELIX * c)
        aa = -SEC2_AX * sn / RATIO
        disc = bb * bb - 4.0 * aa * cc
        ok0 = disc >= 0.0
        r = (-bb + np.sqrt(np.maximum(disc, 0.0))) / (2.0 * aa)
        good = ok0 & (r >= RF1) & (r <= RA1)
        if not np.any(good): continue
        x = u0 + s * (H_RIDGE_PITCH - (r - R1) * TAN_AX) - K_HELIX * (psi - theta)
        Y = r * c; Z = A_C + r * sn; th2 = theta / RATIO
        Xb = x * np.cos(th2) - Z * np.sin(th2); Zb = x * np.sin(th2) + Z * np.cos(th2)
        rho = np.hypot(Xb, Zb); beta = np.arctan2(Zb, Xb)
        valid = good & (np.abs(x) <= B1 / 2.0) & (np.abs(Y) <= B2 / 2.0) & (rho >= RF2) & (rho <= RA2)
        idx = np.flatnonzero(valid)
        if len(idx) == 0: continue
        splits = np.where(np.diff(idx) > 1)[0] + 1
        for run in np.split(idx, splits):
            if len(run) < 2: continue
            P = np.column_stack([x[run], Y[run], Z[run]])
            ds = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
            if ds < min_len: continue
            mid = run[len(run)//2]
            mm, _ = wheel_space_coords(Y[mid], beta[mid], True)
            m = int(mm)
            _, brel = wheel_space_coords(Y[run], beta[run], True)
            brel = brel - m * 0.0  # m already removed in helper
            Nu, W = worm_normal_unit(r[run], psi[run], s)
            segs.append(dict(n=n, s=s, run=run, r=r[run], psi=psi[run], phi=psi[run] - theta, x=x[run],
                             Y=Y[run], Z=Z[run], rho=rho[run], beta=beta[run], beta_rel=brel, m=m,
                             P=P, n_sp=Nu, W=W, length=ds))
    return segs

def Ry_vec(a, v):
    """Rotate vector v=(x,y,z) by +a about +Y (R_y(+a))."""
    ca = math.cos(a); sa = math.sin(a)
    return np.array([v[0] * ca + v[2] * sa, v[1], -v[0] * sa + v[2] * ca])

def q2_env(r, psi, s=1.0, u0=0.0):
    """Envelope wheel body point (Xb,Yb,Zb) + theta_env."""
    r = np.asarray(r, float); psi = np.asarray(psi, float)
    c = np.cos(psi); sn = np.sin(psi)
    x0 = u0 + s * (H_RIDGE_PITCH - (r - R1) * TAN_AX) - K_HELIX * psi
    Z = A_C + r * sn; Y = r * c
    Nz = K_HELIX * c + s * r * TAN_AX * sn
    Ny = -K_HELIX * sn + s * r * TAN_AX * c
    vX = -Z / RATIO; vY = -r * sn; vZ = Y + x0 / RATIO
    M0 = r * vX + Ny * vY + Nz * vZ
    th = -M0 * RATIO / (K_HELIX * Nz)
    x = x0 + K_HELIX * th
    th2 = th / RATIO; c2 = np.cos(th2); s2 = np.sin(th2)
    Xb = x * c2 - Z * s2; Zb = x * s2 + Z * c2
    return np.stack([Xb, Y, Zb], axis=-1), th

def q_surface(r, psi, s=1.0, u0=0.0):
    q, _ = q2_env(r, psi, s, u0); return q

def _num_derivs_q(r, psi, s, u0, hr=2e-4, hp=2e-4):
    q0 = q_surface(r, psi, s, u0)
    qr = (q_surface(r + hr, psi, s, u0) - q_surface(r - hr, psi, s, u0)) / (2 * hr)
    qp = (q_surface(r, psi + hp, s, u0) - q_surface(r, psi - hp, s, u0)) / (2 * hp)
    qrr = (q_surface(r + hr, psi, s, u0) - 2 * q0 + q_surface(r - hr, psi, s, u0)) / hr ** 2
    qpp = (q_surface(r, psi + hp, s, u0) - 2 * q0 + q_surface(r, psi - hp, s, u0)) / hp ** 2
    qrp = (q_surface(r + hr, psi + hp, s, u0) - q_surface(r + hr, psi - hp, s, u0)
           - q_surface(r - hr, psi + hp, s, u0) + q_surface(r - hr, psi - hp, s, u0)) / (4 * hr * hp)
    return q0, qr, qp, qrr, qrp, qpp

def curvature_point(r, psi, theta, s=1.0, u0=0.0, hr=2e-4, hp=2e-4):
    """Relative normal curvature at a contact point (r,psi) at phase theta."""
    c = math.cos(psi); sn = math.sin(psi)
    x = u0 + s * (H_RIDGE_PITCH - (r - R1) * TAN_AX) - K_HELIX * (psi - theta)
    P = np.array([x, r * c, A_C + r * sn])
    Pr = np.array([-s * TAN_AX, c, sn])
    Pp = np.array([-K_HELIX, -r * sn, r * c])
    Prr = np.zeros(3); Prp = np.array([0.0, -sn, c]); Ppp = np.array([0.0, -r * c, -r * sn])
    N = np.cross(Pr, Pp); W = np.linalg.norm(N); n1 = N / W
    I1 = np.array([[Pr @ Pr, Pr @ Pp], [Pr @ Pp, Pp @ Pp]])
    II1 = np.array([[n1 @ Prr, n1 @ Prp], [n1 @ Prp, n1 @ Ppp]])
    # contact-line tangent via dM=0 at fixed theta
    hrM = 1e-5; hpM = 1e-5
    Mr = (mesh_M(r + hrM, psi, theta, s, u0) - mesh_M(r - hrM, psi, theta, s, u0)) / (2 * hrM)
    Mp = (mesh_M(r, psi + hpM, theta, s, u0) - mesh_M(r, psi - hpM, theta, s, u0)) / (2 * hpM)
    drdpsi = -Mp / Mr
    tang = Pr * drdpsi + Pp
    tvec = tang / np.linalg.norm(tang)
    uvec = np.cross(n1, tvec); uvec /= np.linalg.norm(uvec)
    def kap(I, II, ur, up):
        cc = np.linalg.solve(I, np.array([ur, up])); return float(cc @ II @ cc)
    k1 = kap(I1, II1, uvec @ Pr, uvec @ Pp)
    k1_t = kap(I1, II1, tvec @ Pr, tvec @ Pp)
    q0, qr, qp, qrr, qrp, qpp = _num_derivs_q(r, psi, s, u0, hr, hp)
    _, th_env = q2_env(r, psi, s, u0); th2 = float(th_env) / RATIO
    N2 = np.cross(qr, qp); W2 = np.linalg.norm(N2); n2 = N2 / W2
    n2_sp = Ry_vec(th2, n2)                  # body -> spatial: R_y(+th2)
    align = 1.0 if (n2_sp @ n1) >= 0 else -1.0
    ndot = align * (n2_sp @ n1)
    I2 = np.array([[qr @ qr, qr @ qp], [qr @ qp, qp @ qp]])
    II2 = align * np.array([[n2 @ qrr, n2 @ qrp], [n2 @ qrp, n2 @ qpp]])
    u_body = Ry_vec(-th2, uvec); t_body = Ry_vec(-th2, tvec)
    k2 = kap(I2, II2, u_body @ qr, u_body @ qp)
    k2_t = kap(I2, II2, t_body @ qr, t_body @ qp)
    krel = k1 - k2
    return dict(k1=k1, k2=k2, krel=krel, R_eq=1.0 / abs(krel), krel_along=k1_t - k2_t,
                k1_along=k1_t, k2_along=k2_t, ndot=ndot, tvec=tvec, uvec=uvec, n1=n1,
                th_env=float(th_env) - theta, q0=q0, P=P, Mr=Mr, Mp=Mp, drdpsi=drdpsi)

if __name__ == "__main__":
    P = contact_points(0.0, 1.0, -1, npsi=2881)
    for frac in [0.05, 0.2, 0.4, 0.6, 0.8, 0.95]:
        idx = int(frac * (len(P) - 1))
        r, ps = P[idx, 0], P[idx, 1]
        res = curvature_point(r, ps, 0.0, 1.0, -1 * PITCH_X)
        print(f"Y={P[idx,3]:6.2f} rho={P[idx,5]:6.2f} r={r:.3f} psi={math.degrees(ps):7.2f} "
              f"k1={res['k1']:+.5f} k2={res['k2']:+.5f} krel={res['krel']:+.5f} R={res['R_eq']:7.3f} "
              f"krel_t={res['krel_along']:+.2e} ndot={res['ndot']:.6f} thdiff={res['th_env']:.2e}")
