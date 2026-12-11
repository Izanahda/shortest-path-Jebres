# Laporan Akhir Proyek Ujian Akhir Semester
## Analisis Perbandingan Kinerja Algoritma Dijkstra dan Floyd-Warshall dalam Menentukan Jalur Terpendek Menuju Fasilitas Kesehatan di Kecamatan Jebres, Kota Surakarta

**Mata Kuliah:** Riset Operasi (*Network Optimization*)

| Identitas | Keterangan |
| :--- | :--- |
| Kelompok | `........................................................` |
| Anggota 1 (Koordinator & Bab I) | `........................................................` |
| Anggota 2 (Kajian Teori) | `........................................................` |
| Anggota 3 (Data & Program) | `........................................................` |
| Anggota 4 (Hasil & Analisis) | `........................................................` |
| Program Studi / Kelas | `........................................................` |
| Dosen Pengampu | `........................................................` |

---

## Ringkasan Eksekutif

Proyek ini memodelkan jaringan jalan kendaraan (`network_type="drive"`) di wilayah Kecamatan Jebres, Kota Surakarta sebagai graf berarah berbobot $G = (V, E)$ dengan bobot sisi berupa panjang ruas jalan dalam meter (`length`) dari OpenStreetMap (OSM). Dua algoritma *shortest path*—**Dijkstra** (*single-source*) dan **Floyd-Warshall** (*all-pairs*)—diimplementasikan menggunakan Python (`OSMnx` dan `NetworkX`) untuk mengevaluasi akses menuju fasilitas kesehatan serta membandingkan akurasi jarak dan waktu komputasi.

Hasil pengambilan data pada **11 Desember 2026** (menggunakan metode *fallback* koordinat pusat Jebres `-7.558, 110.848` dengan radius `3.000 m`) menghasilkan graf dengan **7.963 simpul** dan **20.743 sisi**, serta **36 fasilitas kesehatan** bernama unik. Pada Eksperimen A, algoritma Dijkstra berhasil menemukan lintasan menuju seluruh 36 fasilitas dari Gerbang Utama Universitas Sebelas Maret (UNS), dengan fasilitas terdekat adalah **Rumah Sakit Jantung Emirates Indonesia** (`368,11 m`) dan fasilitas rujukan besar seperti **RSJD Surakarta** (`1.321,35 m`), **RSUD Dr. Moewardi Surakarta** (`1.656,40 m`), dan **RS Hermina Surakarta** (`1.699,20 m`). Pada Eksperimen B (subgraf terhubung $\le 150$ simpul), kedua algoritma menghasilkan jarak minimum yang identik (`max_selisih_m <= 4,55e-13 m`). Untuk jumlah query kecil (`10 query` pada $V=100$), Dijkstra sekitar **3,7 kali lebih cepat** (`0,000557 s` vs `0,002062 s`), sedangkan pada beban query tinggi (`250 query` pada $V=100$), Floyd-Warshall menjadi sekitar **7,8 kali lebih cepat** (`0,002219 s` vs `0,017219 s`) karena biaya matriks jarak $O(V^3)$ teramortisasi oleh waktu akses $O(1)$.

> **Catatan Ruang Lingkup:** Penelitian ini mengoptimalkan panjang jaringan jalan (meter), bukan waktu tempuh aktual. Faktor kemacetan, kecepatan kendaraan, lampu lalu lintas, kondisi jalan, dan prioritas kendaraan darurat tidak dimodelkan sehingga hasilnya bukan rekomendasi rute ambulans operasional.

---

## Bab I — Pendahuluan

### 1.1 Latar Belakang
Aksesibilitas menuju fasilitas kesehatan merupakan persoalan krusial dalam perencanaan transportasi perkotaan. Jarak garis lurus (*Euclidean/Haversine*) antara dua lokasi sering kali tidak mencerminkan jarak perjalanan sebenarnya karena kendaraan harus mengikuti jaringan jalan yang tersedia, mematuhi arah jalan (*one-way*), dan melewati persimpangan.

