#!/usr/bin/env python3
"""
AIVFX texture generator: vẽ toàn bộ texture VFX bằng công thức toán (không dùng model sinh ảnh).

Cách dùng (chạy từ thư mục gốc project):
    python3 Tools/gen_textures.py                 # ghi đè vào Textures/ của package
    python3 Tools/gen_textures.py /duong/dan/khac  # ghi ra thư mục khác để thử

Cần: Python 3.9+, numpy, pillow  ->  pip3 install numpy pillow

Texture đơn sắc (glow, star, ring, smoke...): RGB trắng, hình nằm ở alpha -> màu lấy từ particle.
T_Flame_4x4: flipbook lửa loop, RGB = lõi sáng, alpha = hình lửa -> tô màu bằng particle.
T_Explosion_8x8: flipbook nổ có màu sẵn -> dùng blend alpha, color trắng.
Đổi seed / tham số trong từng mục rồi chạy lại, Unity sẽ tự import lại.
"""
import numpy as np
from PIL import Image


def gaussian_filter(a, sigma):
    """Gaussian blur thuần numpy (giống scipy.ndimage.gaussian_filter: mode reflect, truncate 4)."""
    a = np.asarray(a, np.float32)
    r = int(4.0 * sigma + 0.5)
    x = np.arange(-r, r + 1, dtype=np.float64)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    out = a
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r, r)
        p = np.pad(out, pad, mode="symmetric").astype(np.float64)
        acc = np.zeros(out.shape, np.float64)
        n = out.shape[axis]
        for i, w in enumerate(k):
            acc += w * (p[i:i + n, :] if axis == 0 else p[:, i:i + n])
        out = acc.astype(np.float32)
    return out
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "Textures")  # package defaults
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

# ======================= 1. Texture đơn (128px) =======================


