# Analisis Perbandingan Kinerja Algoritma Dijkstra dan Floyd-Warshall Menuju Fasilitas Kesehatan di Kecamatan Jebres, Kota Surakarta

Proyek Ujian Akhir Semester (UAS) Mata Kuliah **Riset Operasi** — topik *Network Optimization*.

Repositori ini memodelkan jaringan jalan kendaraan (`network_type="drive"`) di wilayah Kecamatan Jebres, Kota Surakarta sebagai **graf berarah berbobot** menggunakan data OpenStreetMap, lalu membandingkan hasil jalur terpendek dan waktu komputasi antara algoritma **Dijkstra** dan **Floyd-Warshall**.

> **Catatan Ruang Lingkup:** Model ini mengoptimalkan **panjang ruas jalan dalam meter** (`length`), bukan waktu tempuh aktual. Kemacetan, batas kecepatan, lampu lalu lintas, kondisi jalan, maupun prioritas kendaraan darurat tidak dimodelkan, sehingga hasilnya tidak dapat langsung digunakan sebagai rute tercepat atau rekomendasi navigasi ambulans operasional.

---

## Tujuan Penelitian

1. Memodelkan jaringan jalan Kecamatan Jebres menjadi graf berarah berbobot $G = (V, E)$ dengan bobot sisi berupa panjang ruas jalan (meter).
2. Mengimplementasikan algoritma Dijkstra dan Floyd-Warshall menggunakan Python (`OSMnx` dan `NetworkX`).
3. Menentukan rute dengan panjang minimum dari titik asal (Gerbang Utama UNS serta 5 titik asal uji representatif di Kec. Jebres) menuju fasilitas kesehatan yang terverifikasi (Eksperimen A).
4. Membandingkan kesesuaian jarak, lintasan, dan waktu komputasi kedua algoritma pada subgraf koridor fasilitas maupun subgraf uji skala terbatas ($V \le 200$) dengan himpunan query yang identik (Eksperimen B).
5. Menganalisis pengaruh ukuran graf dan jumlah query terhadap kinerja masing-masing algoritma.

---

## Struktur Repositori

```text
shortest-path-Jebres/
├── data/
│   ├── road_network.graphml         # Graf jaringan jalan OSM (7.963 simpul, 20.743 sisi)
│   ├── fasilitas_kesehatan.csv      # 15 fasilitas kesehatan kurasi Kec. Jebres + hasil snapping node
│   ├── fasilitas_kesehatan_raw.csv  # Data mentah hasil query fasilitas kesehatan OSM
│   └── metadata_osm.json            # Metadata query wilayah, koordinat asal, & waktu ambil data
├── src/
│   ├── __init__.py
│   ├── config.py                    # Konfigurasi wilayah, fallback radius, 5 titik asal, & parameter uji
│   ├── data_collection.py           # Pengunduhan jaringan jalan & fasilitas kesehatan OSM + snapping
│   ├── algorithms.py                # Implementasi Dijkstra, Floyd-Warshall, & skenario eksperimen
│   └── visualization.py             # Visualisasi peta jaringan, perbandingan rute, dan grafik kinerja
├── tests/
│   └── test_algorithms.py           # Pengujian offline konsistensi jarak, rekonstruksi rute, & subgraf
├── app.py                           # Aplikasi web interaktif Streamlit (demo Dijkstra vs Floyd-Warshall)
├── run_all.py                       # Skrip CLI untuk menjalankan seluruh alur eksperimen
├── requirements.txt                 # Daftar pustaka Python yang dibutuhkan
├── .gitignore
└── README.md
```

Folder `output/` (peta jaringan, peta rute, tabel CSV hasil, dan grafik perbandingan) dibuat otomatis saat `run_all.py` dijalankan dan diabaikan oleh Git (`.gitignore`).

---

## Dataset & Catatan Validitas Data