Dalam kerangka *Network Optimization* pada mata kuliah Riset Operasi, jaringan jalan dapat dimodelkan sebagai graf berarah berbobot, sehingga pencarian rute terpendek dapat diselesaikan menggunakan algoritma *shortest path*. Penelitian ini membandingkan kinerja algoritma **Dijkstra** dan **Floyd-Warshall** pada jaringan jalan di sekitar Kecamatan Jebres, Kota Surakarta, dengan memanfaatkan data terbuka OpenStreetMap melalui pustaka `OSMnx`.

### 1.2 Rumusan Masalah
1. Bagaimana memodelkan jaringan jalan Kecamatan Jebres menjadi graf berarah berbobot?
2. Bagaimana menentukan jalur dengan total panjang ruas jalan minimum dari titik asal (Gerbang Utama UNS) menuju fasilitas kesehatan menggunakan algoritma Dijkstra?
3. Bagaimana menghitung jarak terpendek antarsemua pasangan simpul menggunakan algoritma Floyd-Warshall pada subgraf pengujian?
4. Bagaimana perbandingan hasil jarak dan waktu komputasi kedua algoritma pada skenario pengujian yang setara?
5. Bagaimana pengaruh ukuran graf dan jumlah permintaan pencarian rute (*query*) terhadap kinerja kedua algoritma?

### 1.3 Tujuan Penelitian
- Memodelkan jaringan jalan Kecamatan Jebres sebagai graf berarah berbobot $G = (V, E)$.
- Mengimplementasikan algoritma Dijkstra dan Floyd-Warshall menggunakan Python (`OSMnx`, `NetworkX`, `NumPy`, `Pandas`, `Matplotlib`).
- Menentukan rute dengan panjang minimum dari Gerbang Utama UNS menuju fasilitas kesehatan yang teridentifikasi.
- Membandingkan konsistensi jarak dan kinerja komputasi kedua algoritma pada himpunan *query* yang sama.
- Menganalisis kelebihan, keterbatasan, dan kesesuaian penggunaan masing-masing algoritma.

### 1.4 Batasan Masalah
- **Wilayah penelitian:** Kecamatan Jebres, Kota Surakarta. Karena geocoder Nominatim tidak menyediakan poligon batas administratif kecamatan untuk query teks Jebres, pengambilan data menggunakan metode *fallback* koordinat pusat area Jebres (`-7.558, 110.848`) dengan radius `3.000 m`.
- **Jenis jaringan:** Jaringan jalan kendaraan bermotor (`network_type="drive"`).
- **Bobot sisi:** Panjang ruas jalan dalam meter (`length`), bukan waktu tempuh.
- **Titik asal:** Gerbang Utama UNS (`-7.558, 110.856`, dipetakan ke simpul jaringan `1706026680` dengan jarak *snapping* `290,88 m`).
- **Titik tujuan:** Fasilitas kesehatan yang teridentifikasi pada data OSM dengan tag `amenity`/`healthcare` (`hospital`, `clinic`, `centre`). Daftar akhir dilaporkan sesuai hasil pengambilan data dan tidak diasumsikan mencakup 100% seluruh fasilitas di lapangan.
- **Aspek non-jaringan:** Kemacetan, kecepatan, lampu lalu lintas, kondisi jalan, dan prioritas kendaraan darurat tidak dimodelkan.
- **Batasan Floyd-Warshall:** Dijalankan pada subgraf berarah terhubung dengan ukuran terbatas (`50`, `100`, `150` simpul; batas maksimum `200` simpul) agar dapat dieksekusi pada komputer standar.

---

## Bab II — Kajian Teori

