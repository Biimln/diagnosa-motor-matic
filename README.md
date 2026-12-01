# Diagnosa Motor Matic

Sistem pakar untuk mengenali kemungkinan sumber gangguan pada motor matic dari gejala yang dialami pengguna. Metodenya **Forward Chaining** dengan **Certainty Factor (CF)**. Hasilnya berupa daftar dugaan beserta persentase keyakinan, tingkat urgensi (hentikan pemakaian / segera periksa / perawatan rutin), saran pemeriksaan, dan alasan aturan yang aktif.

Proyek ini adalah pengembangan dari prototipe MotoCheck (Jupyter Notebook, aturan tanpa nilai keyakinan) menjadi aplikasi web dengan kode modular.

| | |
|---|---|
| **Nama** | `Robi Maulana` |
| **NIM** | `241011401788` |
| **Mata kuliah** | Kecerdasan Buatan |

> **Disclaimer keselamatan:** Aplikasi ini hanya untuk edukasi dan skrining awal, bukan pengganti mekanik. Jangan membongkar atau memperbaiki rem, kelistrikan, atau mesin sendiri. Jika motor bermasalah, minta bantuan teknisi atau bengkel tepercaya. Aturan perlu disesuaikan dengan tipe motor dan buku manual pabrikan.

---

## 1. Teknologi & Cara Menjalankan

**Teknologi:** Python 3.9+ dan hanya pustaka standar. Tidak ada dependensi, jadi tidak perlu `pip install`. Web memakai server bawaan Python (`http.server`) dan satu halaman HTML (CSS dan JavaScript ada di dalamnya).

Semua perintah dijalankan **dari folder proyek**.

```bash
# Jalankan aplikasi web
python -m app.web
# lalu buka http://127.0.0.1:8000

# Jalankan skenario uji
python -m tests.run_tests
```

### Struktur proyek

```
diagnosa-motor-matic/
├── README.md
├── knowledge_base/
│   └── rules.json            # gejala, kerusakan, aturan IF-THEN + CF, disclaimer
├── engine/
│   └── inference_engine.py   # basis pengetahuan (muat + validasi), inferensi, penjelasan
├── app/
│   ├── web.py                # server web + API
│   └── index.html            # tampilan (HTML + CSS + JavaScript)
└── tests/
    ├── test_cases.json       # data uji
    └── run_tests.py          # penjalan uji
```

Data (`rules.json`), logika (`inference_engine.py`), dan antarmuka (`app/`) tetap dipisah. Di dalam `inference_engine.py` ada tiga bagian berurutan dengan judul jelas: *Basis pengetahuan*, *Inferensi*, dan *Penjelasan*. Untuk menambah aturan, cukup edit `rules.json` tanpa menyentuh kode.

---

## 2. Basis Pengetahuan

### Gejala (fakta yang diinput pengguna)

| ID | Kategori | Gejala |
|----|----------|--------|
| G01 | Kelistrikan | Starter elektrik terasa lemah atau lambat |
| G02 | Kelistrikan | Lampu atau klakson melemah |
| G03 | Menyalakan mesin | Mesin sulit dinyalakan |
| G13 | Menyalakan mesin | Mesin susah hidup terutama di pagi hari |
| G12 | Menyalakan mesin | Mesin mati mendadak atau berulang |
| G04 | Performa mesin | Mesin tersendat saat digas |
| G09 | Performa mesin | Tenaga mesin menurun saat digunakan |
| G14 | Performa mesin | Bahan bakar terasa lebih boros dari biasanya |
| G05 | CVT dan transmisi | Akselerasi terasa berat atau lambat |
| G06 | CVT dan transmisi | Ada bunyi berdecit atau kasar dari area CVT |
| G07 | CVT dan transmisi | Motor bergetar tidak biasa saat mulai berjalan |
| G08 | Suhu dan oli | Indikator suhu menyala atau mesin terasa terlalu panas |
| G15 | Suhu dan oli | Suara mesin kasar atau oli cepat berkurang |
| G10 | Rem | Rem terasa kurang pakem |
| G11 | Rem | Terdengar bunyi tidak biasa saat pengereman |

