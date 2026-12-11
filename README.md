# Analisis Perbandingan Kinerja Algoritma Dijkstra dan Floyd-Warshall Menuju Fasilitas Kesehatan di Kecamatan Jebres, Kota Surakarta

Proyek Ujian Akhir Semester (UAS) Mata Kuliah **Riset Operasi** — topik *Network Optimization*.

Repositori ini memodelkan jaringan jalan kendaraan (`network_type="drive"`) di Kecamatan Jebres, Kota Surakarta sebagai **graf berarah berbobot** menggunakan data OpenStreetMap, lalu membandingkan hasil jalur terpendek dan waktu komputasi antara algoritma **Dijkstra** dan **Floyd-Warshall**.

> **Catatan Ruang Lingkup:** Model ini mengoptimalkan **panjang ruas jalan dalam meter** (`length`), bukan waktu tempuh aktual. Kemacetan, batas kecepatan, lampu lalu lintas, kondisi jalan, maupun prioritas kendaraan darurat tidak dimodelkan, sehingga hasilnya tidak dapat langsung digunakan sebagai rute tercepat atau rekomendasi navigasi ambulans operasional.

---

## Tujuan Penelitian

1. Memodelkan jaringan jalan Kecamatan Jebres menjadi graf berarah berbobot $G = (V, E)$ dengan bobot sisi berupa panjang ruas jalan (meter).
2. Mengimplementasikan algoritma Dijkstra dan Floyd-Warshall menggunakan Python (`OSMnx` dan `NetworkX`).
3. Menentukan rute dengan panjang minimum dari titik asal (Gerbang Utama Universitas Sebelas Maret / UNS) menuju fasilitas kesehatan yang teridentifikasi di Kecamatan Jebres (Eksperimen A).
4. Membandingkan kesesuaian jarak dan waktu komputasi kedua algoritma pada subgraf terhubung dengan ukuran terbatas dan himpunan query yang identik (Eksperimen B).
5. Menganalisis pengaruh ukuran graf dan jumlah query terhadap kinerja masing-masing algoritma.

---

## Struktur Repositori

```text
shortest-path-Jebres/
├── data/
│   └── .gitkeep                 # Tempat road_network.graphml, fasilitas_kesehatan.csv, & metadata_osm.json
├── docs/
│   └── CHECKLIST_DAN_DATA.md    # Panduan data otomatis vs manual & checklist pengerjaan
├── src/
│   ├── __init__.py
│   ├── config.py                # Konfigurasi wilayah, tag OSM, koordinat fallback, parameter eksperimen
│   ├── data_collection.py       # Pengunduhan jaringan jalan & fasilitas kesehatan OSM + snapping
│   ├── algorithms.py            # Eksperimen A (Dijkstra) & Eksperimen B (Dijkstra vs Floyd-Warshall)
│   └── visualization.py         # Visualisasi peta jaringan, peta rute, dan grafik perbandingan
├── tests/
│   └── test_algorithms.py       # Pengujian offline konsistensi jarak & logika subgraf
├── main.ipynb                   # Notebook utama (siap dijalankan di Google Colab / Jupyter)
├── app.py                       # Aplikasi web interaktif Streamlit (demo Dijkstra vs Floyd-Warshall)
├── run_all.py                   # Skrip CLI untuk menjalankan seluruh alur eksperimen secara lokal
├── requirements.txt             # Daftar pustaka Python yang dibutuhkan
├── .gitignore
└── README.md
```

Folder `output/` (peta jaringan, peta rute Dijkstra, tabel CSV hasil, dan grafik perbandingan) dibuat otomatis saat notebook atau skrip dijalankan dan diabaikan oleh Git (`.gitignore`) agar repositori tetap rapi sebelum hasil final dipilih untuk laporan.

---

## Apakah Ada Data yang Harus Disiapkan Manual?

Ringkasnya, **file dataset utama tidak perlu dicari atau dibuat manual terlebih dahulu**:

1. **Otomatis diunduh oleh program (butuh koneksi internet saat run pertama):**
   - `data/road_network.graphml` — jaringan jalan kendaraan Kecamatan Jebres dari OpenStreetMap (`OSMnx`).
   - `data/fasilitas_kesehatan_raw.csv` & `data/fasilitas_kesehatan.csv` — daftar kandidat fasilitas kesehatan (rumah sakit & klinik) dari OpenStreetMap.
   - `data/metadata_osm.json` — catatan tanggal pengambilan, query, koordinat titik asal, serta jumlah simpul/sisi untuk dokumentasi laporan.
2. **Perlu diverifikasi secara manual *setelah* unduhan awal:**
   - Buka `data/fasilitas_kesehatan.csv` untuk memeriksa kelengkapan nama fasilitas, menghapus duplikat/entri non-klinis jika ada, serta memastikan titik snapping ke jaringan jalan sudah masuk akal.
   - Pastikan koordinat titik asal (**Gerbang Utama UNS**) pada `data/metadata_osm.json` atau `src/config.py` memang berada di akses gerbang utama yang diinginkan.
3. **Konteks pendukung opsional untuk laporan (bukan input kode):**
   - Data publikasi **BPS Kota Surakarta** (*Kota Surakarta dalam Angka*) mengenai jumlah fasilitas kesehatan menurut kecamatan dapat dikutip di Bab I/IV sebagai konteks deskriptif.

