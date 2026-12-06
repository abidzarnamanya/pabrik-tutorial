"""
PABRIK TUTORIAL - bot Reels tutorial gratis untuk 2 Page Facebook
  NICHE=hemat -> Page "Hemat Pintar AI"  (biru tua + hijau, rapi & tenang)
  NICHE=cuan  -> Page "Cuan dari HP"     (merah-kuning pop-art, ramai & semangat)

Alur:
  1. Penulis   (Gemini, 1 panggilan)      -> pilih topik baru + naskah langkah-langkah
  2. Ilustrator(Cloudflare FLUX, opsional) -> ilustrasi tiap langkah
  3. Narator   (edge-tts, gratis)          -> suara per slide
  4. Editor    (Pillow + ffmpeg)           -> slide tips vertikal + subtitle
  5. Pengunggah(Facebook API)              -> posting Reels ke Page

MODE=uji     -> buat video saja (unduh di Artifacts)
MODE=posting -> buat video lalu posting ke Page
"""

import asyncio
import base64
import json
import os
import re
import subprocess
import sys
import textwrap
import time

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ------------------------------------------------------------------ pengaturan
MODE = os.environ.get("MODE", "uji").strip().lower()
NICHE = os.environ.get("NICHE", "hemat").strip().lower()
if NICHE not in ("hemat", "cuan"):
    NICHE = "hemat"
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
CF_ACCOUNT = os.environ.get("CF_ACCOUNT_ID", "").strip()
CF_TOKEN = os.environ.get("CF_API_TOKEN", "").strip()
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "").strip()
FB_TOKEN = os.environ.get("FB_PAGE_TOKEN", "").strip()
GAMBAR_AI = os.environ.get("GAMBAR_AI", "ya").strip().lower() not in ("tidak", "no", "0", "off")
try:
    DURASI = max(25, min(int(os.environ.get("DURASI_DETIK", "").strip() or 45), 90))
except ValueError:
    DURASI = 45
MODEL_GEMINI = [m.strip() for m in os.environ.get(
    "MODEL_GEMINI",
    "gemini-3.8-flash,gemini-flash-latest,gemini-3.5-flash-lite,gemini-flash-lite-latest,"
    "gemini-3.6-flash,gemma-4-26b-a4b-it").split(",") if m.strip()]
MODEL_GAMBAR = os.environ.get("MODEL_GAMBAR", "@cf/black-forest-labs/flux-1-schnell")

W, H, FPS = 1080, 1920, 30
FOLDER = "hasil"
RIWAYAT = f"riwayat_{NICHE}.json"

MEREK = {
    "hemat": {
        "nama": "Hemat Pintar AI",
        "suara": "id-ID-ArdiNeural",
        "latar": [(10, 25, 60), (14, 60, 110)],
        "aksen": (34, 214, 140), "aksen2": (255, 200, 60),
        "teks": (255, 255, 255), "teks_pudar": (200, 220, 255),
        "kartu": (255, 255, 255, 26), "garis": None, "titik": (255, 255, 255, 16),
        "gaya_gambar": ("clean modern flat vector illustration, friendly Indonesian young adult, "
                        "smartphone, navy blue and mint green palette, soft gradients, minimal, "
                        "no text, no letters, no logos, no watermark"),
        "pilar": ["AI gratis untuk kerja, belajar, dan bikin CV / surat lamaran",
                  "setting & trik HP Android biar awet, cepat, irit baterai, dan aman",
                  "atur gaji, cek langganan yang motong saldo diam-diam, kebiasaan hemat harian",
                  "keamanan akun: cegah penipuan, OTP, phishing, link palsu"],
        "gaya_bahasa": "tenang, jelas, ramah seperti teman yang paham teknologi",
        "hashtag": ["#HematPintarAI", "#tutorialAI", "#tipsHP"],
    },
    "cuan": {
        "nama": "Cuan dari HP",
        "suara": "id-ID-GadisNeural",
        "latar": [(230, 40, 35), (255, 190, 0)],
        "aksen": (255, 225, 0), "aksen2": (40, 170, 255),
        "teks": (20, 20, 20), "teks_pudar": (60, 30, 0),
        "kartu": (255, 255, 255, 235), "garis": (20, 20, 20), "titik": (255, 255, 255, 40),
        "gaya_gambar": ("bold pop art comic illustration, thick black outlines, halftone dots, "
                        "bright red yellow and sky blue palette, cheerful Indonesian character "
                        "with smartphone, energetic, no text, no letters, no logos, no watermark"),
        "pilar": ["cara hemat pengeluaran harian pakai aplikasi di HP (promo resmi, cashback, catat keuangan)",
                  "pakai AI gratis untuk jualan online, bikin konten, desain, dan caption",
                  "skill & side hustle realistis dari HP (jualan, freelance, konten) tanpa modal besar",
                  "trik Android yang menghemat kuota, pulsa, dan baterai",
                  "atur duit harian: budget, dana darurat, menghindari jebakan pinjol & investasi bodong"],
        "gaya_bahasa": "semangat, santai, gaul sopan, seperti kakak yang kasih trik praktis",
        "hashtag": ["#CuanDariHP", "#tipsAndroid", "#aturuang"],
    },
}[NICHE]
MEREK["nama"] = os.environ.get("NAMA_PAGE", "").strip() or MEREK["nama"]
MEREK["suara"] = os.environ.get("SUARA", "").strip() or MEREK["suara"]


