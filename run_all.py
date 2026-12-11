"""Skrip CLI untuk menjalankan seluruh eksperimen Dijkstra dan Floyd-Warshall."""

from __future__ import annotations

import argparse
import json

from src.algorithms import run_dijkstra_to_facilities, run_scaling_experiments
from src.config import METADATA_PATH, OUTPUT_DIR
from src.data_collection import (
    collect_and_save_all,
    load_health_facilities,
    load_road_network,
    resolve_origin,
)
from src.visualization import (
    plot_dijkstra_routes,
    plot_network_and_facilities,
    plot_scaling_charts,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analisis Jalur Terpendek Kec. Jebres (Dijkstra vs Floyd-Warshall)"
    )
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Gunakan data lokal di folder data/ tanpa mengunduh ulang dari OpenStreetMap.",
    )
    parser.add_argument(
        "--max-route-plots",
        type=int,
        default=15,
        help="Jumlah maksimum gambar rute Dijkstra yang disimpan (default: 15).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.skip_download:
        print("[1/4] Memuat data jaringan jalan & fasilitas kesehatan dari folder data/ ...")
        G = load_road_network()
        facilities_df = load_health_facilities(G)
        if METADATA_PATH.exists():
            metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
            origin_info = metadata["origin"]
        else:
            origin_info = resolve_origin(G)
    else:
        print("[1/4] Mengunduh data jaringan jalan & fasilitas kesehatan dari OpenStreetMap ...")
        G, facilities_df, metadata = collect_and_save_all()
        origin_info = metadata["origin"]

    print(
        f"    Graf dimuat: {G.number_of_nodes()} simpul, {G.number_of_edges()} sisi | "
        f"Fasilitas valid: {len(facilities_df)}"
    )

    print("[2/4] Menjalankan Eksperimen A (Dijkstra dari Gerbang Utama UNS ke fasilitas kesehatan) ...")
    results_df, routes = run_dijkstra_to_facilities(
        G, origin_node=origin_info["snapped_node"], facilities_df=facilities_df
    )
    results_df.to_csv(OUTPUT_DIR / "hasil_dijkstra.csv", index=False)
    print(f"    Hasil Dijkstra disimpan ke {OUTPUT_DIR / 'hasil_dijkstra.csv'}")

    print("[3/4] Menjalankan Eksperimen B (Perbandingan Dijkstra vs Floyd-Warshall) ...")
    size_df, query_df, comp_df = run_scaling_experiments(
        G, center_node=origin_info["snapped_node"]
    )
    size_df.to_csv(OUTPUT_DIR / "ringkasan_skala_graf.csv", index=False)
    query_df.to_csv(OUTPUT_DIR / "ringkasan_jumlah_query.csv", index=False)
    comp_df.to_csv(OUTPUT_DIR / "perbandingan_algoritma.csv", index=False)

    print("[4/4] Membuat peta dan grafik perbandingan di folder output/ ...")
    plot_network_and_facilities(G, origin_info, facilities_df)
    plot_dijkstra_routes(G, results_df, routes, max_plots=args.max_route_plots)
    plot_scaling_charts(size_df, query_df)

    print("Selesai! Seluruh hasil tersimpan di:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