Detail lengkap langkah verifikasi tersedia di [docs/CHECKLIST_DAN_DATA.md](docs/CHECKLIST_DAN_DATA.md).

---

## Cara Menjalankan

### Opsi 1: Google Colab (Direkomendasikan untuk Kerja Kelompok)

1. Unggah `main.ipynb` (atau clone repositori ini di Colab).
2. Jalankan sel instalasi dependensi (`osmnx`, `networkx`, `pandas`, `numpy`, `matplotlib`, `scipy`, `scikit-learn`).
3. Jalankan seluruh sel secara berurutan untuk mengunduh data OSM, memverifikasi data fasilitas, menjalankan Eksperimen A dan B, serta menyimpan seluruh tabel dan grafik ke folder `output/`.

### Opsi 2: Menjalankan Secara Lokal (Windows / Linux / macOS)

1. **Buat dan aktifkan virtual environment** (di Windows PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Jalankan seluruh pipeline** (unduh data + Eksperimen A + Eksperimen B + visualisasi):
   ```powershell
   python run_all.py
   ```
   Jika data sudah pernah diunduh dan Anda sudah mengedit `data/fasilitas_kesehatan.csv` secara manual, gunakan flag `--skip-download` agar skrip memakai data lokal tanpa menimpa hasil kurasi manual:
   ```powershell
   python run_all.py --skip-download
   ```
3. **Jalankan pengujian unit offline** (tidak memerlukan internet):
   ```powershell
   python -m unittest discover -s tests -v
   ```
4. **Jalankan aplikasi web interaktif (opsional, untuk demo):**
   ```powershell
   streamlit run app.py
   ```

---

## Luaran yang Dihasilkan

Setelah eksekusi selesai, berkas berikut akan tersedia:

- `data/road_network.graphml` — graf jaringan jalan Kecamatan Jebres.
- `data/fasilitas_kesehatan.csv` — daftar fasilitas kesehatan terstruktur beserta koordinat dan jarak snapping.
- `data/metadata_osm.json` — metadata pengambilan data OSM.
- `output/peta_jaringan_jebres.png` — peta jaringan jalan beserta 5 titik asal uji dan 15 fasilitas kesehatan kurasi Kec. Jebres.
- `output/hasil_dijkstra.csv` & `output/hasil_dijkstra_multiorigin.csv` — panjang rute (meter), waktu komputasi, validasi lintasan, dan status keterhubungan dari Gerbang Utama UNS serta 5 titik asal representatif.
- `output/ringkasan_fasilitas_terdekat.csv` — fasilitas kesehatan terdekat dari masing-masing titik asal uji.
- `output/rute_dijkstra_<id>.png` & `output/rute_terdekat_<asal>.png` — visualisasi rute terpendek Dijkstra menuju fasilitas tujuan.
- `output/perbandingan_fasilitas_dijkstra_vs_fw.csv` & `output/perbandingan_rute_dijkstra_vs_fw.png` — perbandingan langsung Dijkstra vs Floyd-Warshall pada subgraf koridor fasilitas ($V \le 200$).
- `output/perbandingan_algoritma.csv` — perbandingan jarak Dijkstra vs Floyd-Warshall untuk setiap pasangan query uji beserta selisih absolutnya.
- `output/ringkasan_skala_graf.csv` & `output/ringkasan_jumlah_query.csv` — perbandingan waktu komputasi rata-rata/median lintas ukuran subgraf (~50, ~100, ~150 simpul) dan variasi jumlah query (10, 50, 100, 250).
- `output/grafik_waktu_ukuran_graf.png` & `output/grafik_waktu_jumlah_query.png` — grafik perbandingan kinerja komputasi.

---

## Metodologi Singkat & Referensi

- **Dijkstra (1959):** Menyelesaikan *single-source shortest path* pada graf berbobot nonnegatif dengan kompleksitas umum $O((V + E)\log V)$ menggunakan *binary heap*.
- **Floyd-Warshall (1962):** Menyelesaikan *all-pairs shortest path* dengan pemrograman dinamis berdimensi $O(V^3)$ waktu dan $O(V^2)$ memori; dijalankan pada subgraf terhubung berukuran terbatas ($\le 200$ simpul) dan dibandingkan menggunakan pasangan query *reachable* yang identik.

### Daftar Pustaka Utama

- Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271. https://doi.org/10.1007/BF01386390
- Floyd, R. W. (1962). Algorithm 97: Shortest path. *Communications of the ACM*, 5(6), 345. https://doi.org/10.1145/367766.368168
- Boeing, G. (2017). OSMnx: A Python package to work with graph-theoretic OpenStreetMap street networks. *Journal of Open Source Software*, 2(12), 215. https://doi.org/10.21105/joss.00215
- Badan Pusat Statistik Kota Surakarta. (2025). *Kota Surakarta dalam Angka 2025*. https://surakartakota.bps.go.id/

### Atribusi Data

© OpenStreetMap contributors, data tersedia di bawah lisensi Open Database License (ODbL). Lihat https://www.openstreetmap.org/copyright.