def log(p):
    print(p, flush=True)


def wajib(nama, nilai):
    if not nilai:
        sys.exit(f"[GAGAL] Secret {nama} belum diisi (Settings > Secrets and variables > Actions).")


# ------------------------------------------------------------------ Gemini
_model_aktif = None


def tanya_gemini(perintah, suhu=0.9):
    global _model_aktif
    daftar = list(MODEL_GEMINI)
    if _model_aktif in daftar:
        daftar.remove(_model_aktif)
        daftar.insert(0, _model_aktif)
    catatan = []
    kepala = {"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"}
    for model in daftar:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"contents": [{"role": "user", "parts": [{"text": perintah}]}],
                "generationConfig": {"temperature": suhu, "responseMimeType": "application/json"}}
        for coba in range(3):
            try:
                r = requests.post(url, json=body, headers=kepala, timeout=120)
            except requests.RequestException as e:
                catatan.append(f"{model}: koneksi ({e})")
                time.sleep(5)
                continue
            if r.status_code == 200:
                try:
                    teks = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    cocok = re.search(r"\{.*\}", teks, re.S)
                    hasil = json.loads(cocok.group(0) if cocok else teks)
                except (KeyError, IndexError, ValueError, AttributeError):
                    catatan.append(f"{model}: jawaban rusak")
                    continue
                if _model_aktif != model:
                    log(f"  (model {model})")
                _model_aktif = model
                return hasil
            pesan = r.text[:300]
            if r.status_code == 429:
                if "PerDay" in pesan or "per day" in pesan.lower() or coba >= 1:
                    catatan.append(f"{model}: kuota habis")
                    break
                time.sleep(30)
                continue
            if r.status_code in (500, 503):
                time.sleep(15)
                continue
            if r.status_code in (401, 403) and ("key" in pesan.lower() or "PERMISSION" in pesan):
                sys.exit(f"[GAGAL] Kunci Gemini ditolak. Cek secret GEMINI_API_KEY. {pesan}")
            if r.status_code == 400 and "responseMimeType" in body["generationConfig"]:
                body["generationConfig"].pop("responseMimeType")
                continue
            catatan.append(f"{model}: {r.status_code}")
            break
    sys.exit("[GAGAL] Gemini tidak menjawab / kuota habis: " + " | ".join(catatan))