def grid(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    x = (x + 0.5) / n * 2 - 1
    y = (y + 0.5) / n * 2 - 1
    return x, y


def save_mask(name, a, rgb=None):
    a = np.clip(a, 0, 1)
    n = a.shape[0]
    img = np.zeros((n, n, 4), np.float32)
    img[..., :3] = 1.0 if rgb is None else rgb
    img[..., 3] = a
    Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"))


def fbm(n, octaves=5, seed=0, tile=True):
    r = np.random.default_rng(seed)
    acc = np.zeros((n, n), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = 4 * 2 ** o
        base = r.random((s, s)).astype(np.float32)
        img = Image.fromarray((base * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
        acc += amp * (np.asarray(img, np.float32) / 255)
        tot += amp
        amp *= 0.5
    return acc / tot


N = 128
x, y = grid(N)
r = np.sqrt(x * x + y * y)
ang = np.arctan2(y, x)

# soft glow: smooth falloff, zero at edge
save_mask("T_Glow", np.clip(1 - r, 0, 1) ** 2.2)
# hard dot (core) for sparks
save_mask("T_Dot", np.clip((1 - r) * 3, 0, 1) ** 1.5 * (r < 1))
# 4-point star / twinkle
star = np.exp(-np.abs(x) * 26) * np.exp(-np.abs(y) * 2.2) + np.exp(-np.abs(y) * 26) * np.exp(-np.abs(x) * 2.2)
star += 0.9 * np.clip(1 - r * 2.2, 0, 1) ** 2
save_mask("T_Star", np.clip(star, 0, 1) * np.clip(1 - r, 0, 1) ** 0.5)
# ring / shockwave
ring = np.exp(-((r - 0.78) / 0.07) ** 2) + 0.35 * np.exp(-((r - 0.70) / 0.18) ** 2)
save_mask("T_Ring", np.clip(ring, 0, 1) * (r < 1))
# thin rim: crisp edge with a faint inner falloff (shields, bubbles, portals)
ring_thin = np.exp(-((r - 0.85) / 0.035) ** 2) + 0.18 * np.exp(-((r - 0.78) / 0.10) ** 2)
save_mask("T_RingThin", np.clip(ring_thin, 0, 1) * (r < 1))
# spark streak (for stretched billboard: long along X? Unity stretched uses texture vertical axis -> make it along Y)
streak = np.exp(-(x / 0.12) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** 1.5
save_mask("T_Streak", np.clip(streak * 1.2, 0, 1))
# smoke puff: noisy soft blob
n1 = fbm(N, 5, seed=3)
smoke = np.clip(1 - r, 0, 1) ** 1.3 * (0.45 + 0.9 * n1)
smoke = gaussian_filter(smoke, 1.2)
save_mask("T_Smoke", np.clip(smoke * 1.15, 0, 1) * np.clip(1 - r, 0, 1) ** 0.4)
# confetti: 2x2 sheet of shapes (rect, circle, triangle, squiggle) - uses texture sheet random row
M = 64
cx, cy = grid(M)
rect = ((np.abs(cx) < 0.45) & (np.abs(cy) < 0.8)).astype(np.float32)
circ = (np.sqrt(cx ** 2 + cy ** 2) < 0.6).astype(np.float32)
tri = ((cy < 0.6) & (cy > -0.7 + 0) & (np.abs(cx) < (0.6 - cy) * 0.55)).astype(np.float32)
sq = ((np.abs(cy - 0.25 * np.sin(cx * 7)) < 0.18) & (np.abs(cx) < 0.85)).astype(np.float32)
sheet = np.zeros((M * 2, M * 2), np.float32)
# Unity texture sheet frame 0 = top-left
sheet[:M, :M], sheet[:M, M:], sheet[M:, :M], sheet[M:, M:] = rect, circ, tri, sq
save_mask("T_Confetti_2x2", gaussian_filter(sheet, 0.6))
# swirl/magic trail sprite
sw = np.exp(-((r - 0.55) / 0.12) ** 2) * np.clip(np.sin(ang * 1.0 + r * 6) * 0.5 + 0.5, 0, 1) ** 3
save_mask("T_Swirl", np.clip(sw * 1.6, 0, 1) * (r < 1))
# heart (casual games love hearts)
hx, hy = x * 1.25, -y * 1.25 + 0.25
heart = (hx ** 2 + hy ** 2 - 1) ** 3 - hx ** 2 * hy ** 3
save_mask("T_Heart", gaussian_filter((heart < 0).astype(np.float32), 1.0))



# ======================= 2. Flipbook nổ 8x8 & lửa 4x4 =======================
def ramp(h,stops):
    stops=np.array(stops,np.float32); o=np.zeros(h.shape+(3,),np.float32)
    for c in range(3): o[...,c]=np.interp(h,stops[:,0],stops[:,c+1])
    return o
def loopnoise(x,y,t,seed,oct=4):
    r=np.random.default_rng(seed); acc=np.zeros_like(x); amp=1; tot=0
    for o in range(oct):
        f=2**o*1.7
        for k in range(3):
            a=r.uniform(0,2*np.pi); ph=r.uniform(0,2*np.pi); tf=r.integers(1,3)*(1 if o<2 else 2)
            acc+=amp*np.sin(f*(x*np.cos(a)+y*np.sin(a))*3+ph+2*np.pi*t*tf)
            tot+=amp
        amp*=.55
    return acc/tot*0.5+0.5
# ---- Explosion 8x8 x 128 ----
cells,cs=8,128; F=cells*cells
fx,fy=grid(cs); big=np.zeros((cells*cs,cells*cs,4),np.float32)
r=np.random.default_rng(5); K=16
dirs=r.uniform(0,2*np.pi,K); dist=r.uniform(.1,.5,K); sz=r.uniform(.38,.62,K); hot=r.uniform(.7,1.1,K)
for i in range(F):
    t=i/(F-1); e=1-(1-t)**6
    dens=np.zeros_like(fx); heatacc=np.zeros_like(fx)
    for k in range(K):
        cx=np.cos(dirs[k])*dist[k]*(.2+.8*e); cy=np.sin(dirs[k])*dist[k]*(.2+.8*e)-.18*t
        rad=sz[k]*(.45+.65*e)
        d=np.sqrt((fx-cx)**2+(fy-cy)**2)/rad
        b=np.clip(1-d,0,1)**1.4
        dens=dens+b; heatacc=np.maximum(heatacc,b*hot[k])
    n=loopnoise(fx*1.6,fy*1.6,t*0.5,3)
    dens=np.clip(1-np.exp(-dens*1.6),0,1)*(0.65+0.7*n)
    dens=np.clip(dens*1.25,0,1)
    heat=np.clip(heatacc*(1.25-1.35*t)+(n-.5)*.3,0,1)
    col=ramp(heat,[[0,.16,.14,.14],[.25,.45,.12,.06],[.45,.95,.32,.06],[.7,1,.65,.15],[.9,1,.95,.6],[1,1,1,.95]])
    a=dens*np.clip((1-t)/0.35,0,1)**0.8
    a*=np.clip((1-np.maximum(abs(fx),abs(fy)))*8,0,1)
    a=gaussian_filter(a,.6)
    rr,cc=divmod(i,cells); big[rr*cs:(rr+1)*cs,cc*cs:(cc+1)*cs,:3]=col; big[rr*cs:(rr+1)*cs,cc*cs:(cc+1)*cs,3]=a
Image.fromarray((np.clip(big,0,1)*255+.5).astype(np.uint8),"RGBA").save(os.path.join(OUT,"T_Explosion_8x8.png"))
# ---- Flame 4x4 x 128 loop, grayscale (alpha) ----
cells,cs=4,128; F=16; big=np.zeros((cells*cs,cells*cs,4),np.float32); fx,fy=grid(cs)
for i in range(F):
    t=i/F
    up=-(fy)  # +1 top
    n=loopnoise(fx*1.2,fy*1.2+t*0,t,9)
    n2=loopnoise(fx*2.4,fy*2.4,t,12)
    sway=(n-.5)*0.45*np.clip((up+1)/2,0,1)**1.5
    h=np.clip((up+0.85)/1.75,0,1)          # 0 bottom .. 1 top
    w=0.62*np.sqrt(np.clip(1-h,0,1))*np.clip(h*6,0,1)**0.35+1e-3
    d=np.abs(fx-sway)/w
    body=np.clip(1-d,0,1)**0.8*np.clip(h*8,0,1)
    body*=np.clip(1.25-h*1.1-(n2-.5)*0.9,0,1)
    a=gaussian_filter(np.clip(body*1.5,0,1),.8)
    # core: brighter rgb at bottom -> encode core in RGB (white core, gray outer) for two-tone tint
    core=np.clip(1-d*1.6,0,1)*np.clip(1-h*1.6,0,1)
    rgb=np.clip(.55+.45*core*2,0,1)
    rr,cc=divmod(i,cells)
    for c in range(3): big[rr*cs:(rr+1)*cs,cc*cs:(cc+1)*cs,c]=rgb
    big[rr*cs:(rr+1)*cs,cc*cs:(cc+1)*cs,3]=a
Image.fromarray((np.clip(big,0,1)*255+.5).astype(np.uint8),"RGBA").save(os.path.join(OUT,"T_Flame_4x4.png"))

print("[AIVFX] textures written to", os.path.abspath(OUT))