### Fakta turunan (dihasilkan aturan, bukan diinput)

| ID | Fakta | Dibentuk dari |
|----|-------|---------------|
| I01 | Suplai listrik lemah | G01 dan G02 |
| I02 | Pembakaran mesin tidak sempurna | G04 dan G09 |
| I03 | Sistem rem tidak normal | G10 dan G11 |

### Kemungkinan gangguan (kesimpulan)

| ID | Gangguan | Urgensi |
|----|----------|---------|
| K01 | Aki / sistem kelistrikan | Segera periksa |
| K02 | Sistem pengapian (busi / koil) | Segera periksa |
| K03 | Sistem bahan bakar | Segera periksa |
| K04 | Filter udara / pembakaran | Perawatan rutin |
| K05 | CVT (V-belt, roller, pulley) | Segera periksa |
| K06 | Kopling otomatis | Segera periksa |
| K07 | Pendinginan / oli mesin | **Hentikan pemakaian** |
| K08 | Sistem pengereman | **Hentikan pemakaian** |

### Aturan IF-THEN

CF pakar adalah tingkat keyakinan bahwa kesimpulan benar jika semua kondisi terpenuhi penuh.

| Aturan | IF (semua harus terpenuhi) | THEN | CF pakar |
|--------|----------------------------|------|---------:|
| R01 | G01 dan G02 | I01 | 0.90 |
| R02 | G04 dan G09 | I02 | 0.80 |
| R03 | G10 dan G11 | I03 | 0.90 |
| R04 | I01 | K01 | 0.85 |
| R05 | G01 | K01 | 0.40 |
| R06 | G13 dan G01 | K01 | 0.70 |
| R07 | G03 dan G12 | K01 | 0.30 |
| R08 | G03 dan G04 | K02 | 0.60 |
| R09 | G03 dan G12 | K02 | 0.50 |
| R10 | G13 | K02 | 0.40 |
| R11 | I02 | K02 | 0.40 |
| R12 | G03 dan G04 | K03 | 0.50 |
| R13 | G03 dan G12 | K03 | 0.40 |
| R14 | I02 | K03 | 0.60 |
| R15 | I02 | K04 | 0.50 |
| R16 | G14 | K04 | 0.40 |
| R17 | G14 dan G09 | K04 | 0.70 |
| R18 | G05 dan G06 | K05 | 0.85 |
| R19 | G06 | K05 | 0.50 |
| R20 | G05 dan G07 | K05 | 0.50 |
| R21 | G05 dan G07 | K06 | 0.70 |
| R22 | G07 | K06 | 0.30 |
| R23 | G08 dan G09 | K07 | 0.80 |
| R24 | G08 | K07 | 0.50 |
| R25 | G08 dan G15 | K07 | 0.90 |
| R26 | G15 | K07 | 0.40 |
| R27 | I03 | K08 | 0.90 |
| R28 | G10 | K08 | 0.60 |
| R29 | G11 | K08 | 0.50 |

Delapan aturan awal MotoCheck (pasangan gejala → kelompok gangguan) tetap ada. Bedanya, kini tiap aturan punya CF, satu gejala tunggal bisa memberi dugaan lemah, dan aturan yang kesimpulannya berupa dua gangguan sekaligus (misalnya "pengapian atau bahan bakar") dipecah menjadi aturan terpisah agar skornya bisa dibandingkan.

### Konsistensi basis pengetahuan

Bagian *Basis pengetahuan* di `engine/inference_engine.py` memvalidasi `rules.json` setiap kali program start. Program berhenti dengan pesan jelas jika menemukan: ID ganda, kondisi atau kesimpulan tidak dikenal, CF di luar rentang 0–1, aturan duplikat, urgensi tidak dikenal, atau fakta turunan yang dibentuk dari fakta turunan lain (mencegah perulangan antar aturan).

