"""typosong_core — mesin video "lirik diketik seperti kode" (9:16) untuk lagu apa saja.

Satu mesin, tiga gaya isi video: kode Go, Rust, atau Python.
Dipakai oleh typosong_go.py, typosong_rust.py, typosong_python.py dan typosong.py.
"""
import argparse
import math
import os
import re
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MONO = os.path.join(HERE, "fonts", "mono.ttf")
SANS = os.path.join(HERE, "fonts", "sans.ttf")
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac")

# ───────────── palet warna ─────────────
PUNCT = (201, 209, 217)
CYAN = (61, 214, 245)
YELLOW = (255, 216, 102)
ORANGE = (255, 169, 77)
GREEN = (126, 231, 135)
PURPLE = (181, 140, 255)
PINK = (255, 107, 139)
BLUE = (108, 166, 255)
GRAY = (110, 124, 140)
ARG_COLS = [ORANGE, GREEN, PURPLE, CYAN, BLUE]


# ───────────── lirik -> baris kode (Go / Rust / Python) ─────────────
def clean(s):
    out = []
    for ch in s.lower():
        if ch.isalnum():
            out.append(ch)
        elif ch.isspace() or ch == "-":
            out.append(" ")
    return "".join(out).split()


def pascal(words):
    return "".join(w[:1].upper() + w[1:] for w in words if w)


def snake(words):
    return "_".join(w for w in words if w)


class Lang:
    def __init__(self, key, comment, member, method, name, indent, header, footer):
        self.key, self.comment, self.member = key, comment, member
        self.method, self.name = method, name  # fungsi penamaan method & nama fungsi header
        self.indent, self.header, self.footer = indent, header, footer


def _go_header(t):
    return [[("package ", PINK), ("main", CYAN)], [("func ", PINK), (t, YELLOW), ("() {", PUNCT)]]


def _rust_header(t):
    return [[("use ", PINK), ("std", CYAN), ("::", PUNCT), ("io", CYAN), (";", PUNCT)],
            [("fn ", PINK), (t, YELLOW), ("() ", PUNCT), ("-> ", PINK), ("Result", CYAN), ("<()> {", PUNCT)]]


def _py_header(t):
    return [[("import ", PINK), ("music", CYAN)], [("def ", PINK), (t, YELLOW), ("():", PUNCT)]]


