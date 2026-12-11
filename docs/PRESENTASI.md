# Kerangka Materi Presentasi (13 Slide — Maksimal 15 Slide)
**Judul:** Analisis Perbandingan Kinerja Algoritma Dijkstra dan Floyd-Warshall dalam Menentukan Jalur Terpendek Menuju Fasilitas Kesehatan di Kecamatan Jebres, Kota Surakarta

---

## Slide 1 — Judul dan Identitas Anggota
- **Judul Proyek:** Analisis Perbandingan Kinerja Algoritma Dijkstra dan Floyd-Warshall dalam Menentukan Jalur Terpendek Menuju Fasilitas Kesehatan di Kecamatan Jebres, Kota Surakarta
- **Mata Kuliah:** Riset Operasi (*Network Optimization*)
- **Kelompok / Anggota 1–4 / Program Studi / Dosen Pengampu:** *(isi sesuai identitas kelompok)*

## Slide 2 — Latar Belakang
- Jarak garis lurus (*Euclidean*) tidak sama dengan jarak tempuh di jaringan jalan nyata karena adanya belokan, persimpangan, dan jalan satu arah.
- Akses menuju fasilitas kesehatan dapat dimodelkan sebagai persoalan *shortest path* pada graf berarah berbobot.
- Menggunakan data terbuka OpenStreetMap (OSM) melalui `OSMnx` untuk merepresentasikan jaringan jalan Kecamatan Jebres.

## Slide 3 — Rumusan Masalah & Tujuan
- **Rumusan Masalah:** Pemodelan graf berarah berbobot, rute minimum Dijkstra dari UNS ke fasilitas kesehatan, perhitungan *all-pairs* Floyd-Warshall pada subgraf, perbandingan jarak & waktu komputasi, serta pengaruh ukuran graf dan jumlah *query*.
- **Tujuan:** Memodelkan jaringan jalan, mengimplementasikan kedua algoritma di Python, memvalidasi kesesuaian jarak, dan menganalisis kesesuaian penggunaan masing-masing algoritma.

## Slide 4 — Batasan Penelitian
- Wilayah: Kecamatan Jebres, Kota Surakarta (diambil via titik pusat `-7.558, 110.848` radius `3.000 m` karena Nominatim tidak memiliki poligon batas kecamatan).
- Jaringan jalan kendaraan (`network_type="drive"`), bobot = panjang ruas dalam meter (`length`).
- Titik asal: Gerbang Utama UNS (`-7.558, 110.856`).
- Tidak memodelkan kemacetan, kecepatan, lampu lalu lintas, atau prioritas ambulans (bukan rute tercepat operasional).
- Floyd-Warshall dibatasi pada subgraf terhubung $\le 200$ simpul (`50`, `100`, `150`).

## Slide 5 — Teori Graf dan *Shortest Path*
- Graf berarah berbobot $G = (V, E)$, dengan $V$ = simpul persimpangan, $E$ = ruas jalan berarah, dan $w(u,v) \ge 0$ = panjang ruas (meter).
- Fungsi tujuan: $\min Z(s,t) = \sum_{(u,v)\in P} w(u,v)$.
- Jika tidak ada lintasan berarah, pasangan dilaporkan sebagai *unreachable*.

## Slide 6 — Algoritma Dijkstra (1959)
- Menyelesaikan *single-source shortest path* pada graf berbobot nonnegatif.
- Relaksasi sisi: $d(v) \leftarrow \min(d(v), d(u) + w(u,v))$.
- Kompleksitas dengan *binary heap*: waktu $O((V+E)\log V)$, ruang $O(V+E)$.
- Cocok untuk pencarian rute dari satu titik asal ke beberapa tujuan.

## Slide 7 — Algoritma Floyd-Warshall (1962)
- Menyelesaikan *all-pairs shortest path* dengan pemrograman dinamis bertahap.
- Transisi: $D^{(k)}[i,j] = \min(D^{(k-1)}[i,j], D^{(k-1)}[i,k] + D^{(k-1)}[k,j])$.
- Kompleksitas: waktu $O(V^3)$, ruang $O(V^2)$.
- Cocok ketika dibutuhkan banyak *query* antarpasangan pada graf berukuran terbatas.