### Nilai keyakinan pengguna

| Pilihan | Nilai CF user |
|---------|--------------:|
| Tidak | 0.0 (gejala dianggap tidak ada) |
| Ragu | 0.4 |
| Cukup | 0.6 |
| Yakin | 0.8 |
| Pasti | 1.0 |

### Referensi

1. Yamaha Motor Indonesia. *Perawatan CVT Motor Matic Agar Awet: Tips dan Trik* (2025). https://www.yamaha-motor.co.id/archives/news/blog/2025/09/perawatan-cvt-motor-matic-agar-awet-tips-dan-trik/
2. Yamaha Motor Indonesia. *Tips Merawat Motor Matic Yamaha Agar Tetap Tangguh* (2024). https://www.yamaha-motor.co.id/archives/news/product/2024/09/tips-merawat-motor-matic-yamaha-agar-tetap-tangguh/
3. Yamaha Motor Indonesia. *Mesin Motor Susah Hidup di Pagi Hari* (2025). https://www.yamaha-motor.co.id/archives/news/blog/2025/08/mesin-motor-susah-hidup-di-pagi-hari/

Nilai CF pakar adalah estimasi untuk pembelajaran, bukan hasil pengukuran statistik atau data pabrikan.

---

## 3. Metode Inferensi & Contoh Perhitungan

### Alur Forward Chaining

1. **Fakta awal**: gejala yang dipilih pengguna beserta CF-nya.
2. **Cek semua aturan.** Sebuah aturan *menembak* (fire) jika **semua** kondisinya sudah diketahui. Hasilnya menjadi fakta baru.
3. **Ulangi** dengan fakta baru. Aturan yang memakai fakta turunan (misal R27 yang memakai I03) baru bisa menembak di putaran berikutnya.
4. **Berhenti** saat satu putaran penuh tidak mengubah fakta apa pun.
5. Urutkan kesimpulan dari CF tertinggi.

### Rumus Certainty Factor

| Langkah | Rumus |
|---------|-------|
| CF satu aturan | `CF_aturan = min(CF kondisi) × CF_pakar` |
| Gabung aturan dengan kesimpulan sama | `CF_gabung = CF_lama + CF_baru × (1 − CF_lama)` |

Kondisi dengan DAN memakai nilai **terkecil**, karena rantai kesimpulan hanya sekuat bagian terlemahnya. Rumus gabungan membuat CF naik tiap ada bukti tambahan, tetapi tidak pernah melebihi 1.

### Contoh penelusuran (skenario T06)

Input: **G10 = 1.0** (rem kurang pakem, Pasti) dan **G11 = 0.8** (bunyi saat mengerem, Yakin).

**Putaran 1**: hanya aturan yang kondisinya semua gejala yang bisa menembak.

- R03 (G10 dan G11 → I03): min(1.0, 0.8) = 0.8, lalu 0.8 × 0.90 = **0.72**. Fakta baru: **I03 = 0.72**.
- R28 (G10 → K08): 1.0 × 0.60 = **0.600**.
- R29 (G11 → K08): 0.8 × 0.50 = **0.400**.

**Putaran 2**: I03 sudah diketahui, sehingga aturan yang memakainya bisa menembak.

- R27 (I03 → K08): 0.72 × 0.90 = **0.648**.

**Menggabungkan tiga aturan untuk K08:**

```
Gabung R27 dan R28 : 0.648 + 0.600 × (1 − 0.648)   = 0.648 + 0.2112  = 0.8592
Gabung dengan R29  : 0.8592 + 0.400 × (1 − 0.8592) = 0.8592 + 0.05632 = 0.91552
```

**Putaran 3**: tidak ada fakta yang berubah, jadi inferensi selesai.

**Kesimpulan: Sistem pengereman, keyakinan 91.6%, urgensi "Hentikan pemakaian".** Hasil ini sama dengan keluaran aplikasi.