### 2.1 Pemodelan Graf Jaringan Jalan
Jaringan jalan dimodelkan sebagai graf berarah berbobot $G = (V, E)$, dengan $V$ adalah himpunan simpul (*node*) yang merepresentasikan persimpangan atau ujung ruas jalan, dan $E$ adalah himpunan sisi berarah (*edge*) yang merepresentasikan segmen jalan. Setiap sisi $(u, v) \in E$ memiliki bobot nonnegatif $w(u, v) \ge 0$ berupa panjang ruas jalan dalam satuan meter.

### 2.2 Fungsi Tujuan
Untuk pasangan titik asal $s$ dan tujuan $t$, dicari lintasan berarah $P$ dari $s$ ke $t$ yang meminimalkan total panjang ruas jalan:

$$\min Z(s, t) = \sum_{(u, v) \in P} w(u, v)$$

Jika tidak terdapat lintasan berarah dari $s$ ke $t$, maka pasangan simpul tersebut dilaporkan sebagai **tidak terhubung** (*unreachable*).

### 2.3 Algoritma Dijkstra
Algoritma Dijkstra (1959) menyelesaikan masalah *single-source shortest path* pada graf berbobot nonnegatif. Algoritma ini mempertahankan estimasi jarak sementara $d(v)$ dari simpul asal $s$ dan memperbaruinya secara serakah melalui operasi relaksasi sisi:

$$d(v) \leftarrow \min\big(d(v),\; d(u) + w(u, v)\big)$$

Dengan struktur data *binary heap* (implementasi standar di `NetworkX`), kompleksitas waktunya adalah $O((V + E) \log V)$ dan kebutuhan ruangnya $O(V + E)$.

### 2.4 Algoritma Floyd-Warshall
Algoritma Floyd-Warshall (1962) menyelesaikan masalah *all-pairs shortest path* dengan pemrograman dinamis yang mempertimbangkan setiap simpul $k \in \{1, \dots, V\}$ sebagai simpul perantara secara bertahap:

$$D^{(k)}[i, j] = \min\big(D^{(k-1)}[i, j],\; D^{(k-1)}[i, k] + D^{(k-1)}[k, j]\big)$$

Kompleksitas waktunya adalah $O(V^3)$ dan kebutuhan ruang matriks jaraknya adalah $O(V^2)$. Untuk graf berarah, arah sisi dipertahankan pada matriks ketetanggaan awal.

### 2.5 Perbandingan Kompleksitas dan Hipotesis

| Algoritma | Cakupan | Kompleksitas Waktu | Kompleksitas Ruang |
| :--- | :--- | :--- | :--- |
| Dijkstra (*binary heap*) | Satu sumber ke tujuan | $O((V + E) \log V)$ | $O(V + E)$ |
| Floyd-Warshall | Semua pasangan simpul | $O(V^3)$ | $O(V^2)$ |

**Hipotesis:** Dijkstra lebih efisien untuk sejumlah kecil permintaan rute dari satu titik asal, sedangkan Floyd-Warshall unggul ketika banyak permintaan jarak antarpasangan simpul perlu dilayani setelah matriks $O(V^3)$ selesai dibentuk. Kedua algoritma harus menghasilkan nilai jarak minimum yang sama pada graf, arah, bobot, dan pasangan *query* yang identik.

---

## Bab III — Metodologi Penelitian

