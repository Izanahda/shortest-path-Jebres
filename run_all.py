"""Skrip CLI untuk menjalankan seluruh eksperimen Dijkstra dan Floyd-Warshall."""

from __future__ import annotations

import argparse
import json

from src.algorithms import (
    compare_dijkstra_vs_fw_on_facilities,
    run_dijkstra_to_facilities,
    run_multi_origin_dijkstra,
    run_scaling_experiments,
)
from src.config import METADATA_PATH, OUTPUT_DIR
from src.data_collection import (
    collect_and_save_all,
    load_health_facilities,
    load_road_network,
    resolve_origin,
    resolve_representative_origins,
)
from src.visualization import (
    plot_dijkstra_routes,
    plot_dijkstra_vs_fw_route_comparison,
    plot_nearest_routes_multi_origin,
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
        default=5,
        help="Jumlah maksimum gambar rute Dijkstra dari titik asal utama (default: 5).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.skip_download:
        print("[1/5] Memuat data jaringan jalan & fasilitas kesehatan dari folder data/ ...")
        G = load_road_network()
        facilities_df = load_health_facilities(G)
        if METADATA_PATH.exists():
            metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
            origin_info = metadata["origin"]
        else:
            origin_info = resolve_origin(G)
    else:
        print("[1/5] Mengunduh data jaringan jalan & fasilitas kesehatan dari OpenStreetMap ...")
        G, facilities_df, metadata = collect_and_save_all()
        origin_info = metadata["origin"]

    representative_origins = resolve_representative_origins(G)
    print(
        f"    Graf dimuat: {G.number_of_nodes()} simpul, {G.number_of_edges()} sisi | "
        f"Fasilitas valid: {len(facilities_df)} | Titik asal uji: {len(representative_origins)}"
    )

    print("[2/5] Menjalankan Eksperimen A (Dijkstra dari Gerbang Utama UNS & multi-asal) ...")
    results_df, routes = run_dijkstra_to_facilities(
        G, origin_node=origin_info["snapped_node"], facilities_df=facilities_df
    )
    results_df.to_csv(OUTPUT_DIR / "hasil_dijkstra.csv", index=False)

    multi_df, nearest_df, routes_by_origin = run_multi_origin_dijkstra(
        G, origins=representative_origins, facilities_df=facilities_df
    )
    multi_df.to_csv(OUTPUT_DIR / "hasil_dijkstra_multiorigin.csv", index=False)
    nearest_df.to_csv(OUTPUT_DIR / "ringkasan_fasilitas_terdekat.csv", index=False)

    print("[3/5] Membandingkan Dijkstra vs Floyd-Warshall pada subgraf koridor fasilitas ...")
    fac_comp_df, fac_summary, H_corridor, route_map = compare_dijkstra_vs_fw_on_facilities(
        G, origin_info=origin_info, facilities_df=facilities_df
    )
    fac_comp_df.to_csv(OUTPUT_DIR / "perbandingan_fasilitas_dijkstra_vs_fw.csv", index=False)
    print(
        f"    Subgraf koridor: V={fac_summary['V_nodes']}, E={fac_summary['E_edges']}, "
        f"Faskes={fac_summary['jumlah_faskes_uji']}, max_selisih={fac_summary['max_selisih_m']:.2e} m, "
        f"valid={fac_summary['semua_rute_valid']}"
    )

    print("[4/5] Menjalankan Eksperimen B (Skala Ukuran Graf & Jumlah Query) ...")
    size_df, query_df, comp_df = run_scaling_experiments(
        G, center_node=origin_info["snapped_node"]
    )
    size_df.to_csv(OUTPUT_DIR / "ringkasan_skala_graf.csv", index=False)
    query_df.to_csv(OUTPUT_DIR / "ringkasan_jumlah_query.csv", index=False)
    comp_df.to_csv(OUTPUT_DIR / "perbandingan_algoritma.csv", index=False)

    print("[5/5] Membuat peta jaringan, peta rute, dan grafik perbandingan di folder output/ ...")
    plot_network_and_facilities(
        G, origin_info, facilities_df, representative_origins=representative_origins
    )
    plot_dijkstra_routes(G, results_df, routes, max_plots=args.max_route_plots)
    plot_nearest_routes_multi_origin(G, nearest_df, routes_by_origin)
    plot_dijkstra_vs_fw_route_comparison(G, H_corridor, fac_comp_df, route_map)
    plot_scaling_charts(size_df, query_df)

    print("Selesai! Seluruh hasil tersimpan di:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
