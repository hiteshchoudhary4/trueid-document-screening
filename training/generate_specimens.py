"""
Synthetic SPECIMEN passport data-page generator (TD3 layout).
All data is fictitious. Every page carries a SPECIMEN watermark and uses
a generic layout with no official emblem. For project / research use only.

Usage:  python generate_specimens.py --n 60 --out specimens --seed 2026
Outputs: specimen_001.jpg ... and specimens_ground_truth.csv
"""
import argparse, csv, math, os, random
from datetime import date
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

W, H = 1400, 980
FD = "/usr/share/fonts/truetype/dejavu/"
FL = "/usr/share/fonts/truetype/liberation/"
def font(path, size):
    try: return ImageFont.truetype(path, size)
    except Exception: return ImageFont.load_default()
F_LABEL = font(FD+"DejaVuSans.ttf", 17)
F_VAL   = font(FD+"DejaVuSans-Bold.ttf", 30)
F_HEAD  = font(FD+"DejaVuSans-Bold.ttf", 36)
F_SMALL = font(FD+"DejaVuSans.ttf", 20)
F_MRZ   = font(FL+"LiberationMono-Bold.ttf", 41)
F_WM    = font(FD+"DejaVuSans-Bold.ttf", 150)

MALE   = ["RAHUL","AMIT","VIKRAM","ARJUN","SURESH","MANISH","ROHAN","KARAN","DEEPAK","NIKHIL","ANIL","SANDEEP","VIJAY","HARSH","ADITYA","PRAVEEN"]
FEMALE = ["PRIYA","ANJALI","NEHA","POOJA","SNEHA","KAVITA","RITU","MEERA","SWATI","DIVYA","ANITA","SHREYA","NISHA","PALLAVI","ISHA","RADHA"]
SURN   = ["SHARMA","VERMA","GUPTA","SINGH","KUMAR","PATEL","MEHTA","JOSHI","NAIR","REDDY","IYER","KAPOOR","MALHOTRA","CHOPRA","BANSAL","SAXENA","TRIVEDI","DESAI","BOSE","RAO"]
PLACES = ["PUNE","JAIPUR","LUCKNOW","CHANDIGARH","BHOPAL","KOCHI","SURAT","NAGPUR","INDORE","PATNA","LUDHIANA","RANCHI","MYSORE","AGRA","KANPUR"]
MON = ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"]
LETTERS = "ABCDEFGHJKLMNPRSTUVWY"   # matches ^[A-PR-WY][0-9]{7}$, I and O left out to avoid 1/0 confusion

# ---------- ICAO 9303 check digits ----------
def cval(ch):
    if ch.isdigit(): return int(ch)
    if ch == "<": return 0
    return ord(ch) - 55           # A=10 ... Z=35
def check_digit(s):
    w = (7, 3, 1); tot = 0
    for i, ch in enumerate(s): tot += cval(ch) * w[i % 3]
    return str(tot % 10)
def pad(s, n): return (s + "<" * n)[:n]
def yymmdd(d): return d.strftime("%y%m%d")
def fmt(d): return f"{d.day:02d} {MON[d.month-1]} {d.year}"

def build_mrz(surname, given, pno, dob, sex, exp, nat="IND"):
    name = surname + "<<" + given.replace(" ", "<")
    l1 = pad("P<" + nat + name, 44)
    docf = pad(pno, 9); dc = check_digit(docf)
    dbf = yymmdd(dob); dbc = check_digit(dbf)
    exf = yymmdd(exp); exc = check_digit(exf)
    pers = "<" * 14; pc = "0"
    body = docf + dc + nat + dbf + dbc + sex + exf + exc + pers + pc
    comp = check_digit(docf + dc + dbf + dbc + exf + exc + pers + pc)
    l2 = body + comp
    assert len(l1) == 44 and len(l2) == 44
    return l1, l2

# ---------- drawing ----------
def background(rng):
    base = np.zeros((H, W, 3), dtype=np.float32)
    c1 = np.array([238, 240, 232]); c2 = np.array([226, 232, 238])
    for y in range(H):
        t = y / H; base[y, :, :] = c1 * (1 - t) + c2 * t
    img = Image.fromarray(base.astype("uint8"))
    d = ImageDraw.Draw(img, "RGBA")
    ph = rng.uniform(0, 6.28)
    for k in range(34):       # guilloche-like wave lines
        pts = []
        for x in range(0, W + 8, 8):
            y = 70 + k * 27 + 14 * math.sin(x / 85 + k * 0.5 + ph) + 9 * math.sin(x / 31 + k)
            pts.append((x, y))
        d.line(pts, fill=(150, 170, 195, 70), width=1)
    return img