### 3.1 Alur Pengumpulan dan Pemeriksaan Data
1. **Pengunduhan jaringan jalan (`src/data_collection.py`):** Menggunakan `OSMnx` (`simplify=True`, `network_type="drive"`). Karena geocoder Nominatim tidak mengembalikan geometri poligon untuk query teks Kecamatan Jebres, sistem menggunakan *fallback* `graph_from_point((-7.558, 110.848), dist=3000)`.
2. **Ekstraksi fasilitas kesehatan:** Mengambil fitur OSM dengan tag `amenity`/`healthcare` bernilai `hospital`, `clinic`, atau `centre`. Titik representatif (*representative point*) dari poligon/node dikonversi ke koordinat `(latitude, longitude)`, disaring yang memiliki atribut `name`, dan dide-duplikasi berdasarkan nama.
3. **Pemetaan (*snapping*) ke graf:** Titik asal Gerbang Utama UNS dan setiap fasilitas dipetakan ke simpul jaringan terdekat menggunakan `osmnx.distance.nearest_nodes`.
4. **Metadata pengambilan data (`data/metadata_osm.json`):**
   - Waktu pengambilan (UTC): `2026-12-11T10:01:15.855328+00:00` (11 Desember 2026, 17:01 WIB).
   - Query wilayah: `point:-7.558,110.848;dist=3000m`.
   - Ukuran graf: **7.963 simpul** dan **20.743 sisi**.
   - Jumlah fitur fasilitas mentah: **38 fitur**; setelah pembersihan nama kosong & duplikat: **36 fasilitas**.

### 3.2 Pemodelan Graf dan Eksperimen (`src/algorithms.py`)
- **Konversi graf:** `MultiDiGraph` dari OSMnx dikonversi menjadi `DiGraph` sederhana (`to_simple_digraph`) dengan mempertahankan sisi paralel berbobot `length` terkecil dan menjaga arah jalan.
- **Eksperimen A (Rute Nyata):** Menjalankan `nx.single_source_dijkstra` dari simpul asal (`1706026680`) menuju seluruh 36 simpul fasilitas kesehatan. Waktu komputasi diukur per query menggunakan `time.perf_counter()` setelah graf berada di memori.
- **Eksperimen B (Perbandingan Kinerja):**
  - Subgraf berarah terhubung diambil dari *largest strongly connected component* (SCC) menggunakan penelusuran BFS deterministik mulai dari simpul Gerbang Utama UNS untuk target ukuran **50, 100, dan 150 simpul**.
  - Daftar pasangan `(Asal, Tujuan)` yang *reachable* dibentuk secara deterministik (`RANDOM_SEED = 42`) dan digunakan secara identik oleh Dijkstra maupun Floyd-Warshall (`nx.floyd_warshall_numpy`).
  - Pengukuran diulang sebanyak **5 kali** (`BENCHMARK_REPEATS = 5`) untuk melaporkan rata-rata dan median waktu komputasi, serta divalidasi dengan toleransi `rtol = 1e-7` dan `atol = 1e-6`.

---

## Bab IV — Hasil dan Pembahasan

### 4.1 Peta Jaringan Jalan dan Sebaran Fasilitas Kesehatan
Visualisasi jaringan jalan wilayah pengujian beserta posisi Gerbang Utama UNS dan 36 titik fasilitas kesehatan tersimpan pada [output/peta_jaringan_jebres.png](../output/peta_jaringan_jebres.png).

### 4.2 Hasil Eksperimen A: Rute Dijkstra Menuju Fasilitas Kesehatan
Dari 36 fasilitas kesehatan yang teridentifikasi dalam radius `3.000 m` dari titik tengah Jebres, seluruhnya berstatus **Berhasil** terhubung dari Gerbang Utama UNS. Ringkasan 10 fasilitas terdekat (selengkapnya di [output/hasil_dijkstra.csv](../output/hasil_dijkstra.csv)):

