# Panduan Persiapan Data & Checklist Pengerjaan

Dokumen ini merangkum data apa saja yang **otomatis diambil oleh kode** dan apa saja yang **perlu diverifikasi atau disiapkan secara manual** sebelum menyusun laporan akhir.

---

## 1. Status Kebutuhan Data

| Item | Sumber | Cara Mendapatkan | Perlu Cari Manual Sebelum Run? |
| :--- | :--- | :--- | :--- |
| Jaringan jalan Kec. Jebres (`road_network.graphml`) | OpenStreetMap | Otomatis via `osmnx.graph_from_place` | **Tidak** (butuh internet saat run pertama) |
| Daftar fasilitas kesehatan (`fasilitas_kesehatan.csv`) | OpenStreetMap | Otomatis via `osmnx.features_from_place` | **Tidak sebelum run**, tetapi **wajib dicek manual setelah diunduh** |
| Koordinat Gerbang Utama UNS | OpenStreetMap / Nominatim | Otomatis via `osmnx.geocode` (dengan fallback koordinat terverifikasi) | **Cek ulang** koordinat hasil geocode di peta |
| Jumlah fasilitas kesehatan menurut kecamatan (konteks Bab I/IV) | BPS Kota Surakarta (*Kota Surakarta dalam Angka*) | Unduh manual dari `surakartakota.bps.go.id` | **Opsional** (hanya konteks deskriptif di laporan, bukan input program) |
| Artikel referensi (Dijkstra 1959, Floyd 1962, Boeing 2017) | Portal jurnal / DOI | Unduh untuk sitasi Bab II | **Ya** (untuk penyusunan laporan, bukan untuk menjalankan kode) |

---

## 2. Alur Kurasi Manual Setelah Unduhan Pertama

1. Jalankan tahap pengambilan data (`python run_all.py` atau jalankan sel pengunduhan di `main.ipynb`).
2. Buka `data/metadata_osm.json` dan catat tanggal pengambilan, query wilayah, serta jumlah simpul & sisi untuk dimasukkan ke Bab III laporan.
3. Buka `data/fasilitas_kesehatan.csv`:
   - Periksa apakah nama fasilitas sudah jelas (mis. RSUD Dr. Moewardi, RS Hermina Solo, RSJ Daerah Surakarta, RS UNS, Klinik Pratama, Puskesmas di wilayah Jebres).
   - Hapus baris yang bukan tujuan relevan atau duplikat dengan nama berbeda.
   - Jika ada fasilitas kesehatan penting yang belum muncul dari tag OSM default atau titik koordinatnya kurang tepat, tambahkan/perbaiki barisnya lalu isi kolom `verified` menjadi `true`.
4. Jalankan ulang eksperimen dengan `--skip-download` (`python run_all.py --skip-download`) agar perhitungan rute memakai `data/fasilitas_kesehatan.csv` yang sudah Anda bersihkan.
5. Periksa `output/peta_jaringan_jebres.png` dan gambar rute `output/rute_dijkstra_*.png` untuk memastikan titik snapping jalan berada di jalan akses yang masuk akal.

---

## 3. Catatan Penting Validitas Laporan

- **Jangan menyebut hasil sebagai "rute tercepat":** bobot graf adalah panjang jalan dalam meter (`length`), bukan waktu tempuh.
- **Jangan menyebut daftar OSM sebagai daftar lengkap 100% fasilitas di Jebres:** laporkan sesuai hasil pengambilan dan verifikasi pada tanggal tercatat.
- **Pisahkan waktu unduh dari waktu komputasi:** modul `src/algorithms.py` hanya mengukur durasi algoritma menggunakan `time.perf_counter()` setelah graf sudah berada di memori.
- **Laporkan pasangan *unreachable* secara jujur:** jika ada jalan satu arah yang menyebabkan tujuan tidak terjangkau dari titik asal atau di dalam subgraf, catat statusnya sebagai tidak terhubung.