---

## 4. Fitur Penjelasan (Explanation Facility)

Untuk setiap dugaan, aplikasi menampilkan:

- **Persentase keyakinan** beserta kata (tinggi ≥ 70%, sedang 40–69%, rendah < 40%).
- **Urgensi** (hentikan pemakaian / segera periksa / perawatan rutin) dan **saran pemeriksaan**.
- **Aturan yang aktif** (fired rules): ID aturan, gejala yang terpenuhi beserta CF-nya, nilai `min`, CF pakar, dan CF hasil.
- **Fakta turunan** yang terbentuk dan jumlah putaran inferensi.
- Di web, tombol **"Kenapa?"** membuka rincian aturan. Arahkan kursor ke kode fakta (misal `I03`) untuk melihat artinya.
- **Disclaimer keselamatan** selalu tampil di bagian atas halaman web.
- Jika tidak ada aturan yang cocok, pengguna mendapat pesan agar menambah gejala atau memeriksakan ke bengkel.

Contoh isi tombol "Kenapa?" untuk skenario T06:

```
R27: JIKA I03 (0.72)
     min = 0.72 × CF pakar 0.90 = 0.648
R28: JIKA G10 (1.00)
     min = 1.00 × CF pakar 0.60 = 0.600
R29: JIKA G11 (0.80)
     min = 0.80 × CF pakar 0.50 = 0.400
```

Penanganan input: gejala kosong, ID tidak dikenal, nilai CF di luar 0–1, tombol Diagnosa ditekan tanpa gejala, dan JSON rusak semuanya ditangani tanpa membuat aplikasi crash.

---

## 5. Skenario Pengujian

Dijalankan dengan `python -m tests.run_tests`. Nilai "diharapkan" dihitung manual dengan rumus di bagian 3, bukan disalin dari keluaran program.

| ID | Input | Diharapkan | Keluaran | Status |
|----|-------|------------|----------|--------|
| T01 | G01=1.0, G02=0.8 | K01 (76.7%) | K01 (76.7%) | Sesuai |
| T02 | G03=1.0, G04=0.8 | K02 (48.0%) | K02 (48.0%) | Sesuai |
| T03 | G05=1.0, G06=0.8 | K05 (80.8%) | K05 (80.8%) | Sesuai |
| T04 | G05=1.0, G07=0.6 | K06 (52.4%) | K06 (52.4%) | Sesuai |
| T05 | G08=0.8, G09=1.0 | K07 (78.4%) | K07 (78.4%) | Sesuai |
| T06 | G10=1.0, G11=0.8 | K08 (91.6%) | K08 (91.6%) | Sesuai |
| T07 | G03=1.0, G12=0.8 | K02 (40.0%) | K02 (40.0%) | Sesuai |
| T08 | G04=1.0, G09=1.0 | K03 (48.0%) | K03 (48.0%) | Sesuai |
| T09 | G13=0.8, G01=0.6 | K01 (55.9%) | K01 (55.9%) | Sesuai |
| T10 | G01=1.0 | K01 (40.0%) | K01 (40.0%) | Sesuai |
| T11 | G12=1.0 | Tidak ada kesimpulan | Tidak ada kesimpulan | Sesuai |
| T12 | (kosong) | Tidak ada kesimpulan | Tidak ada kesimpulan | Sesuai |

Catatan:
- T02 dan T07 sengaja menunjukkan dugaan yang bersaing tipis (pengapian vs bahan bakar), sehingga aplikasi menampilkan keduanya dengan keyakinan rendah-sedang.
- T10 berbeda dari prototipe lama: satu gejala kini memberi dugaan lemah (40%), bukan "tidak ada aturan".
- Pengujian tambahan memastikan input tidak valid (`G99`, CF = 2, CF = "ya", CF negatif, bukan dict) ditolak dengan pesan error, bukan crash.