| Peringkat | Nama Fasilitas | Kategori OSM | Jarak Jaringan (m) | Jumlah Segmen | Waktu Komputasi (detik) |
| :---: | :--- | :--- | :---: | :---: | :---: |
| 1 | Rumah Sakit Jantung Emirates Indonesia | `amenity:hospital` | 368,11 | 3 | 0,000145 |
| 2 | Swd | `amenity:clinic` | 655,30 | 5 | 0,000906 |
| 3 | Klinik Pratama Aisyiyah | `amenity:clinic` | 1.026,12 | 9 | 0,001066 |
| 4 | Puskesmas Ngoresan | `amenity:clinic` | 1.033,14 | 24 | 0,001236 |
| 5 | RSJD SURAKARTA | `amenity:hospital` | 1.321,35 | 14 | 0,002347 |
| 6 | Bidan Selfi Rawung SKM Jebres | `amenity:clinic` | 1.338,06 | 20 | 0,002971 |
| 7 | RSUD Dr. Moewardi Surakarta | `amenity:hospital` | 1.656,40 | 19 | 0,003049 |
| 8 | Rumah Sakit Hermina Surakarta | `amenity:hospital` | 1.699,20 | 19 | 0,003932 |
| 9 | Posyandu Ngemplak Sutan RW 37 | `amenity:clinic` | 1.771,24 | 27 | 0,005340 |
| 10 | PUSKESMAS Pembantu Kandang Sapi | `amenity:clinic` | 1.937,04 | 27 | 0,004012 |

*Catatan validitas data:* Radius `3.000 m` ikut menjangkau beberapa fasilitas di perbatasan kecamatan tetangga (mis. RSI Kustati, RS PKU Muhammadiyah, Puskesmas Gajahan), serta terdapat entri OSM bertipe berbeda untuk kompleks yang sama (mis. `RSUD Dr. Moewardi Surakarta` dan `Gedung Flamboyan RSUD Dr Moewardi`) maupun entri berlabel singkat (`Swd`, `Ndog`, `Posyandu`, `Puskesmas`). Hal ini mencerminkan karakteristik kontribusi terbuka OSM dan dapat disaring lebih lanjut pada `data/fasilitas_kesehatan.csv`. Contoh visualisasi rute tersimpan di `output/rute_dijkstra_<No>.png`.

### 4.3 Hasil Eksperimen B: Validasi Jarak dan Pengaruh Ukuran Graf
Pengujian pada **50 query** yang sama dengan **5 pengulangan** untuk variasi ukuran subgraf ([output/ringkasan_skala_graf.csv](../output/ringkasan_skala_graf.csv)):

| Simpul ($V$) | Sisi ($E$) | Dijkstra Mean (s) | Dijkstra Median (s) | Floyd-Warshall Total Mean (s) | Floyd-Warshall Total Median (s) | Selisih Maksimum (m) | Konsisten? |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 50 | 107 | 0,002615 | 0,002286 | 0,000881 | 0,000675 | $2,27 \times 10^{-13}$ | Ya |
| 100 | 243 | 0,003078 | 0,002768 | 0,002104 | 0,001938 | $2,27 \times 10^{-13}$ | Ya |
| 150 | 359 | 0,005960 | 0,005781 | 0,005424 | 0,005081 | $4,55 \times 10^{-13}$ | Ya |

- **Validasi jarak:** Pada seluruh pengujian (termasuk sampel 50 pasangan di [output/perbandingan_algoritma.csv](../output/perbandingan_algoritma.csv)), selisih jarak kedua algoritma hanya berasal dari galat presisi *floating-point* ($\le 4,55 \times 10^{-13}$ meter), sehingga jarak minimum dinyatakan **100% konsisten**.
- **Pengaruh ukuran graf:** Pertumbuhan waktu komputasi Floyd-Warshall terlihat lebih curam seiring bertambahnya $V$ (dari `0,000881 s` pada $V=50$ menjadi `0,005424 s` pada $V=150$, naik $\sim 6,2\times$), selaras dengan kompleksitas teoretis $O(V^3)$. Grafik perbandingan tersedia di [output/grafik_waktu_ukuran_graf.png](../output/grafik_waktu_ukuran_graf.png).

### 4.4 Pengaruh Jumlah Query pada Ukuran Graf Tetap ($V = 100, E = 243$)
Pengujian variasi jumlah *query* pada subgraf `100` simpul dengan **5 pengulangan** ([output/ringkasan_jumlah_query.csv](../output/ringkasan_jumlah_query.csv)):