def baca_riwayat():
    try:
        with open(RIWAYAT, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def karyawan_penulis(riwayat, catatan=None):
    log("\n[1] PENULIS: memilih topik & menulis naskah...")
    lama = "\n".join(f"- {x.get('judul', '')}" for x in riwayat[-60:]) or "- (belum ada)"
    kata = round(DURASI * 2.3)
    pilar = MEREK["pilar"][len(riwayat) % len(MEREK["pilar"])]
    perintah = f"""Kamu kreator konten tutorial Facebook Reels untuk Page "{MEREK['nama']}".
Penonton: orang awam Indonesia yang hanya pakai HP Android. Gaya bahasa: {MEREK['gaya_bahasa']}.
Pilar konten kali ini: {pilar}.

Buat SATU video tutorial singkat yang langsung bisa dipraktekkan dari HP.
ATURAN WAJIB:
- Fakta harus benar dan berlaku umum. Sebut hanya aplikasi/fitur yang memang ada dan populer
  (mis. Gemini, ChatGPT, Canva, Google Maps, pengaturan bawaan Android). Jangan mengarang menu
  yang spesifik merek HP; kalau berbeda tiap HP, bilang "biasanya di Pengaturan".
- DILARANG: janji pasti dapat uang, judi/slot, pinjol, investasi/crypto, aplikasi penghasil uang
  berbasis nonton iklan/referral, hack, atau cara melanggar aturan.
- Topik harus BEDA dari yang sudah pernah dibuat:
{lama}
- Total narasi {kata - 15}-{kata + 15} kata (sekitar {DURASI} detik dibaca).
- 3 sampai 5 langkah. judul_layar tiap langkah maksimal 6 kata, padat.
- pembuka: 1-2 kalimat hook yang bikin penasaran (sebut masalahnya).
- penutup: 1 kalimat kesimpulan + ajakan follow Page {MEREK['nama']} untuk tips berikutnya.
- prompt_gambar: bahasa Inggris, menggambarkan suasana/objek langkah itu (tanpa tulisan di gambar).
{('- CATATAN REVISI: ' + catatan) if catatan else ''}

Balas JSON saja:
{{"judul": "judul video (maks 60 karakter)",
  "judul_layar": "judul besar di slide pertama, maks 7 kata",
  "pembuka": "...",
  "langkah": [{{"judul_layar": "...", "narasi": "...", "prompt_gambar": "..."}}],
  "penutup": "...",
  "caption": "caption Facebook 2-4 kalimat + ringkasan langkah dengan emoji angka",
  "hashtag": ["#...", "#...", "#..."]}}"""
    return tanya_gemini(perintah)


def periksa_naskah(n):
    """Pemeriksaan sederhana tanpa memakai kuota Gemini lagi."""
    if not isinstance(n, dict):
        return "format bukan JSON"
    for k in ("judul", "judul_layar", "pembuka", "langkah", "penutup", "caption"):
        if not n.get(k):
            return f"bagian '{k}' kosong"
    if not 2 <= len(n["langkah"]) <= 6:
        return "jumlah langkah harus 3-5"
    semua = " ".join([n["pembuka"], n["penutup"]] + [x.get("narasi", "") for x in n["langkah"]]).lower()
    for kata in ("slot", "judi", "pinjol", "pinjaman online cepat cair", "crypto", "kripto", "trading",
                 "pasti dapat uang", "dijamin", "referral"):
        if kata in semua and not re.search(r"(hindari|jangan|waspada|bahaya|jebakan)[^.]{0,60}" + kata, semua):
            return f"mengandung topik terlarang '{kata}'"
    return None


# ------------------------------------------------------------------ ilustrator
def karyawan_ilustrator(prompt, path):
    if not GAMBAR_AI or not CF_ACCOUNT or not CF_TOKEN:
        return False
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/{MODEL_GAMBAR}"
    teks = f"{prompt}. Style: {MEREK['gaya_gambar']}"
    for coba in range(3):
        try:
            r = requests.post(url, headers={"Authorization": f"Bearer {CF_TOKEN}"},
                              json={"prompt": teks[:2000], "steps": 4}, timeout=120)
        except requests.RequestException as e:
            log(f"  Cloudflare gagal: {e}")
            time.sleep(5)
            continue
        if r.status_code == 200:
            data = r.content if r.headers.get("content-type", "").startswith("image/") \
                else base64.b64decode(r.json()["result"]["image"])
            with open(path, "wb") as f:
                f.write(data)
            return True
        if r.status_code in (401, 403):
            log("  [PERINGATAN] Token Cloudflare ditolak, slide dibuat tanpa ilustrasi.")
            return False
        if r.status_code == 429:
            log("  Kuota gambar Cloudflare habis, slide dibuat tanpa ilustrasi.")
            return False
        teks = f"simple friendly scene of a person using a smartphone. Style: {MEREK['gaya_gambar']}"
        time.sleep(3)
    return False


# ------------------------------------------------------------------ narator
async def _tts(teks, path):
    import edge_tts
    await edge_tts.Communicate(teks, MEREK["suara"], rate="+8%").save(path)


def karyawan_narator(teks, path):
    for coba in range(4):
        try:
            asyncio.run(_tts(teks, path))
            if os.path.getsize(path) > 1000:
                return
        except Exception as e:  # noqa: BLE001
            log(f"  edge-tts gagal ({e}), coba lagi...")
        time.sleep(4)
    sys.exit("[GAGAL] Suara tidak bisa dibuat (edge-tts).")


def durasi(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


# ------------------------------------------------------------------ desain slide
def cari_font(jenis="tebal"):
    calon = {
        "tebal": ["fonts/Poppins-ExtraBold.ttf", "fonts/Poppins-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
        "sedang": ["fonts/Poppins-SemiBold.ttf", "fonts/Poppins-Bold.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    }[jenis]
    for p in calon:
        if os.path.exists(p):
            return p
    return None


def font(ukuran, jenis="tebal"):
    p = cari_font(jenis)
    return ImageFont.truetype(p, ukuran) if p else ImageFont.load_default()


def bungkus(draw, teks, fnt, lebar):
    kata, baris, kini = teks.split(), [], ""
    for k in kata:
        coba = (kini + " " + k).strip()
        if draw.textlength(coba, font=fnt) <= lebar:
            kini = coba
        else:
            if kini:
                baris.append(kini)
            kini = k
    if kini:
        baris.append(kini)
    return baris


def teks_pas(draw, teks, lebar, maks_baris, ukuran_awal, jenis="tebal"):
    ukuran = ukuran_awal
    while ukuran > 40:
        fnt = font(ukuran, jenis)
        baris = bungkus(draw, teks, fnt, lebar)
        if len(baris) <= maks_baris:
            return fnt, baris
        ukuran -= 6
    fnt = font(40, jenis)
    return fnt, bungkus(draw, teks, fnt, lebar)[:maks_baris]


_LATAR = {}


def latar_dasar():
    if NICHE in _LATAR:
        return _LATAR[NICHE].copy()
    c1, c2 = MEREK["latar"]
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        for x in range(0, W, 4):
            t = (x / W) * 0.35 + (y / H) * 0.65
            warna = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
            for dx in range(4):
                px[x + dx, y] = warna
    img = img.convert("RGBA")
    lap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lap)
    if NICHE == "cuan":   # sinar pop-art + halftone
        import math
        for i in range(24):
            a1, a2 = i * 15, i * 15 + 7
            pts = [(W / 2, H * 0.45)]
            for a in (a1, a2):
                r = math.radians(a)
                pts.append((W / 2 + math.cos(r) * 2600, H * 0.45 + math.sin(r) * 2600))
            d.polygon(pts, fill=(255, 255, 255, 28))
        for x in range(0, W, 36):
            for y in range(0, H, 36):
                d.ellipse((x, y, x + 7, y + 7), fill=MEREK["titik"])
    else:                 # titik halus + cahaya
        for x in range(24, W, 54):
            for y in range(24, H, 54):
                d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=MEREK["titik"])
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((W * 0.45, -300, W * 1.4, 600), fill=MEREK["aksen"] + (70,))
        lap.alpha_composite(g.filter(ImageFilter.GaussianBlur(160)))
    img.alpha_composite(lap)
    _LATAR[NICHE] = img
    return img.copy()


def ambil_logo():
    """Logo = foto profil Page (diambil otomatis dari Facebook). Kalau gagal, pakai logo_<niche>.png."""
    path = f"logo_{NICHE}.png"
    if FB_PAGE_ID and not os.path.exists(path):
        try:
            r = requests.get(f"https://graph.facebook.com/{FB_PAGE_ID}/picture",
                             params={"type": "large", "width": 400, "height": 400}, timeout=30)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                with open(path, "wb") as f:
                    f.write(r.content)
        except requests.RequestException:
            pass
    if os.path.exists(path):
        try:
            return Image.open(path).convert("RGBA")
        except OSError:
            return None
    return None


def tempel_logo(img, logo, ukuran=110):
    d = ImageDraw.Draw(img)
    x, y = 60, 70
    if logo is not None:
        lg = logo.resize((ukuran, ukuran))
        topeng = Image.new("L", (ukuran, ukuran), 0)
        ImageDraw.Draw(topeng).ellipse((0, 0, ukuran, ukuran), fill=255)
        img.paste(lg, (x, y), topeng)
        d.ellipse((x - 4, y - 4, x + ukuran + 4, y + ukuran + 4), outline=MEREK["aksen"], width=6)
    else:
        d.ellipse((x, y, x + ukuran, y + ukuran), fill=MEREK["aksen"])
    warna = (255, 255, 255) if NICHE == "hemat" else (20, 20, 20)
    d.text((x + ukuran + 28, y + ukuran / 2), MEREK["nama"], font=font(52), fill=warna, anchor="lm")


def kotak(d, xy, r, isi, garis=None, tebal=0):
    d.rounded_rectangle(xy, radius=r, fill=isi, outline=garis, width=tebal)


def tempel_gambar(img, path, kotak_xy):
    x0, y0, x1, y1 = kotak_xy
    w, h = x1 - x0, y1 - y0
    if path and os.path.exists(path):
        g = Image.open(path).convert("RGB")
        skala = max(w / g.width, h / g.height)
        g = g.resize((int(g.width * skala) + 1, int(g.height * skala) + 1))
        kiri, atas = (g.width - w) // 2, (g.height - h) // 2
        g = g.crop((kiri, atas, kiri + w, atas + h))
        topeng = Image.new("L", (w, h), 0)
        ImageDraw.Draw(topeng).rounded_rectangle((0, 0, w, h), radius=48, fill=255)
        img.paste(g, (x0, y0), topeng)
        return True
    return False


def bayangan(img, xy, r=48):
    s = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle((xy[0] + 14, xy[1] + 18, xy[2] + 14, xy[3] + 18), radius=r,
                                         fill=(0, 0, 0, 110 if NICHE == "cuan" else 70))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(10 if NICHE == "hemat" else 0)))


def bilah_kemajuan(d, ke, total):
    lebar = (W - 120 - (total - 1) * 14) / total
    for i in range(total):
        x0 = 60 + i * (lebar + 14)
        isi = MEREK["aksen"] if i <= ke else ((255, 255, 255, 70) if NICHE == "hemat" else (255, 255, 255, 160))
        d.rounded_rectangle((x0, 225, x0 + lebar, 239), radius=7, fill=isi,
                            outline=MEREK["garis"], width=3 if MEREK["garis"] else 0)


def slide_judul(judul, gambar, logo, total, path):
    img = latar_dasar()
    d = ImageDraw.Draw(img)
    tempel_logo(img, logo)
    bilah_kemajuan(d, 0, total)
    label = "TUTORIAL HP" if NICHE == "hemat" else "TRIK CUAN!"
    f = font(46)
    lw = d.textlength(label, font=f) + 70
    kotak(d, (60, 300, 60 + lw, 380), 40, MEREK["aksen2"], MEREK["garis"], 5 if MEREK["garis"] else 0)
    d.text((60 + lw / 2, 342), label, font=f, fill=(20, 20, 20), anchor="mm")
    fnt, baris = teks_pas(d, judul.upper() if NICHE == "cuan" else judul, W - 120, 4, 112)
    y = 420
    for b in baris:
        if NICHE == "cuan":
            d.text((60, y), b, font=fnt, fill=(255, 225, 0), stroke_width=10, stroke_fill=(20, 20, 20))
        else:
            d.text((60, y), b, font=fnt, fill=(255, 255, 255))
        y += int(fnt.size * 1.15)
    area = (60, max(y + 40, 900), W - 60, 1450)
    if area[3] - area[1] > 250 and gambar:
        bayangan(img, area)
        tempel_gambar(img, gambar, area)
        if MEREK["garis"]:
            d.rounded_rectangle(area, radius=48, outline=MEREK["garis"], width=8)
    elif area[3] - area[1] > 250 and logo is not None:   # tanpa ilustrasi: logo besar
        u = min(area[3] - area[1], 480)
        topeng = Image.new("L", (u, u), 0)
        ImageDraw.Draw(topeng).ellipse((0, 0, u, u), fill=255)
        x, y = (W - u) // 2, (area[1] + area[3] - u) // 2
        img.paste(logo.resize((u, u)), (x, y), topeng)
        d.ellipse((x - 8, y - 8, x + u + 8, y + u + 8), outline=MEREK["aksen"], width=14)
    img.convert("RGB").save(path, quality=92)


def slide_langkah(no, total_langkah, judul, gambar, logo, ke, total, path):
    img = latar_dasar()
    d = ImageDraw.Draw(img)
    tempel_logo(img, logo)
    bilah_kemajuan(d, ke, total)
    # kartu judul langkah
    kartu = (60, 300, W - 60, 640)
    bayangan(img, kartu)
    isi = (255, 255, 255, 30) if NICHE == "hemat" else (255, 255, 255)
    lap = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lap).rounded_rectangle(kartu, radius=48, fill=isi)
    img.alpha_composite(lap)
    d = ImageDraw.Draw(img)
    if MEREK["garis"]:
        d.rounded_rectangle(kartu, radius=48, outline=MEREK["garis"], width=8)
    # nomor bulat
    cx, cy, r = 170, 470, 82
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=MEREK["aksen"], outline=MEREK["garis"],
              width=6 if MEREK["garis"] else 0)
    d.text((cx, cy + 4), str(no), font=font(110), fill=(10, 25, 60) if NICHE == "hemat" else (20, 20, 20),
           anchor="mm")
    d.text((290, 350), f"LANGKAH {no}/{total_langkah}", font=font(38, "sedang"),
           fill=MEREK["aksen"] if NICHE == "hemat" else (230, 40, 35), anchor="lm")
    fnt, baris = teks_pas(d, judul, W - 60 - 290 - 40, 3, 74)
    tinggi = len(baris) * fnt.size * 1.12
    y = 500 - tinggi / 2 + 20
    warna = (255, 255, 255) if NICHE == "hemat" else (20, 20, 20)
    for b in baris:
        d.text((290, y), b, font=fnt, fill=warna)
        y += fnt.size * 1.12
    area = (60, 700, W - 60, 1450)
    bayangan(img, area)
    if not tempel_gambar(img, gambar, area):
        lap = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(lap).rounded_rectangle(area, radius=48, fill=MEREK["kartu"])
        img.alpha_composite(lap)
        d = ImageDraw.Draw(img)
        d.text(((area[0] + area[2]) / 2, (area[1] + area[3]) / 2), str(no), font=font(420),
               fill=MEREK["aksen"], anchor="mm", stroke_width=12 if MEREK["garis"] else 0,
               stroke_fill=MEREK["garis"] or (0, 0, 0))
    d = ImageDraw.Draw(img)
    if MEREK["garis"]:
        d.rounded_rectangle(area, radius=48, outline=MEREK["garis"], width=8)
    img.convert("RGB").save(path, quality=92)