## Slide 8 — Dataset & Preprocessing (OSM)
- Diambil pada **11 Desember 2026** menggunakan `OSMnx` (`© OpenStreetMap contributors, ODbL`).
- Graf jaringan jalan: **7.963 simpul** dan **20.743 sisi**.
- Fasilitas kesehatan (`amenity`/`healthcare`): **38 fitur mentah** $\rightarrow$ **36 fasilitas unik** setelah pembersihan nama & duplikat.
- Titik asal & tujuan di-*snap* ke simpul graf terdekat (*snapping* Gerbang UNS: `290,88 m`).

## Slide 9 — Metodologi & Skenario Eksperimen
- **Eksperimen A:** Dijkstra dari Gerbang Utama UNS menuju 36 fasilitas kesehatan.
- **Eksperimen B:** Subgraf *strongly connected* diambil secara deterministik (BFS dari UNS) untuk $V \in \{50, 100, 150\}$ dan variasi *query* $\in \{10, 50, 100, 250\}$ (5 pengulangan, rata-rata & median, tanpa waktu unduh).
- Validasi numerik: `np.allclose(..., rtol=1e-7, atol=1e-6)`.

## Slide 10 — Implementasi Program
- Struktur modular Python: `src/config.py`, `src/data_collection.py`, `src/algorithms.py`, `src/visualization.py`, dijalankan via `run_all.py` atau `main.ipynb` (Google Colab).
- Dilengkapi unit test offline (`tests/test_algorithms.py`) — 5/5 uji lulus.

## Slide 11 — Visualisasi Peta & Rute (Eksperimen A)
- Sisipkan gambar:
  - `output/peta_jaringan_jebres.png` (sebaran 36 fasilitas & Gerbang UNS).
  - `output/rute_dijkstra_36.png` (RS Jantung Emirates Indonesia: `368,11 m`).
  - `output/rute_dijkstra_30.png` (RSUD Dr. Moewardi Surakarta: `1.656,40 m`).
- Seluruh 36 fasilitas berhasil terhubung; 5 terdekat: RS Jantung Emirates (`368,11 m`), Swd (`655,30 m`), Klinik Pratama Aisyiyah (`1.026,12 m`), Puskesmas Ngoresan (`1.033,14 m`), RSJD Surakarta (`1.321,35 m`).

## Slide 12 — Hasil Perbandingan & Pembahasan (Eksperimen B)
- **Konsistensi jarak:** Selisih maksimum $\le 4,55 \times 10^{-13}$ m (100% konsisten).
- **Variasi ukuran graf (50 query):**
  - $V=50$: Dijkstra `0,002615 s` vs FW `0,000881 s`
  - $V=100$: Dijkstra `0,003078 s` vs FW `0,002104 s`
  - $V=150$: Dijkstra `0,005960 s` vs FW `0,005424 s`
- **Variasi jumlah query ($V=100$):**
  - `10 query`: Dijkstra `0,000557 s` vs FW `0,002062 s` (Dijkstra $3,7\times$ lebih cepat)
  - `250 query`: Dijkstra `0,017219 s` vs FW `0,002219 s` (FW $7,8\times$ lebih cepat)
- Sisipkan grafik: `output/grafik_waktu_ukuran_graf.png` dan `output/grafik_waktu_jumlah_query.png`.

## Slide 13 — Kesimpulan dan Saran
- **Kesimpulan:** Graf jalan Jebres berhasil dimodelkan; Dijkstra & Floyd-Warshall menghasilkan jarak identik; Dijkstra unggul untuk *query* sedikit & graf besar, sedangkan Floyd-Warshall unggul untuk *query* massal pada subgraf terbatas.
- **Saran:** Kurasi manual lanjutan pada `fasilitas_kesehatan.csv` (menyaring batas administratif & entri non-klinis) dan integrasi bobot waktu tempuh/lalu lintas untuk aplikasi navigasi operasional.
