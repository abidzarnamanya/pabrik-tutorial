"""
DESAIN - tampilan video yang BERBEDA untuk tiap Page.

Hemat Pintar AI : gaya "tutorial teknologi" yang tenang. Biru tua, nomor 01/02,
                  ilustrasi ditaruh di dalam mockup HP, subtitle kotak rapi di bawah.
Cuan dari HP    : gaya "komik pop-art" yang ramai. Ilustrasi memenuhi layar, ledakan
                  bintang kuning "#1", judul di balon kata, subtitle kuning bergaris
                  hitam di tengah layar, gerakan kamera lebih kencang.

Dipasang oleh pabrik.py lewat desain.pasang(globals()).
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter

PILAR_CUAN = [
    "hemat belanja harian: promo resmi, cashback, bandingkan harga, belanja bulanan",
    "jualan online dari HP untuk pemula: foto produk, deskripsi, katalog WhatsApp Business",
    "side hustle realistis dari HP: jasa desain, edit video, admin medsos, titip jual",
    "atur duit gajian: budget amplop digital, dana darurat, catat pengeluaran",
    "hindari jebakan yang bikin bokek: pinjol ilegal, investasi bodong, biaya admin tersembunyi",
]
PILAR_HEMAT = [
    "pakai AI gratis (Gemini, ChatGPT, Copilot) untuk kerja, belajar, CV, dan surat lamaran",
    "setting HP Android biar awet, cepat, irit baterai, dan memori lega",
    "keamanan akun: cegah penipuan, OTP, phishing, link palsu, kunci aplikasi",
    "fitur tersembunyi Google & Android yang jarang diketahui (Lens, Maps, Files, Keyboard)",
]


def pasang(g):
    niche = g["NICHE"]
    M = g["MEREK"]
    W, H = g["W"], g["H"]
    font, teks_pas, bungkus = g["font"], g["teks_pas"], g["bungkus"]
    tempel_gambar = g["tempel_gambar"]

    if niche == "cuan":
        M["pilar"] = PILAR_CUAN
        M["gaya_bahasa"] += (". Fokus ke UANG: cara hemat atau cara menambah penghasilan secara "
                             "realistis. Jangan bikin topik yang isinya cuma tutorial AI/aplikasi tanpa "
                             "hubungan langsung dengan uang. Sebut angka contoh dalam rupiah bila cocok")
    else:
        M["pilar"] = PILAR_HEMAT
        M["gaya_bahasa"] += (". Fokus ke TEKNOLOGI: AI gratis, fitur dan setting HP, keamanan akun. "
                             "Jangan bahas cara cari uang / side hustle")

    def bulat(img, logo, xy, u, garis, tebal):
        if logo is None:
            return
        x, y = xy
        topeng = Image.new("L", (u, u), 0)
        ImageDraw.Draw(topeng).ellipse((0, 0, u, u), fill=255)
        img.paste(logo.resize((u, u)), (x, y), topeng)
        ImageDraw.Draw(img).ellipse((x - tebal // 2, y - tebal // 2, x + u + tebal // 2, y + u + tebal // 2),
                                    outline=garis, width=tebal)

    # ================================================================ HEMAT PINTAR AI
    BIRU1, BIRU2 = (8, 20, 48), (16, 58, 104)
    MINT, KUNING, PUTIH = (34, 214, 140), (255, 200, 60), (255, 255, 255)
    _cache = {}

    def latar_hemat():
        if "h" in _cache:
            return _cache["h"].copy()
        img = Image.new("RGB", (1, 2))
        img.putpixel((0, 0), BIRU1)
        img.putpixel((0, 1), BIRU2)
        img = img.resize((W, H), Image.BILINEAR).convert("RGBA")
        lap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lap)
        for x in range(0, W, 60):                       # garis grid tipis ala blueprint
            d.line((x, 0, x, H), fill=(255, 255, 255, 10), width=1)
        for y in range(0, H, 60):
            d.line((0, y, W, y), fill=(255, 255, 255, 10), width=1)
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse((-300, 1100, 700, 2100), fill=MINT + (60,))
        ImageDraw.Draw(gl).ellipse((600, -200, 1400, 600), fill=(80, 140, 255, 60))
        lap.alpha_composite(gl.filter(ImageFilter.GaussianBlur(170)))
        img.alpha_composite(lap)
        _cache["h"] = img
        return img.copy()

    def kepala_hemat(img, logo, ke, total):
        d = ImageDraw.Draw(img)
        bulat(img, logo, (60, 64), 96, MINT, 5)
        d.text((180, 112), M["nama"], font=font(46), fill=PUTIH, anchor="lm")
        d.text((W - 60, 112), f"{ke + 1}/{total}", font=font(40, "sedang"), fill=(160, 190, 230), anchor="rm")
        d.rounded_rectangle((60, 196, W - 60, 204), radius=4, fill=(255, 255, 255, 40))
        d.rounded_rectangle((60, 196, 60 + (W - 120) * (ke + 1) / total, 204), radius=4, fill=MINT)

    def mockup_hp(img, gambar, logo, pusat_y, tinggi=1000):
        lebar = int(tinggi * 0.52)
        x0, y0 = (W - lebar) // 2, pusat_y - tinggi // 2
        x1, y1 = x0 + lebar, y0 + tinggi
        bay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(bay).rounded_rectangle((x0 + 10, y0 + 30, x1 + 10, y1 + 30), radius=70, fill=(0, 0, 0, 120))
        img.alpha_composite(bay.filter(ImageFilter.GaussianBlur(30)))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x0, y0, x1, y1), radius=70, fill=(18, 18, 24), outline=(90, 110, 140), width=4)
        layar = (x0 + 22, y0 + 22, x1 - 22, y1 - 22)
        if not tempel_gambar(img, gambar, layar):
            d.rounded_rectangle(layar, radius=50, fill=(235, 242, 250))
            if logo is not None:
                u = int((layar[2] - layar[0]) * 0.6)
                bulat(img, logo, ((W - u) // 2, (layar[1] + layar[3] - u) // 2), u, MINT, 8)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle(((W - 120) // 2, y0 + 36, (W + 120) // 2, y0 + 62), radius=13, fill=(18, 18, 24))

    def judul_hemat(judul, gambar, logo, total, path):
        img = latar_hemat()
        kepala_hemat(img, logo, 0, total)
        d = ImageDraw.Draw(img)
        d.text((60, 300), "TUTORIAL HP", font=font(40, "sedang"), fill=MINT)
        fnt, baris = teks_pas(d, judul, W - 120, 3, 96)
        y = 360
        for b in baris:
            d.text((60, y), b, font=fnt, fill=PUTIH)
            y += int(fnt.size * 1.12)
        d.rounded_rectangle((60, y + 20, 200, y + 30), radius=5, fill=KUNING)
        mockup_hp(img, gambar, logo, pusat_y=max(y + 120, 760) + 400, tinggi=760)
        img.convert("RGB").save(path, quality=92)

    def langkah_hemat(no, total_langkah, judul, gambar, logo, ke, total, path):
        img = latar_hemat()
        kepala_hemat(img, logo, ke, total)
        d = ImageDraw.Draw(img)
        d.text((60, 270), f"{no:02d}", font=font(150), fill=None, stroke_width=4, stroke_fill=MINT)
        d.text((60 + d.textlength(f"{no:02d}", font=font(150)) + 30, 300), f"LANGKAH {no} DARI {total_langkah}",
               font=font(34, "sedang"), fill=MINT)
        fnt, baris = teks_pas(d, judul, W - 120 - 260, 2, 62)
        y = 345
        for b in baris:
            d.text((60 + d.textlength(f"{no:02d}", font=font(150)) + 30, y), b, font=fnt, fill=PUTIH)
            y += int(fnt.size * 1.1)
        mockup_hp(img, gambar, logo, pusat_y=1010, tinggi=900)
        img.convert("RGB").save(path, quality=92)

    def penutup_hemat(logo, total, path):
        img = latar_hemat()
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((60, 196, W - 60, 204), radius=4, fill=MINT)
        bulat(img, logo, ((W - 380) // 2, 380), 380, MINT, 12)
        d.text((W / 2, 880), "Simpan & follow", font=font(64, "sedang"), fill=(190, 210, 240), anchor="mm")
        fnt, baris = teks_pas(d, M["nama"], W - 120, 2, 120)
        y = 960
        for b in baris:
            d.text((W / 2, y), b, font=fnt, fill=MINT, anchor="ma")
            y += fnt.size * 1.15
        d.text((W / 2, y + 60), "Tips AI & HP setiap hari", font=font(48, "sedang"), fill=PUTIH, anchor="ma")
        img.convert("RGB").save(path, quality=92)

    # ================================================================ CUAN DARI HP
    MERAH, KUN, HITAM, BIRU = (230, 35, 35), (255, 222, 0), (18, 18, 18), (40, 170, 255)

    def bintang(cx, cy, r_luar, r_dalam, n=14, putar=0):
        pts = []
        for i in range(n * 2):
            r = r_luar if i % 2 == 0 else r_dalam
            a = math.pi * i / n + putar
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return pts

    def latar_cuan(gambar):
        """Ilustrasi memenuhi layar + bingkai komik. Tanpa ilustrasi: sinar merah-kuning."""
        if gambar and os.path.exists(gambar):
            g2 = Image.open(gambar).convert("RGB")
            s = max(W / g2.width, H / g2.height)
            g2 = g2.resize((int(g2.width * s) + 1, int(g2.height * s) + 1))
            x, y = (g2.width - W) // 2, (g2.height - H) // 2
            img = g2.crop((x, y, x + W, y + H)).convert("RGBA")
            gelap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dg = ImageDraw.Draw(gelap)
            for yy in range(H):                       # gelap di bawah supaya subtitle terbaca
                a = int(max(0, (yy - H * 0.45) / (H * 0.55)) * 170)
                dg.line((0, yy, W, yy), fill=(0, 0, 0, a))
            img.alpha_composite(gelap)
        else:
            if "c" not in _cache:
                b = Image.new("RGBA", (W, H), KUN + (255,))
                d = ImageDraw.Draw(b)
                for i in range(20):
                    a1, a2 = math.radians(i * 18), math.radians(i * 18 + 9)
                    d.polygon([(W / 2, H * 0.42), (W / 2 + math.cos(a1) * 2600, H * 0.42 + math.sin(a1) * 2600),
                               (W / 2 + math.cos(a2) * 2600, H * 0.42 + math.sin(a2) * 2600)], fill=MERAH + (255,))
                for x in range(0, W, 30):
                    for y in range(0, H, 30):
                        d.ellipse((x, y, x + 6, y + 6), fill=(255, 255, 255, 45))
                _cache["c"] = b
            img = _cache["c"].copy()
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W - 1, H - 1), outline=HITAM, width=22)          # bingkai panel komik
        d.rectangle((22, 22, W - 23, H - 23), outline=PUTIH, width=8)
        return img

    def balon(img, teks, kotak_xy, ukuran=70, ekor_x=None):
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = kotak_xy
        fnt, baris = teks_pas(d, teks, x1 - x0 - 80, 3, ukuran)
        tinggi = int(len(baris) * fnt.size * 1.12) + 70
        y1 = y0 + tinggi
        ex = ekor_x or (x0 + 160)
        d.polygon([(ex - 40, y1 - 6), (ex + 40, y1 - 6), (ex - 70, y1 + 90)], fill=PUTIH, outline=HITAM)
        d.rounded_rectangle((x0 + 12, y0 + 14, x1 + 12, y1 + 14), radius=50, fill=HITAM)
        d.rounded_rectangle((x0, y0, x1, y1), radius=50, fill=PUTIH, outline=HITAM, width=8)
        d.line((ex - 34, y1 - 4, ex + 34, y1 - 4), fill=PUTIH, width=12)
        d.line((ex - 40, y1 - 2, ex - 70, y1 + 90), fill=HITAM, width=8)
        d.line((ex + 40, y1 - 2, ex - 70, y1 + 90), fill=HITAM, width=8)
        y = y0 + 35
        for b in baris:
            d.text(((x0 + x1) / 2, y), b, font=fnt, fill=HITAM, anchor="ma")
            y += fnt.size * 1.12
        return y1

    def lencana_logo(img, logo):
        if logo is None:
            return
        d = ImageDraw.Draw(img)
        d.polygon(bintang(W - 150, 150, 120, 96, 16), fill=KUN, outline=HITAM)
        bulat(img, logo, (W - 230, 70), 160, HITAM, 8)

    def judul_cuan(judul, gambar, logo, total, path):
        img = latar_cuan(gambar)
        lencana_logo(img, logo)
        d = ImageDraw.Draw(img)
        d.polygon([(60, 300), (520, 280), (500, 380), (70, 390)], fill=BIRU, outline=HITAM)
        d.text((290, 336), "TRIK CUAN!", font=font(54), fill=PUTIH, anchor="mm", stroke_width=5, stroke_fill=HITAM)
        teks = judul.upper()
        fnt, baris = teks_pas(d, teks, W - 140, 4, 128)
        lap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lap)
        y = 440
        for b in baris:
            dl.text((W / 2 + 12, y + 12), b, font=fnt, fill=HITAM, anchor="ma", stroke_width=14, stroke_fill=HITAM)
            dl.text((W / 2, y), b, font=fnt, fill=KUN, anchor="ma", stroke_width=14, stroke_fill=HITAM)
            y += int(fnt.size * 1.1)
        img.alpha_composite(lap.rotate(4, resample=Image.BICUBIC, center=(W / 2, 600)))
        d = ImageDraw.Draw(img)
        d.polygon(bintang(250, 1550, 190, 140, 12, 0.2), fill=MERAH, outline=HITAM)
        d.text((250, 1550), "WAJIB\nCOBA!", font=font(56), fill=PUTIH, anchor="mm", align="center",
               stroke_width=5, stroke_fill=HITAM)
        img.convert("RGB").save(path, quality=92)

    def langkah_cuan(no, total_langkah, judul, gambar, logo, ke, total, path):
        img = latar_cuan(gambar)
        lencana_logo(img, logo)
        d = ImageDraw.Draw(img)
        d.polygon(bintang(200, 230, 175, 125, 14), fill=KUN, outline=HITAM)
        d.text((200, 236), f"#{no}", font=font(130), fill=HITAM, anchor="mm")
        balon(img, judul.upper(), (60, 450, W - 60, 0), ukuran=72, ekor_x=W - 260)
        d = ImageDraw.Draw(img)
        for i in range(total):                         # titik kemajuan ala tombol komik
            cx = W / 2 + (i - (total - 1) / 2) * 56
            isi = KUN if i <= ke else PUTIH
            d.ellipse((cx - 18, H - 120, cx + 18, H - 84), fill=isi, outline=HITAM, width=5)
        img.convert("RGB").save(path, quality=92)

    def penutup_cuan(logo, total, path):
        img = latar_cuan(None)
        d = ImageDraw.Draw(img)
        d.polygon(bintang(W / 2, 640, 420, 330, 18), fill=PUTIH, outline=HITAM)
        if logo is not None:
            bulat(img, logo, ((W - 460) // 2, 410), 460, HITAM, 12)
        d = ImageDraw.Draw(img)
        lap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lap)
        dl.text((W / 2, 1180), "FOLLOW", font=font(150), fill=KUN, anchor="mm", stroke_width=16, stroke_fill=HITAM)
        dl.text((W / 2, 1330), "BIAR MAKIN CUAN!", font=font(86), fill=PUTIH, anchor="mm",
                stroke_width=12, stroke_fill=HITAM)
        img.alpha_composite(lap.rotate(-3, resample=Image.BICUBIC, center=(W / 2, 1250)))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((W / 2 - 330, 1470, W / 2 + 330, 1590), radius=60, fill=BIRU, outline=HITAM, width=8)
        d.text((W / 2, 1530), M["nama"].upper(), font=font(62), fill=PUTIH, anchor="mm",
               stroke_width=4, stroke_fill=HITAM)
        img.convert("RGB").save(path, quality=92)

    # ================================================================ subtitle & gerak kamera
    def gaya_subtitle():
        if niche == "cuan":   # kuning bergaris hitam tebal, di tengah-bawah, tanpa kotak
            return "&H0000DEFF,&H0000DEFF,&H00121212,&H96000000,-1,0,0,0,100,100,0,0,1,9,5,2,80,80,430,1", 92
        return "&H00FFFFFF,&H00FFFFFF,&H00602A10,&H00602A10,-1,0,0,0,100,100,0,0,3,16,0,2,90,90,170,1", 74

    def gerak(frame):
        if niche == "cuan":   # zoom lebih kencang + sedikit geser, terasa energik
            return (f"scale={int(W * 1.3)}:{int(H * 1.3)},zoompan=z='min(1+0.0022*on,1.18)':"
                    f"x='iw/2-(iw/zoom/2)+sin(on/12)*12':y='ih/2-(ih/zoom/2)':d={frame}:s={W}x{H}:fps={g['FPS']}")
        return (f"scale={int(W * 1.2)}:{int(H * 1.2)},zoompan=z='min(1+0.0005*on,1.05)':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frame}:s={W}x{H}:fps={g['FPS']}")

    _pasang_topik(g)
    g["gaya_subtitle"] = gaya_subtitle
    g["gerak"] = gerak
    if niche == "cuan":
        g["slide_judul"], g["slide_langkah"], g["slide_penutup"] = judul_cuan, langkah_cuan, penutup_cuan
    else:
        g["slide_judul"], g["slide_langkah"], g["slide_penutup"] = judul_hemat, langkah_hemat, penutup_hemat


# Bank topik: tiap video mengambil 1 topik yang BELUM pernah dipakai (di kedua Page),
# jadi isi kedua Page tidak tumpang tindih dan tidak berulang.
TOPIK_HEMAT = [
    "Google Lens: terjemahkan menu/tulisan asing langsung dari kamera",
    "Google Lens: salin teks dari foto ke catatan tanpa mengetik",
    "Circle to Search / cari apa saja di layar tanpa pindah aplikasi",
    "mode hemat baterai & batasi aplikasi yang jalan di latar belakang",
    "bersihkan memori penuh pakai Files by Google (file dobel, file besar, cache)",
    "matikan notifikasi spam dari aplikasi & situs di Chrome",
    "aktifkan verifikasi 2 langkah WhatsApp supaya akun tidak dibajak",
    "kenali link phishing & pesan penipuan kurir/undangan .apk",
    "kunci aplikasi & sembunyikan foto pribadi di HP",
    "Find My Device: lacak, kunci, dan hapus data HP yang hilang",
    "Google Password Manager: cek password bocor & bikin password kuat",
    "ketik pakai suara (voice typing) di keyboard Gboard",
    "pakai Gemini untuk meringkas artikel/PDF panjang",
    "minta AI bikin jadwal belajar atau rencana kerja mingguan",
    "pakai AI untuk latihan wawancara kerja",
    "bikin CV rapi pakai template Canva dari HP",
    "Google Maps: simpan peta offline sebelum ke tempat tanpa sinyal",
    "Google Maps: bagikan lokasi real-time ke keluarga",
    "screenshot panjang (scroll capture) dan rekam layar bawaan Android",
    "mode fokus / digital wellbeing biar nggak kecanduan scroll",
    "backup foto & kontak otomatis ke Google supaya aman saat ganti HP",
    "hemat kuota: batasi data latar belakang & mode hemat data",
    "pakai AI untuk menerjemahkan dan membalas chat bahasa Inggris",
    "scan dokumen jadi PDF rapi pakai Google Drive",
    "Smart Lock / unlock otomatis di rumah tanpa kurangi keamanan",
    "atur izin aplikasi (lokasi, kamera, mikrofon) yang berlebihan",
    "teks jadi suara: minta HP membacakan artikel",
    "Live Caption: subtitle otomatis untuk video tanpa teks",
    "pakai AI untuk bikin presentasi/slide sederhana dari HP",
    "Google Keep: catatan, checklist, dan pengingat berbasis lokasi",
]
TOPIK_CUAN = [
    "aturan 50/30/20 untuk bagi gaji bulanan",
    "metode amplop digital: pisah dompet e-wallet untuk tiap kebutuhan",
    "catat pengeluaran harian 1 menit sehari biar ketahuan duit bocor",
    "dana darurat: berapa yang ideal dan cara mulai dari nominal kecil",
    "cek dan hentikan langganan/auto-debit yang tidak dipakai",
    "bandingkan harga sebelum checkout biar nggak kemahalan",
    "trik belanja bulanan hemat: daftar belanja & beli kemasan besar",
    "hemat ongkir: kumpulkan pesanan & manfaatkan promo gratis ongkir resmi",
    "bawa bekal & masak sendiri: hitungan hematnya per bulan",
    "tantangan nabung 52 minggu versi rupiah",
    "jualan pre-order dari HP tanpa stok barang",
    "bikin katalog produk di WhatsApp Business",
    "foto produk bagus pakai HP dan cahaya jendela",
    "tulis deskripsi produk yang bikin orang beli",
    "jualan barang bekas layak pakai di marketplace",
    "jasa titip (jastip) dari HP: cara mulai dan aturan mainnya",
    "jasa desain sederhana pakai Canva (poster, menu, undangan)",
    "jasa edit video pendek pakai CapCut untuk UMKM",
    "jadi admin medsos untuk usaha kecil di sekitar rumah",
    "jualan makanan rumahan lewat status WhatsApp",
    "hitung harga jual: modal, untung, dan biaya tersembunyi",
    "pisahkan uang usaha dan uang pribadi sejak awal",
    "ciri pinjol ilegal & cara cek legalitas di OJK",
    "ciri investasi bodong: janji untung pasti & tinggi",
    "waspada biaya admin & potongan tersembunyi di aplikasi",
    "hindari jebakan paylater: hitung cicilan sebelum checkout",
    "tips minta naik gaji / nego honor freelance",
    "jual skill mengetik & data entry dari HP dengan aman",
    "hemat listrik & pulsa rumah: kebiasaan kecil yang berasa",
    "mulai menabung otomatis begitu gajian (bayar diri sendiri dulu)",
]


def _pasang_topik(g):
    import json
    import random
    niche = g["NICHE"]
    bank = TOPIK_CUAN if niche == "cuan" else TOPIK_HEMAT
    dipakai, judul_lain = set(), []
    for f in ("riwayat_hemat.json", "riwayat_cuan.json"):
        try:
            with open(f, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        dipakai |= {x.get("topik") for x in data if x.get("topik")}
        if f != g["RIWAYAT"]:
            judul_lain += [x.get("judul", "") for x in data[-30:]]
    sisa = [t for t in bank if t not in dipakai] or bank
    topik = random.choice(sisa)
    g["TOPIK_DIPILIH"] = topik
    M = g["MEREK"]
    M["pilar"] = [f"{topik} (WAJIB membahas topik ini, jangan ganti ke topik lain)"]
    if judul_lain:
        M["gaya_bahasa"] += (". Jangan mirip video Page lain milik kami: " + "; ".join(judul_lain[-30:]))
    g["log"](f"  Topik terpilih: {topik} ({len(sisa)} topik belum dipakai)")