LANGS = {
    "go": Lang("go", "//", ".", pascal, pascal, lambda i: 4 + 4 * ((i // 2) % 2),
               _go_header, [[("}", PUNCT)]]),
    "rust": Lang("rust", "//", "::", snake, snake, lambda i: 4,
                 _rust_header, [[("Ok(())", GREEN)], [("}", PUNCT)]]),
    "python": Lang("python", "#", ".", snake, snake, lambda i: 4,
                   _py_header, [[("return ", PINK), ("None", ORANGE)]]),
}


def args_segs(words):
    segs = []
    for i, a in enumerate(words):
        if i > 0:
            segs.append((", ", PUNCT))
        segs.append((a, ARG_COLS[i % len(ARG_COLS)]))
    return segs


def to_code(raw, idx, lang):
    L = lang
    main, comment = raw, ""
    a = raw.find("(")
    if a >= 0:
        b = raw.find(")", a)
        if b > 0:
            comment = raw[a + 1:b].strip()
            main = (raw[:a] + " " + raw[b + 1:]).strip()
    w = clean(main)
    semi = [(";", PUNCT)] if L.key == "rust" else []
    dot = (L.member, PUNCT)
    s = []
    if len(w) == 1:
        s = [(w[0], CYAN), (".", PUNCT), (L.method(["say"]), YELLOW), ("()", PUNCT)] + semi
    elif len(w) >= 2:
        k = idx % 4
        if k == 0:  # recv.method(args)
            m, rest = w[1:3], w[3:]
            s = [(w[0], CYAN), (".", PUNCT), (L.method(m), YELLOW), ("(", PUNCT)] + args_segs(rest) + [(")", PUNCT)] + semi
        elif k == 1:  # assignment
            m, rest = w[2:4], w[4:]
            if L.key == "go":
                head = [(w[0], BLUE), (" := ", PINK)]
            elif L.key == "rust":
                head = [("let ", PINK), (w[0], BLUE), (" = ", PUNCT)]
            else:
                head = [(w[0], BLUE), (" = ", PUNCT)]
            s = head + [(w[1], CYAN), dot, (L.method(m), YELLOW), ("(", PUNCT)] + args_segs(rest) + [(")", PUNCT)] + semi
        elif k == 2:  # return chain
            m1, c1, m2, rest = w[1:2], w[2:3], w[3:4], w[4:]
            s = [("return ", PINK), (w[0], CYAN), (".", PUNCT), (L.method(m1), YELLOW), ("(", PUNCT)]
            s += args_segs(c1) + [(")", PUNCT)]
            if m2:
                s += [(".", PUNCT), (L.method(m2), YELLOW), ("(", PUNCT)] + args_segs(rest) + [(")", PUNCT)]
            if L.key == "rust":
                s += [("?", PINK)]
            s += semi
        else:  # print / println
            if L.key == "go":
                s = [("fmt", CYAN), (".", PUNCT), ("Println", YELLOW), ("(", PUNCT)]
            elif L.key == "rust":
                s = [("println!", YELLOW), ("(", PUNCT)]
            else:
                s = [("print", YELLOW), ("(", PUNCT)]
            s += [('"' + " ".join(w) + '"', GREEN), (")", PUNCT)] + semi
    if comment:
        if s:
            s.append(("  ", PUNCT))
        s.append((L.comment + " " + "_".join(clean(comment)), GRAY))
    return s


def seg_cols(segs):
    return sum(len(t) for t, _ in segs)


def lyric_weight(raw):
    """Bobot panjang baris (tidak tergantung bahasa kode) untuk pembagian waktu."""
    return max(len(" ".join(clean(raw))), 14)


# ───────────── file & lagu ─────────────
def audio_duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", path])
    return float(out.decode().strip())


def parse_time(s):
    s = s.strip()
    if ":" in s:
        m, sec = s.split(":", 1)
        return float(m) * 60 + float(sec)
    return float(s)


def read_lines(path):
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            t = line.strip()
            if t and not t.startswith("#"):
                out.append(t)
    return out


def title_words(text):
    return clean(re.sub(r"[_\-]+", " ", text))


def resolve_song(a):
    """--song FOLDER: audio, lyrics.txt, timing.txt (opsional), hasil mp4 semua di folder itu."""
    if a.song:
        d = a.song
        if not os.path.isdir(d):
            sys.exit(f"folder lagu tidak ditemukan: {d}")
        if not a.audio:
            cand = sorted(f for f in os.listdir(d) if f.lower().endswith(AUDIO_EXT))
            if not cand:
                sys.exit(f"tidak ada file audio (mp3/wav/m4a/flac/ogg) di {d}")
            a.audio = os.path.join(d, cand[0])
        if not a.lyrics:
            a.lyrics = os.path.join(d, "lyrics.txt")
        if not a.timing and os.path.exists(os.path.join(d, "timing.txt")):
            a.timing = os.path.join(d, "timing.txt")
        if not a.title:
            a.title = os.path.basename(os.path.normpath(d))
    if not a.audio:
        sys.exit("isi --song FOLDER atau --audio file.mp3")
    if not a.lyrics:
        a.lyrics = "lyrics.txt"
    if not a.title:
        a.title = os.path.splitext(os.path.basename(a.audio))[0]
    if not os.path.exists(a.lyrics):
        sys.exit(f"file lirik tidak ada: {a.lyrics}")


# ───────────── analisis audio: bagian vokal & batas frasa ─────────────
def analyze_audio(path):
    """Kembalikan (bagian_vokal, kandidat_batas_frasa). Satu kali decode ffmpeg."""
    try:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", path, "-af", "highpass=f=250,lowpass=f=3500",
             "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    except Exception:
        return [], []
    x = np.frombuffer(raw, dtype=np.float32)
    if len(x) < 8000 * 2:
        return [], []
    # 1) bagian vokal dari envelope RMS 50 ms
    win = 400
    n = len(x) // win
    rms = np.sqrt((x[:n * win].reshape(n, win) ** 2).mean(1))
    rms = np.convolve(rms, np.ones(5) / 5, mode="same")
    thr = 0.6 * np.sort(rms)[int(n * 0.6)]
    dt = 0.05
    segs, start, last, quiet = [], None, None, 0
    for i, v in enumerate(rms):
        if v > thr:
            if start is None:
                start = i
            last, quiet = i, 0
        elif start is not None:
            quiet += 1
            if quiet * dt > 1.0:
                if (last - start) * dt >= 1.0:
                    segs.append([start * dt, (last + 1) * dt])
                start = None
    if start is not None and (last - start) * dt >= 1.0:
        segs.append([start * dt, (last + 1) * dt])
    # 2) onset (spectral flux) -> celah >= 0,5 detik = batas frasa
    nper, hop = 512, 80
    nfr = (len(x) - nper) // hop
    if nfr < 10:
        return segs, []
    idx = np.arange(nper)[None, :] + hop * np.arange(nfr)[:, None]
    spec = np.abs(np.fft.rfft(x[idx] * np.hanning(nper), axis=1))
    flux = np.maximum(0, np.diff(np.log1p(30 * spec[:, 8:128]), axis=0)).sum(1)
    flux = np.convolve(flux, np.ones(3) / 3, mode="same")
    ft = (np.arange(len(flux)) + 1) * hop / 8000.0
    h = np.percentile(flux, 85)
    on, lastt = [], -1.0
    for i in range(1, len(flux) - 1):
        if flux[i] >= h and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1] and ft[i] - lastt >= 0.18:
            on.append(ft[i])
            lastt = ft[i]
    cands = [b - 0.12 for a_, b in zip(on[:-1], on[1:]) if b - a_ >= 0.5]
    return segs, cands


def auto_schedule(weights, segs, cands):
    """Bagi baris ke bagian vokal (utuh per baris), lalu rapatkan ke batas frasa terdekat."""
    nl = len(weights)
    segs = [list(s) for s in segs]
    while len(segs) > nl:
        segs.remove(min(segs, key=lambda s: s[1] - s[0]))
    total = sum(s[1] - s[0] for s in segs)
    ideal = [nl * (s[1] - s[0]) / total for s in segs]
    count = [max(1, int(v)) for v in ideal]
    frac = [v - int(v) for v in ideal]
    while sum(count) < nl:
        b = max(range(len(frac)), key=lambda i: frac[i])
        count[b] += 1
        frac[b] = -1
    while sum(count) > nl:
        b = max(range(len(count)), key=lambda i: count[i])
        count[b] -= 1
    starts, ends, k = [0.0] * nl, [0.0] * nl, 0
    for si, s in enumerate(segs):
        c = count[si]
        w = sum(weights[k:k + c])
        t = s[0]
        st = []
        for j in range(c):
            st.append(t)
            t += (s[1] - s[0]) * weights[k + j] / w
        # snap batas antar-baris ke celah frasa terdekat (toleransi: 35% panjang slot)
        for j in range(1, c):
            slot = (s[1] - s[0]) * weights[k + j] / w
            tol = max(0.9, 0.35 * slot)
            near = [cd for cd in cands if abs(cd - st[j]) <= tol and cd > st[j - 1] + 0.8]
            if near:
                st[j] = min(near, key=lambda cd: abs(cd - st[j]))
        for j in range(c):
            starts[k + j] = st[j]
            nxt = st[j + 1] - 0.25 if j + 1 < c else s[1] - 0.2
            ends[k + j] = max(nxt, st[j] + 0.8)
        k += c
    return starts, ends


# ───────────── world: semua baris kode digambar sekali ─────────────
class World:
    pass


def build_world(lines, font_px):
    font = ImageFont.truetype(MONO, int(round(font_px)))
    char_w = font.getlength("M")
    line_h = font_px * 1.95
    max_cols = max(l["cols"] for l in lines)
    pad_l, pad_top = char_w * 10, line_h * 8
    ww = int(pad_l * 2 + max_cols * char_w) + 8
    wh = int(pad_top * 2 + len(lines) * line_h) + 8
    img = Image.new("RGB", (ww, wh), (0, 0, 0))  # hitam = aditif
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        col = l["indent"]
        base = pad_top + (i + 0.5) * line_h + font_px * 0.34
        for text, c in l["segs"]:
            d.text((pad_l + col * char_w, base), text, font=font, fill=c, anchor="ls")
            col += len(text)
    w = World()
    w.img = np.ascontiguousarray(np.asarray(img))
    w.char_w, w.line_h, w.pad_l, w.pad_top, w.font_px = char_w, line_h, pad_l, pad_top, font_px
    return w


def world_meta(wd):
    return dict(char_w=wd.char_w, line_h=wd.line_h, pad_l=wd.pad_l, pad_top=wd.pad_top, font_px=wd.font_px)


def typed_cols(l, t):
    if t < l["start"]:
        return 0
    if t >= l["end"] or l["end"] <= l["start"]:
        return l["cols"]
    p = (t - l["start"]) / (l["end"] - l["start"])
    return l["indent"] + int(math.ceil(p * (l["cols"] - l["indent"])))


def plan_frames(lines, wd, W, n, fps):
    dt = 1.0 / fps
    z0 = W / (15.5 * wd.char_w)
    starts = np.array([l["start"] for l in lines])
    out, camx, camy = [], 0.0, 0.0
    for f in range(n):
        t = f * dt
        active = int(max(0, np.searchsorted(starts, t, side="right") - 1))
        typed = [typed_cols(l, t) for l in lines]
        l = lines[active]
        cur_x = wd.pad_l + typed[active] * wd.char_w
        tx = max(cur_x - 3 * wd.char_w, wd.pad_l + l["indent"] * wd.char_w + 5 * wd.char_w)
        ty = wd.pad_top + (active + 0.5) * wd.line_h
        if f == 0:
            camx, camy = tx, ty
        camx += (tx - camx) * (1 - math.exp(-dt * 9))
        camy += (ty - camy) * (1 - math.exp(-dt * 5.5))
        punch = 0.07 * math.exp(-(t - l["start"]) * 5) if t >= l["start"] else 0.0
        typing = l["start"] <= t < l["end"]
        out.append(dict(
            t=t, cx=camx, cy=camy,
            zoom=z0 * (1 + 0.04 * math.sin(t * 0.8) + punch),
            rot=0.05 * math.sin(t * 0.55 + 0.5),
            shear=0.08 * math.sin(t * 0.4),
            tilt=math.sin(t * 0.5 + 1),
            typed=typed, active=active,
            cursor_on=typing or int(t / 0.5) % 2 == 0,
        ))
    return out


# ───────────── renderer ─────────────
def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Renderer:
    def __init__(self, W, H, wd, credit_text, credit_y, dur):
        cv2.setNumThreads(1)
        self.W, self.H, self.wd, self.dur = W, H, wd, dur
        self.sw, self.sh = W // 4 + 1, H // 4 + 1
        sy, sx = np.mgrid[0:self.sh, 0:self.sw].astype(np.float32)
        self.sdx = sx * 4 - W / 2
        self.sdy = sy * 4 - 0.40 * H
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
        ny = ys / H
        nx = (xs - W / 2) / (W / 2)
        vig = 1 - 0.38 * nx * nx
        vmask = smoothstep(0.02, 0.2, ny) * (1 - smoothstep(0.62, 0.82, ny))
        self.vmask = vmask.astype(np.float32)
        self.k_static = (vig * vmask).astype(np.float32)
        self.base = np.stack([6 + 4 * (1 - ny), 8 + 5 * (1 - ny), 15 + 9 * (1 - ny)], -1).astype(np.float32)
        px = int(H * 0.0235)
        font = ImageFont.truetype(SANS, px)
        track = px * 0.16
        total = sum(font.getlength(c) + track for c in credit_text) - track
        wi, hi = int(total) + 16, px * 2 + 8
        cimg = Image.new("L", (wi, hi), 0)
        d = ImageDraw.Draw(cimg)
        x = 8.0
        for c in credit_text:
            d.text((x, px * 1.35), c, font=font, fill=255, anchor="ls")
            x += font.getlength(c) + track
        self.credit = np.asarray(cimg, dtype=np.float32) / 255.0
        self.cx0 = W // 2 - wi // 2
        self.cy0 = int(H * credit_y) - hi // 2

    def frame(self, p):
        W, H, wd = self.W, self.H, self.wd
        cs, sn = math.cos(p["rot"]), math.sin(p["rot"])
        depth = 1 + 0.16 * p["tilt"] * (self.sdy / H)
        zd = p["zoom"] * depth
        ux = (self.sdx - p["shear"] * self.sdy) / zd
        uy = self.sdy / zd
        wx_s = (p["cx"] + ux * cs - uy * sn).astype(np.float32)
        wy_s = (p["cy"] + ux * sn + uy * cs).astype(np.float32)
        wx = cv2.resize(wx_s, (self.sw * 4, self.sh * 4), interpolation=cv2.INTER_LINEAR)[:H, :W].copy()
        wy = cv2.resize(wy_s, (self.sw * 4, self.sh * 4), interpolation=cv2.INTER_LINEAR)[:H, :W].copy()

        nl = len(p["typed"])
        fl = (p["cy"] - wd.pad_top) / wd.line_h
        br = np.zeros(nl + 2, np.float32)
        br[1:-1] = np.clip(1 - 0.62 * np.abs(np.arange(nl) + 0.5 - fl), 0.07, 1)
        reveal = np.zeros(nl + 2, np.float32)
        reveal[1:-1] = wd.pad_l + np.array(p["typed"], dtype=np.float32) * wd.char_w

        li = np.floor((wy - wd.pad_top) / wd.line_h).astype(np.int32) + 1
        np.clip(li, 0, nl + 1, out=li)
        k = br[li] * self.k_static
        k *= (wx >= 0) & (wx < reveal[li])

        cm = None
        if p["cursor_on"]:
            cur_x0 = reveal[p["active"] + 1]
            cur_w = wd.char_w * 0.14
            cur_cy = wd.pad_top + (p["active"] + 0.5) * wd.line_h
            cur_h = wd.font_px * 0.62
            cm = (li == p["active"] + 1) & (wx >= cur_x0) & (wx <= cur_x0 + cur_w) & (np.abs(wy - cur_cy) <= cur_h)

        # hanya ambil potongan world yang terlihat kamera (aman untuk lirik sangat panjang)
        ih, iw = wd.img.shape[:2]
        x0 = max(0, int(math.floor(float(wx_s.min()))) - 2)
        x1 = min(iw, int(math.ceil(float(wx_s.max()))) + 3)
        y0 = max(0, int(math.floor(float(wy_s.min()))) - 2)
        y1 = min(ih, int(math.ceil(float(wy_s.max()))) + 3)
        if x1 > x0 + 1 and y1 > y0 + 1:
            wx -= x0
            wy -= y0
            sample = cv2.remap(wd.img[y0:y1, x0:x1], wx, wy, cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            out = sample.astype(np.float32)
            out *= k[..., None]
            out += self.base
        else:
            out = self.base.copy()

        if cm is not None and cm.any():
            out += (255 - out) * (cm * self.vmask)[..., None]

        small = cv2.resize(out, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        small -= 70
        np.maximum(small, 0, out=small)
        small = cv2.GaussianBlur(small, (0, 0), 4.0)
        small = cv2.GaussianBlur(small, (0, 0), 4.0)
        small *= 1.25
        out += cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)

        ca = 0.62 * float(smoothstep(0.4, 1.4, p["t"]))
        ch, cw = self.credit.shape
        cy0, cx0 = max(self.cy0, 0), max(self.cx0, 0)
        cy1, cx1 = min(self.cy0 + ch, H), min(self.cx0 + cw, W)
        if cy1 > cy0 and cx1 > cx0:
            a = self.credit[cy0 - self.cy0:cy1 - self.cy0, cx0 - self.cx0:cx1 - self.cx0][..., None] * ca
            out[cy0:cy1, cx0:cx1] = out[cy0:cy1, cx0:cx1] * (1 - a) + 235 * a

        fade = float(smoothstep(0, 0.5, p["t"]) * smoothstep(0, 1.1, self.dur - p["t"]))
        return cv2.convertScaleAbs(out, alpha=fade)


# ───────────── paralel (world dibagi lewat shared memory) & encoder ─────────────
_R = None
_SHM = None


def _init_worker(W, H, meta, shm_name, shape, credit, credit_y, dur):
    global _R, _SHM
    from multiprocessing import shared_memory
    _SHM = shared_memory.SharedMemory(name=shm_name)
    wd = World()
    wd.img = np.ndarray(shape, dtype=np.uint8, buffer=_SHM.buf)
    wd.__dict__.update(meta)
    _R = Renderer(W, H, wd, credit, credit_y, dur)


def _work(p):
    return _R.frame(p).tobytes()


def pick_encoder(choice):
    """NVENC = encode di GPU NVIDIA. Otomatis kembali ke CPU kalau tidak tersedia."""
    if choice in ("auto", "nvenc"):
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.2",
                            "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
        if r.returncode == 0:
            return ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0"], "GPU NVENC"
        if choice == "nvenc":
            print("NVENC tidak tersedia di ffmpeg/driver ini, pakai CPU.")
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"], "CPU x264"


# ───────────── bangun satu video ─────────────
def build_lines(raw, lang_key, title):
    L = LANGS[lang_key]
    tw = title_words(title) or ["song"]
    fname = L.name(tw)
    lines = []
    for segs in L.header(fname):
        lines.append(dict(segs=segs, indent=0))
    nh = len(lines)
    for i, r in enumerate(raw):
        s = to_code(r, i, L) or [(L.comment + " ...", GRAY)]
        lines.append(dict(segs=s, indent=L.indent(i)))
    for segs in L.footer:
        lines.append(dict(segs=segs, indent=4 if (L.key != "go" and segs[0][0] != "}") else 0))
    for l in lines:
        l["cols"] = l["indent"] + seg_cols(l["segs"])
    return lines, nh, len(L.footer)


def apply_schedule(lines, nh, nf, starts, ends, dur):
    nl = len(starts)
    for i in range(nl):
        lines[nh + i]["start"], lines[nh + i]["end"] = starts[i], ends[i]
    h = max(starts[0] - 0.15, 0.6)
    for j in range(nh):  # header diketik cepat sebelum lirik pertama
        lines[j]["start"] = 0.1 + h * 0.9 * j / nh
        lines[j]["end"] = 0.1 + h * 0.9 * (j + 0.8) / nh
    t0 = max(dur - 1.9, ends[-1] + 0.2)
    t0 = min(t0, dur - 0.9 - 0.5 * nf)
    for j in range(nf):
        lines[nh + nl + j]["start"] = t0 + 0.5 * j
        lines[nh + nl + j]["end"] = t0 + 0.5 * j + 0.4


def render_video(a, lang_key, raw, starts, ends, dur, out_path):
    lines, nh, nf = build_lines(raw, lang_key, a.title)
    apply_schedule(lines, nh, nf, starts, ends, dur)
    wd = build_world(lines, 64.0 * a.w / 720)
    rend = Renderer(a.w, a.h, wd, a.credit, a.credit_y, dur)
    n_frames = math.ceil(dur * a.fps)
    params = plan_frames(lines, wd, a.w, n_frames, a.fps)

    if a.still >= 0:
        f = min(int(a.still * a.fps), n_frames - 1)
        Image.fromarray(rend.frame(params[f])).save(out_path)
        print("preview ->", out_path)
        return

    enc, enc_name = pick_encoder(a.encoder)
    workers = a.workers if a.workers > 0 else max(1, (os.cpu_count() or 2) - 1)
    print(f"[{lang_key}] {len(raw)} baris lirik | encoder: {enc_name} | render paralel: {workers} proses")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{a.w}x{a.h}", "-r", str(a.fps), "-i", "-", "-i", a.audio,
           "-map", "0:v", "-map", "1:a", "-af", f"afade=t=out:st={dur - 1.2:.2f}:d=1.2"] + enc + \
          ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    pool = shm = None
    if workers == 1:
        frames = (rend.frame(p).tobytes() for p in params)
    else:
        import multiprocessing as mp
        from multiprocessing import shared_memory
        shm = shared_memory.SharedMemory(create=True, size=wd.img.nbytes)
        np.ndarray(wd.img.shape, dtype=np.uint8, buffer=shm.buf)[:] = wd.img
        pool = mp.Pool(workers, initializer=_init_worker,
                       initargs=(a.w, a.h, world_meta(wd), shm.name, wd.img.shape, a.credit, a.credit_y, dur))
        frames = pool.imap(_work, params, chunksize=4)
    try:
        for f, data in enumerate(frames):
            try:
                proc.stdin.write(data)
            except (BrokenPipeError, OSError):
                sys.exit("\nffmpeg berhenti (cek pesan ffmpeg di atas; pastikan folder output bisa ditulis)")
            if f % 15 == 0 or f == n_frames - 1:
                print(f"\r  frame {f + 1}/{n_frames}", end="", flush=True)
    finally:
        if pool:
            pool.close()
            pool.join()
        if shm:
            shm.close()
            shm.unlink()
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("ffmpeg gagal")
    print("\n  selesai ->", out_path)


def main(fixed_lang=None):
    ap = argparse.ArgumentParser(description="Video lirik diketik seperti kode (Go / Rust / Python)")
    ap.add_argument("--song", default="", help="folder lagu berisi audio, lyrics.txt, (opsional) timing.txt")
    ap.add_argument("--audio", default="")
    ap.add_argument("--lyrics", default="")
    ap.add_argument("--timing", default="", help="opsional: 'mulai selesai' (detik) per baris lirik")
    ap.add_argument("--out", default="", help="file mp4 (default: <folder lagu>/<judul>_<bahasa>.mp4)")
    ap.add_argument("--title", default="", help="judul lagu -> nama fungsi di header kode")
    if fixed_lang is None:
        ap.add_argument("--lang", choices=["go", "rust", "python", "all"], default="go", help="gaya kode di video")
    ap.add_argument("--credit", default="@Deaarrr?")
    ap.add_argument("--credit-y", type=float, default=0.865)
    ap.add_argument("--w", type=int, default=720)
    ap.add_argument("--h", type=int, default=1280)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--lead", type=float, default=1.8)
    ap.add_argument("--workers", type=int, default=0, help="proses render paralel (0 = otomatis)")
    ap.add_argument("--encoder", choices=["auto", "nvenc", "cpu"], default="auto")
    ap.add_argument("--still", type=float, default=-1, help="simpan 1 frame PNG pada detik ini lalu keluar")
    a = ap.parse_args()
    lang = fixed_lang or a.lang

    resolve_song(a)
    dur = audio_duration(a.audio)
    raw = read_lines(a.lyrics)
    if not raw:
        sys.exit(f"file lirik kosong: {a.lyrics}")
    nl = len(raw)

    starts, ends = [0.0] * nl, [0.0] * nl
    if a.timing:
        tl = read_lines(a.timing)
        if len(tl) != nl:
            sys.exit(f"timing berisi {len(tl)} baris, lirik {nl} baris: jumlahnya harus sama")
        for i, t in enumerate(tl):
            f = t.replace(",", " ").split()
            starts[i] = parse_time(f[0])
            ends[i] = parse_time(f[1]) if len(f) > 1 else 0.0
    else:
        segs, cands = analyze_audio(a.audio)
        segs = segs or [[a.lead, dur - 2.4]]
        segs[0][0] = max(segs[0][0], 1.2)
        print("bagian vokal terdeteksi:", " ".join(f"[{s:.1f}-{e:.1f}]" for s, e in segs))
        starts, ends = auto_schedule([lyric_weight(r) for r in raw], segs, cands)
        auto_path = os.path.join(os.path.dirname(os.path.abspath(a.lyrics)), "timing.auto.txt")
        try:
            with open(auto_path, "w", encoding="utf-8") as f:
                f.write("# hasil tebakan otomatis. Periksa, edit, lalu simpan sebagai timing.txt\n")
                f.write("# format: mulai selesai (detik), 1 baris per baris lirik\n")
                for s_, e_ in zip(starts, ends):
                    f.write(f"{s_:.2f} {e_:.2f}\n")
            print("tebakan waktu disimpan ->", auto_path)
        except OSError:
            pass
    for i in range(nl):
        if ends[i] <= starts[i]:
            nxt = starts[i + 1] if i + 1 < nl else dur - 2.0
            ends[i] = max(nxt - 0.3, starts[i] + 0.8)

    langs = ["go", "rust", "python"] if lang == "all" else [lang]
    for lk in langs:
        if a.out and len(langs) == 1:
            out_path = a.out
        else:
            stem = os.path.splitext(os.path.basename(a.audio))[0]
            folder = a.song if a.song else "."
            out_path = os.path.join(folder, f"{stem}_{lk}.mp4") if not a.still >= 0 else os.path.join(folder, f"preview_{lk}.png")
        render_video(a, lk, raw, starts, ends, dur, out_path)