def slide_penutup(logo, total, path):
    img = latar_dasar()
    d = ImageDraw.Draw(img)
    bilah_kemajuan(d, total - 1, total)
    if logo is not None:
        u = 420
        lg = logo.resize((u, u))
        topeng = Image.new("L", (u, u), 0)
        ImageDraw.Draw(topeng).ellipse((0, 0, u, u), fill=255)
        img.paste(lg, ((W - u) // 2, 360), topeng)
        d.ellipse(((W - u) / 2 - 8, 352, (W + u) / 2 + 8, 360 + u + 8), outline=MEREK["aksen"], width=14)
    warna = (255, 255, 255) if NICHE == "hemat" else (20, 20, 20)
    d.text((W / 2, 900), "Follow untuk tips harian", font=font(64, "sedang"), fill=warna, anchor="mm")
    fnt, baris = teks_pas(d, MEREK["nama"], W - 120, 2, 120)
    y = 990
    for b in baris:
        if NICHE == "cuan":
            d.text((W / 2, y), b, font=fnt, fill=(255, 225, 0), anchor="ma",
                   stroke_width=10, stroke_fill=(20, 20, 20))
        else:
            d.text((W / 2, y), b, font=fnt, fill=MEREK["aksen"], anchor="ma")
        y += fnt.size * 1.15
    tombol = (W / 2 - 300, y + 50, W / 2 + 300, y + 170)
    kotak(d, tombol, 60, MEREK["aksen2"], MEREK["garis"], 6 if MEREK["garis"] else 0)
    d.text((W / 2, (tombol[1] + tombol[3]) / 2), "+ IKUTI", font=font(64), fill=(20, 20, 20), anchor="mm")
    img.convert("RGB").save(path, quality=92)


# ------------------------------------------------------------------ subtitle
def ass_waktu(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def potong_kata(teks, maks=4):
    kata = teks.split()
    kelompok, kini = [], []
    for k in kata:
        kini.append(k)
        if len(kini) >= maks or re.search(r"[.,!?;:]$", k):
            kelompok.append(" ".join(kini))
            kini = []
    if kini:
        kelompok.append(" ".join(kini))
    return kelompok


def buat_subtitle(bagian, path):
    """bagian = [(teks, mulai, selesai)] -> file .ass (teks muncul per 3-4 kata)."""
    gaya, ukuran = gaya_subtitle()
    f = cari_font("tebal") or ""
    nama_font = ("Poppins ExtraBold" if "ExtraBold" in f else "Poppins" if "Poppins" in f else "DejaVu Sans")
    baris = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Utama,{nama_font},{ukuran},{gaya}", "",
        "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for teks, mulai, selesai in bagian:
        potongan = potong_kata(teks)
        bobot = [max(len(p), 4) for p in potongan]
        total = sum(bobot) or 1
        t = mulai + 0.05
        rentang = max(0.1, selesai - mulai - 0.25)
        for p, b in zip(potongan, bobot):
            akhir = t + rentang * b / total
            aman = p.replace("{", "(").replace("}", ")")
            baris.append(f"Dialogue: 0,{ass_waktu(t)},{ass_waktu(akhir)},Utama,,0,0,0,,{aman}")
            t = akhir
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(baris) + "\n")


# ------------------------------------------------------------------ editor
def karyawan_editor(n):
    log("\n[2-4] ILUSTRATOR, NARATOR, EDITOR: membuat slide, suara, dan video...")
    os.makedirs(FOLDER, exist_ok=True)
    logo = ambil_logo()
    langkah = n["langkah"][:5]
    total = len(langkah) + 2
    slides = []  # (gambar_slide, narasi)

    g0 = f"{FOLDER}/ilus_0.png"
    ada = karyawan_ilustrator(langkah[0].get("prompt_gambar", n["judul"]), g0)
    slide_judul(n["judul_layar"], g0 if ada else None, logo, total, f"{FOLDER}/slide_0.jpg")
    slides.append((f"{FOLDER}/slide_0.jpg", n["pembuka"]))
    for i, l in enumerate(langkah, start=1):
        g = f"{FOLDER}/ilus_{i}.png"
        ada = karyawan_ilustrator(l.get("prompt_gambar", l["judul_layar"]), g)
        p = f"{FOLDER}/slide_{i}.jpg"
        slide_langkah(i, len(langkah), l["judul_layar"], g if ada else None, logo, i, total, p)
        slides.append((p, l["narasi"]))
    p = f"{FOLDER}/slide_{total - 1}.jpg"
    slide_penutup(logo, total, p)
    slides.append((p, n["penutup"]))

    klip, bagian, waktu = [], [], 0.0
    for i, (gambar, narasi) in enumerate(slides):
        suara = f"{FOLDER}/suara_{i}.mp3"
        karyawan_narator(narasi, suara)
        d = durasi(suara) + 0.35
        out = f"{FOLDER}/klip_{i}.mp4"
        frame = int(d * FPS)
        # zoom pelan supaya slide terasa hidup
        zoom = gerak(frame)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", gambar, "-i", suara,
                        "-filter_complex", f"[0:v]{zoom},format=yuv420p[v];[1:a]apad,aresample=44100[a]",
                        "-map", "[v]", "-map", "[a]", "-t", f"{d:.2f}", "-c:v", "libx264", "-preset",
                        "veryfast", "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-ac", "2", out],
                       check=True)
        klip.append(out)
        bagian.append((narasi, waktu, waktu + d))
        waktu += d
    daftar = f"{FOLDER}/daftar.txt"
    with open(daftar, "w") as f:
        f.writelines(f"file '{os.path.basename(k)}'\n" for k in klip)
    gabung = f"{FOLDER}/gabung.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", daftar,
                    "-c", "copy", gabung], check=True)
    sub = f"{FOLDER}/subtitle.ass"
    buat_subtitle(bagian, sub)
    final = f"{FOLDER}/video_final.mp4"
    filter_sub = f"subtitles={sub}" + (":fontsdir=fonts" if os.path.isdir("fonts") else "")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", gabung, "-vf", filter_sub,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "copy",
                    "-movflags", "+faststart", final], check=True)
    log(f"  Video jadi: {final} ({waktu:.1f} detik, {len(slides)} slide)")
    return final