| Jumlah Query | Dijkstra Mean (s) | Floyd-Warshall Matriks (s) | Floyd-Warshall Total (s) | Algoritma Lebih Cepat |
| :---: | :---: | :---: | :---: | :--- |
| 10 | 0,000557 | 0,002056 | 0,002062 | **Dijkstra** ($\sim 3,7\times$) |
| 50 | 0,002942 | 0,002079 | 0,002100 | **Floyd-Warshall** ($\sim 1,4\times$) |
| 100 | 0,006985 | 0,002374 | 0,002414 | **Floyd-Warshall** ($\sim 2,9\times$) |
| 250 | 0,017219 | 0,002149 | 0,002219 | **Floyd-Warshall** ($\sim 7,8\times$) |

Waktu eksekusi Dijkstra meningkat linear terhadap jumlah *query*, sedangkan waktu total Floyd-Warshall relatif konstan (`~0,0021–0,0024 s`) karena matriks jarak dihitung sekali dan setiap *query* hanya melakukan pembacaan array $O(1)$. Grafik tersedia di [output/grafik_waktu_jumlah_query.png](../output/grafik_waktu_jumlah_query.png).

---

## Bab V — Kesimpulan dan Saran

### 5.1 Kesimpulan
1. Jaringan jalan kendaraan di area Kecamatan Jebres berhasil dimodelkan sebagai graf berarah berbobot (`7.963` simpul, `20.743` sisi) dari OpenStreetMap menggunakan `OSMnx`.
2. Algoritma Dijkstra berhasil menentukan jalur terpendek dari Gerbang Utama UNS menuju 36 fasilitas kesehatan yang teridentifikasi, dengan fasilitas terdekat RS Jantung Emirates Indonesia (`368,11 m`).
3. Pada subgraf terhubung ($V \le 150$), Dijkstra dan Floyd-Warshall menghasilkan jarak minimum yang konsisten (`max_selisih_m <= 4,55e-13 m`).
4. Dijkstra jauh lebih unggul untuk jumlah permintaan rute sedikit (`10 query`: `0,000557 s` vs `0,002062 s`), sedangkan Floyd-Warshall lebih efisien ketika jumlah *query* banyak pada graf berukuran kecil-menengah (`250 query`: `0,002219 s` vs `0,017219 s`), namun memiliki keterbatasan memori $O(V^2)$ dan waktu $O(V^3)$ pada graf kota skala besar.

### 5.2 Saran
- Melakukan verifikasi lapangan atau penyaringan manual lanjutan pada `data/fasilitas_kesehatan.csv` untuk memisahkan fasilitas di luar batas administratif Jebres serta menghapus duplikat/entri non-klinis.
- Untuk pengembangan lanjutan menuju sistem navigasi darurat/ambulans, bobot graf perlu diperluas menggunakan estimasi waktu tempuh, kecepatan ruas jalan, arah akses pintu masuk fasilitas, serta data lalu lintas dinamis.

---

## Daftar Pustaka

- Badan Pusat Statistik Kota Surakarta. (2025). *Kota Surakarta dalam Angka 2025*. https://surakartakota.bps.go.id/
- Boeing, G. (2017). OSMnx: A Python package to work with graph-theoretic OpenStreetMap street networks. *Journal of Open Source Software*, 2(12), 215. https://doi.org/10.21105/joss.00215
- Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271. https://doi.org/10.1007/BF01386390
- Floyd, R. W. (1962). Algorithm 97: Shortest path. *Communications of the ACM*, 5(6), 345. https://doi.org/10.1145/367766.368168
- NetworkX Developers. (n.d.). *Shortest paths*. https://networkx.org/documentation/stable/reference/algorithms/shortest_paths.html
- OpenStreetMap contributors. (n.d.). *OpenStreetMap* & *Copyright and License (ODbL)*. https://www.openstreetmap.org/copyright