def avatar(rng, size=(340, 430), female=False):
    w, h = size
    bgc = tuple(int(v) for v in rng.choice([(205,220,235),(220,225,230),(235,228,215),(212,226,222)]))
    im = Image.new("RGB", size, bgc); d = ImageDraw.Draw(im)
    skin = tuple(int(v) for v in rng.choice([(236,200,170),(222,180,140),(198,150,110),(160,112,80),(120,82,58)]))
    hair = tuple(int(v) for v in rng.choice([(25,20,18),(40,30,25),(70,50,35),(15,15,15),(90,90,92)]))
    shirt = tuple(int(v) for v in rng.choice([(60,80,120),(120,60,60),(50,90,70),(200,200,205),(40,40,48)]))
    cx = w // 2
    d.ellipse([cx-150, h-150, cx+150, h+190], fill=shirt)                 # shoulders
    d.rectangle([cx-32, h-250, cx+32, h-130], fill=tuple(int(v*0.92) for v in skin))  # neck
    hw = int(rng.uniform(88, 104)); hh = int(rng.uniform(112, 128)); cy = h-300
    if female: d.ellipse([cx-hw-28, cy-hh+8, cx+hw+28, cy+hh+120], fill=hair)  # long hair behind
    d.ellipse([cx-hw, cy-hh, cx+hw, cy+hh], fill=skin)                    # head
    d.pieslice([cx-hw-6, cy-hh-10, cx+hw+6, cy+hh*0.35], 180, 360, fill=hair)  # hair top
    ey = cy - 12
    for dx in (-38, 38):
        d.ellipse([cx+dx-11, ey-6, cx+dx+11, ey+6], fill=(250,250,250))
        d.ellipse([cx+dx-5, ey-5, cx+dx+5, ey+5], fill=(30,25,22))
    d.line([cx, ey+10, cx-5, ey+42], fill=tuple(int(v*0.8) for v in skin), width=3)
    d.arc([cx-28, cy+34, cx+28, cy+70], 20, 160, fill=(120,60,60), width=4)
    im = im.filter(ImageFilter.GaussianBlur(1.1))
    a = np.asarray(im).astype(np.float32) + np.random.default_rng(int(rng.integers(1e9))).normal(0, 4, (h, w, 3))
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))

def watermark(img):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tmp = Image.new("RGBA", (1100, 220), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((20, 20), "SPECIMEN", font=F_WM, fill=(200, 40, 40, 62))
    tmp = tmp.rotate(24, expand=True, resample=Image.BICUBIC)
    layer.paste(tmp, ((W - tmp.width) // 2, (H - tmp.height) // 2 - 40), tmp)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")

def render(rec, rng, path):
    img = background(rng); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 96], fill=(34, 56, 96))
    d.text((50, 26), "PASSPORT", font=F_HEAD, fill="white")
    d.text((W-560, 36), "SPECIMEN - NOT A VALID DOCUMENT", font=F_SMALL, fill=(255, 215, 215))
    ph = avatar(rng, female=(rec["sex"] == "F"))
    img.paste(ph, (50, 140)); d.rectangle([50, 140, 390, 570], outline=(70, 70, 70), width=2)
    sm = ph.resize((110, 140)).convert("L").convert("RGB")           # small ghost photo
    sm = Image.blend(sm, Image.new("RGB", sm.size, (235, 235, 235)), 0.55); img.paste(sm, (1240, 410))
    def field(x, y, label, val):
        d.text((x, y), label, font=F_LABEL, fill=(90, 90, 100)); d.text((x, y + 20), val, font=F_VAL, fill=(15, 15, 25))
    field(430, 125, "Type / Type", "P"); field(560, 125, "Country code", "IND"); field(800, 125, "Passport No.", rec["passport_no"])
    field(430, 205, "Surname", rec["surname"]); field(430, 285, "Given name(s)", rec["given"])
    field(430, 365, "Nationality", "INDIAN"); field(800, 365, "Sex", rec["sex"])
    field(430, 445, "Date of birth", fmt(date.fromisoformat(rec["dob"]))); field(800, 445, "Place of birth", rec["pob"])
    field(430, 525, "Date of issue", fmt(date.fromisoformat(rec["issue"]))); field(800, 525, "Place of issue", rec["poi"])
    field(430, 605, "Date of expiry", fmt(date.fromisoformat(rec["expiry"])))
    d.rectangle([0, 760, W, H], fill=(247, 247, 244))
    d.text((50, 772), "Machine readable zone", font=F_LABEL, fill=(120, 120, 120))
    d.text((50, 806), rec["mrz1"], font=F_MRZ, fill=(10, 10, 10))
    d.text((50, 874), rec["mrz2"], font=F_MRZ, fill=(10, 10, 10))
    img = watermark(img)
    img.save(path, "JPEG", quality=90)

def make(i, rng):
    female = bool(rng.integers(0, 2))
    given = str(rng.choice(FEMALE if female else MALE)); surname = str(rng.choice(SURN))
    pno = str(rng.choice(list(LETTERS))) + f"{int(rng.integers(0, 10**7)):07d}"
    age = int(rng.integers(19, 66)); today = date(2026, 10, 31)
    dob = date(today.year - age, int(rng.integers(1, 13)), int(rng.integers(1, 29)))
    exp_year = int(rng.integers(2027, 2037)); exp = date(exp_year, int(rng.integers(1, 13)), int(rng.integers(1, 29)))
    issue = date(exp.year - 10, exp.month, exp.day)
    if issue < date(dob.year + 18, dob.month, dob.day): issue = date(dob.year + 18, 6, 15); exp = date(issue.year + 10, 6, 14)
    sex = "F" if female else "M"
    l1, l2 = build_mrz(surname, given, pno, dob, sex, exp)
    return dict(id=f"{i:03d}", surname=surname, given=given, passport_no=pno, nationality="IND",
                dob=dob.isoformat(), sex=sex, issue=issue.isoformat(), expiry=exp.isoformat(),
                pob=str(rng.choice(PLACES)), poi=str(rng.choice(PLACES)), mrz1=l1, mrz2=l2)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--out", default="specimens"); ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    rng = np.random.default_rng(a.seed); rows = []; seen = set()
    for i in range(1, a.n + 1):
        r = make(i, rng)
        while r["passport_no"] in seen: r = make(i, rng)
        seen.add(r["passport_no"]); render(r, rng, os.path.join(a.out, f"specimen_{r['id']}.jpg")); rows.append(r)
    with open(os.path.join(a.out, "specimens_ground_truth.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"wrote {len(rows)} specimens to {a.out}")