# ------------------------------------------------------------------ pengunggah
def siapkan_token_page():
    global FB_TOKEN
    r = requests.get("https://graph.facebook.com/me", params={"fields": "id,name", "access_token": FB_TOKEN},
                     timeout=30)
    if r.status_code != 200:
        sys.exit(f"[GAGAL] Token Facebook tidak valid / kedaluwarsa: {r.text[:300]}")
    if r.json().get("id") == FB_PAGE_ID:
        return
    r = requests.get(f"https://graph.facebook.com/{FB_PAGE_ID}",
                     params={"fields": "access_token,name", "access_token": FB_TOKEN}, timeout=30)
    token = r.json().get("access_token") if r.status_code == 200 else None
    if not token:
        sys.exit("[GAGAL] Tidak bisa mengambil token Page. Cek FB_PAGE_ID & izin token "
                 f"(pages_show_list, pages_read_engagement, pages_manage_posts). {r.text[:300]}")
    FB_TOKEN = token


def karyawan_pengunggah(video, caption):
    log("\n[5] PENGUNGGAH: memposting Reels ke Page...")
    siapkan_token_page()
    base = f"https://graph.facebook.com/{FB_PAGE_ID}/video_reels"
    r = requests.post(base, data={"upload_phase": "start", "access_token": FB_TOKEN}, timeout=60)
    if r.status_code != 200:
        sys.exit(f"[GAGAL] Facebook menolak (start): {r.text[:500]}")
    video_id = r.json()["video_id"]
    upload_url = r.json().get("upload_url") or f"https://rupload.facebook.com/video-upload/v21.0/{video_id}"
    with open(video, "rb") as f:
        r = requests.post(upload_url, headers={"Authorization": f"OAuth {FB_TOKEN}", "offset": "0",
                                               "file_size": str(os.path.getsize(video))},
                          data=f, timeout=600)
    if r.status_code != 200:
        sys.exit(f"[GAGAL] Upload video gagal: {r.text[:500]}")
    r = requests.post(base, data={"upload_phase": "finish", "video_id": video_id, "video_state": "PUBLISHED",
                                  "description": caption, "access_token": FB_TOKEN}, timeout=60)
    if r.status_code != 200 or not r.json().get("success", False):
        sys.exit(f"[GAGAL] Facebook menolak (finish): {r.text[:500]}")
    log(f"  Berhasil! ID video Reels: {video_id}")
    return video_id