Dataset hasil pengambilan OpenStreetMap **sudah tersedia di dalam folder `data/`** (`data/metadata_osm.json` mencatat graf jaringan jalan dengan 7.963 simpul dan 20.743 sisi, titik asal Gerbang Utama UNS di Jl. Ir. Sutami `(-7.563875, 110.854057)`, serta 15 fasilitas kesehatan kurasi Kec. Jebres).

- Jika ingin memakai data yang sudah ada di repo, jalankan `run_all.py --skip-download` atau langsung buka `app.py`.
- Jika ingin mengunduh ulang dari OpenStreetMap (membutuhkan internet), jalankan `run_all.py` tanpa `--skip-download`.
- Daftar fasilitas kesehatan pada `data/fasilitas_kesehatan.csv` bersumber dari OSM (bukan daftar lengkap seluruh fasilitas di Jebres) dan sudah melalui proses kurasi/verifikasi (`verified = True`).

---

## Cara Menjalankan (Lokal di Windows PowerShell)

1. **Buat virtual environment dan install dependensi** (cukup sekali saja):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   *(Opsional, jika ingin mengaktifkan environment di terminal: `.\.venv\Scripts\Activate.ps1`)*

2. **Jalankan eksperimen lengkap menggunakan data lokal di `data/`** (menghasilkan seluruh tabel, peta, dan grafik ke `output/`):
   ```powershell
   .\.venv\Scripts\python.exe run_all.py --skip-download
   ```
   Jika ingin mengunduh ulang data terbaru dari OpenStreetMap:
   ```powershell
   .\.venv\Scripts\python.exe run_all.py
   ```

3. **Jalankan aplikasi web interaktif Streamlit (`app.py`):**
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```
   Setelah dijalankan, buka URL lokal yang muncul di terminal (biasanya `http://localhost:8501`) melalui browser.
   - **Tab 1:** Pencarian rute terpendek menuju fasilitas kesehatan pada graf penuh (Dijkstra).
   - **Tab 2:** Perbandingan langsung rute, jarak, dan waktu komputasi Dijkstra vs Floyd-Warshall pada subgraf terhubung (`50`, `100`, `150` simpul).
   - **Tab 3:** Ringkasan tabel dan grafik hasil eksperimen dari folder `output/`.

4. **Jalankan pengujian unit offline** (tidak memerlukan internet):
   ```powershell
   .\.venv\Scripts\python.exe -m unittest discover -s tests -v
   ```

---

## Luaran yang Dihasilkan (`output/`)

Setelah `run_all.py` selesai dijalankan, berkas berikut akan tersedia di folder `output/`:

- `output/peta_jaringan_jebres.png` — peta jaringan jalan beserta 5 titik asal uji dan 15 fasilitas kesehatan kurasi Kec. Jebres.
- `output/hasil_dijkstra.csv` & `output/hasil_dijkstra_multiorigin.csv` — panjang rute (meter), waktu komputasi, validasi lintasan, dan status keterhubungan dari Gerbang Utama UNS serta 5 titik asal representatif.
- `output/ringkasan_fasilitas_terdekat.csv` — fasilitas kesehatan terdekat dari masing-masing titik asal uji.
- `output/rute_dijkstra_<id>.png` & `output/rute_terdekat_<asal>.png` — visualisasi rute terpendek Dijkstra menuju fasilitas tujuan.
- `output/perbandingan_fasilitas_dijkstra_vs_fw.csv` & `output/perbandingan_rute_dijkstra_vs_fw.png` — perbandingan langsung Dijkstra vs Floyd-Warshall pada subgraf koridor fasilitas ($V \le 200$).
- `output/perbandingan_algoritma.csv` — perbandingan jarak Dijkstra vs Floyd-Warshall untuk setiap pasangan query uji beserta selisih absolutnya.
- `output/ringkasan_skala_graf.csv` & `output/ringkasan_jumlah_query.csv` — perbandingan waktu komputasi rata-rata/median lintas ukuran subgraf (`50`, `100`, `150` simpul) dan variasi jumlah query (`10`, `50`, `100`, `250`).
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