def gaya_subtitle():
    return "&H00FFFFFF,&H00FFFFFF,&H00602A10,&H00602A10,-1,0,0,0,100,100,0,0,3,14,0,2,90,90,300,1", 82


def gerak(frame):
    return (f"scale={int(W * 1.2)}:{int(H * 1.2)},zoompan=z='min(1+0.0005*on,1.05)':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frame}:s={W}x{H}:fps={FPS}")


try:  # tampilan khusus tiap Page (desain.py)
    import desain
    desain.pasang(globals())
except ImportError:
    pass


# ------------------------------------------------------------------ bos
def main():
    log(f"=== PABRIK TUTORIAL: {MEREK['nama']} (mode {MODE}, target {DURASI} detik) ===")
    wajib("GEMINI_API_KEY", GEMINI_KEY)
    if MODE == "posting":
        wajib("FB_PAGE_ID", FB_PAGE_ID)
        wajib("FB_PAGE_TOKEN", FB_TOKEN)
    riwayat = baca_riwayat()
    naskah, catatan = None, None
    for _ in range(3):
        naskah = karyawan_penulis(riwayat, catatan)
        catatan = periksa_naskah(naskah)
        if not catatan:
            break
        log(f"  Naskah ditolak: {catatan}. Minta ulang...")
    else:
        sys.exit("[BERHENTI] Naskah tidak lolos pemeriksaan 3 kali. Tidak ada yang diposting.")
    log(f"  Topik: {naskah['judul']}")
    video = karyawan_editor(naskah)
    tag = list(dict.fromkeys([t if t.startswith("#") else "#" + t for t in naskah.get("hashtag", [])]
                             + MEREK["hashtag"]))
    caption = f"{naskah['caption']}\n\nFollow {MEREK['nama']} untuk tips praktis tiap hari 🙌\n\n" + " ".join(tag)
    with open(f"{FOLDER}/caption.txt", "w", encoding="utf-8") as f:
        f.write(caption)
    with open(f"{FOLDER}/naskah.json", "w", encoding="utf-8") as f:
        json.dump(naskah, f, ensure_ascii=False, indent=2)
    if MODE == "posting":
        vid = karyawan_pengunggah(video, caption)
        riwayat.append({"judul": naskah["judul"], "topik": globals().get("TOPIK_DIPILIH", ""), "video_id": vid,
                        "waktu": time.strftime("%Y-%m-%d %H:%M")})
        with open(RIWAYAT, "w", encoding="utf-8") as f:
            json.dump(riwayat[-200:], f, ensure_ascii=False, indent=2)
    else:
        log("\nMODE UJI: video TIDAK diposting. Unduh di bagian 'Artifacts'.")
    log(f"\n=== SELESAI ===\nCaption:\n{caption}")


if __name__ == "__main__":
    main()
