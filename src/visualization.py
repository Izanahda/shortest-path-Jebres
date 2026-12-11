"""Modul visualisasi peta jaringan, rute Dijkstra, dan grafik perbandingan algoritma."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import osmnx as ox
import pandas as pd

from src.config import OUTPUT_DIR

OSM_ATTRIBUTION = "© OpenStreetMap contributors (ODbL)"


def plot_network_and_facilities(
    G: nx.MultiDiGraph,
    origin_info: dict[str, Any],
    facilities_df: pd.DataFrame,
    output_path: Path = OUTPUT_DIR / "peta_jaringan_jebres.png",
    representative_origins: list[dict[str, Any]] | None = None,
) -> Path:
    """Membuat peta jaringan jalan Kec. Jebres beserta titik asal dan fasilitas kesehatan."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = ox.plot_graph(
        G,
        bgcolor="#ffffff",
        edge_color="#b8c0cc",
        edge_linewidth=0.7,
        node_size=0,
        show=False,
        close=False,
    )

    if not facilities_df.empty:
        ax.scatter(
            facilities_df["longitude"],
            facilities_df["latitude"],
            c="#d62828",
            s=55,
            zorder=4,
            label="Fasilitas Kesehatan (Kurasi Jebres)",
            edgecolors="#ffffff",
            linewidths=0.6,
        )

    if representative_origins:
        ax.scatter(
            [o["longitude"] for o in representative_origins],
            [o["latitude"] for o in representative_origins],
            c="#005f73",
            marker="^",
            s=110,
            zorder=5,
            label="Titik Asal Pengujian (5 Lokasi)",
            edgecolors="#ffffff",
            linewidths=0.7,
        )
        for o in representative_origins:
            ax.annotate(
                o["name"].split(" (")[0],
                (o["longitude"], o["latitude"]),
                textcoords="offset points",
                xytext=(5, 5),
                fontsize=7,
                color="#003845",
                weight="bold",
                zorder=6,
            )
    else:
        ax.scatter(
            [origin_info["longitude"]],
            [origin_info["latitude"]],
            c="#005f73",
            marker="*",
            s=180,
            zorder=5,
            label="Titik Asal (Gerbang Utama UNS)",
            edgecolors="#ffffff",
            linewidths=0.7,
        )

    ax.set_title("Jaringan Jalan Kecamatan Jebres, Titik Asal & Fasilitas Kesehatan", fontsize=11)
    ax.legend(loc="lower left", fontsize=8, frameon=True)
    fig.text(0.99, 0.01, OSM_ATTRIBUTION, ha="right", va="bottom", fontsize=7, color="#555555")
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return output_path


def plot_dijkstra_routes(
    G: nx.MultiDiGraph,
    results_df: pd.DataFrame,
    routes: dict[int, list[Any]],
    output_dir: Path = OUTPUT_DIR,
    max_plots: int = 15,
) -> list[Path]:
    """Menyimpan peta rute Dijkstra untuk setiap fasilitas yang terjangkau."""
    output_dir.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []

    success_df = results_df[results_df["Status"] == "Berhasil"].head(max_plots)
    for row in success_df.itertuples(index=False):
        route = routes.get(int(row.No))
        if not route or len(route) < 2:
            continue

        fig, ax = ox.plot_graph_route(
            G,
            route,
            route_color="#e63946",
            route_linewidth=3.0,
            orig_dest_size=80,
            bgcolor="#ffffff",
            edge_color="#cbd5e1",
            edge_linewidth=0.6,
            node_size=0,
            show=False,
            close=False,
        )
        ax.set_title(
            f"Rute Dijkstra ke {row.Fasilitas}\nJarak Jaringan: {row.Jarak_meter:.1f} m",
            fontsize=10,
        )
        fig.text(
            0.99, 0.01, OSM_ATTRIBUTION, ha="right", va="bottom", fontsize=7, color="#555555"
        )
        out_file = output_dir / f"rute_dijkstra_{row.No}.png"
        fig.savefig(out_file, dpi=180, bbox_inches="tight")
        plt.close(fig)
        saved_paths.append(out_file)

    return saved_paths


def plot_scaling_charts(
    size_df: pd.DataFrame,
    query_df: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
) -> tuple[Path | None, Path | None]:
    """Membuat grafik perbandingan waktu komputasi berdasarkan ukuran graf dan jumlah query."""
    output_dir.mkdir(parents=True, exist_ok=True)
    size_chart_path: Path | None = None
    query_chart_path: Path | None = None

    if not size_df.empty:
        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        ax.plot(
            size_df["V_nodes"],
            size_df["dijkstra_mean_s"] * 1000.0,
            marker="o",
            linewidth=2,
            label="Dijkstra (total query)",
        )
        ax.plot(
            size_df["V_nodes"],
            size_df["floyd_total_mean_s"] * 1000.0,
            marker="s",
            linewidth=2,
            label="Floyd-Warshall (matriks + lookup)",
        )
        ax.set_xlabel("Jumlah Simpul Subgraf (V)")
        ax.set_ylabel("Waktu Komputasi Rata-rata (ms)")
        ax.set_title("Perbandingan Waktu Komputasi vs Ukuran Graf")
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend()
        size_chart_path = output_dir / "grafik_waktu_ukuran_graf.png"
        fig.savefig(size_chart_path, dpi=200, bbox_inches="tight")
        plt.close(fig)

    if not query_df.empty:
        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        ax.plot(
            query_df["jumlah_query"],
            query_df["dijkstra_mean_s"] * 1000.0,
            marker="o",
            linewidth=2,
            label="Dijkstra (total query)",
        )
        ax.plot(
            query_df["jumlah_query"],
            query_df["floyd_total_mean_s"] * 1000.0,
            marker="s",
            linewidth=2,
            label="Floyd-Warshall (matriks + lookup)",
        )
        ax.set_xlabel("Jumlah Pasangan Query")
        ax.set_ylabel("Waktu Komputasi Rata-rata (ms)")
        ax.set_title("Perbandingan Waktu Komputasi vs Jumlah Query")
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend()
        query_chart_path = output_dir / "grafik_waktu_jumlah_query.png"
        fig.savefig(query_chart_path, dpi=200, bbox_inches="tight")
        plt.close(fig)

    return size_chart_path, query_chart_path


def plot_nearest_routes_multi_origin(
    G: nx.MultiDiGraph,
    nearest_df: pd.DataFrame,
    routes_by_origin: dict[str, dict[int, list[Any]]],
    output_dir: Path = OUTPUT_DIR,
) -> list[Path]:
    """Menyimpan peta rute menuju fasilitas kesehatan terdekat dari setiap titik asal."""
    output_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for row in nearest_df.itertuples(index=False):
        origin_id = str(row.Asal_ID)
        fac_no = int(row.No_Fasilitas)
        route = routes_by_origin.get(origin_id, {}).get(fac_no)
        if not route or len(route) < 2:
            continue
        fig, ax = ox.plot_graph_route(
            G,
            route,
            route_color="#005f73",
            route_linewidth=3.2,
            orig_dest_size=90,
            bgcolor="#ffffff",
            edge_color="#cbd5e1",
            edge_linewidth=0.6,
            node_size=0,
            show=False,
            close=False,
        )
        ax.set_title(
            f"Rute Terdekat dari {row.Titik_Asal}\n"
            f"Tujuan: {row.Faskes_Terdekat} ({row.Jarak_Terpendek_m:.1f} m)",
            fontsize=10,
        )
        fig.text(0.99, 0.01, OSM_ATTRIBUTION, ha="right", va="bottom", fontsize=7, color="#555555")
        out_file = output_dir / f"rute_terdekat_{origin_id}.png"
        fig.savefig(out_file, dpi=180, bbox_inches="tight")
        plt.close(fig)
        saved.append(out_file)
    return saved


def plot_dijkstra_vs_fw_route_comparison(
    G: nx.MultiDiGraph,
    H: nx.DiGraph,
    facility_comp_df: pd.DataFrame,
    route_map: dict[str, dict[Any, list[Any]]],
    output_path: Path = OUTPUT_DIR / "perbandingan_rute_dijkstra_vs_fw.png",
) -> Path | None:
    """Membuat visualisasi berdampingan rute Dijkstra dan Floyd-Warshall ke faskes terdekat."""
    if facility_comp_df.empty:
        return None
    output_path.parent.mkdir(parents=True, exist_ok=True)
    row = facility_comp_df.iloc[0]
    target_node = int(row["Node_Tujuan"])
    d_route = route_map["dijkstra"].get(target_node, [])
    fw_route = route_map["floyd_warshall"].get(target_node, [])
    if len(d_route) < 2 or len(fw_route) < 2:
        return None

    G_sub = G.subgraph(list(H.nodes)).copy()
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    ox.plot_graph_route(
        G_sub,
        d_route,
        ax=axes[0],
        route_color="#2563eb",
        route_linewidth=3.2,
        orig_dest_size=80,
        bgcolor="#ffffff",
        edge_color="#cbd5e1",
        edge_linewidth=0.7,
        node_size=0,
        show=False,
        close=False,
    )
    axes[0].set_title(
        f"Dijkstra: {row['Fasilitas']}\nJarak: {row['Dijkstra_m']:.2f} m ({row['Segmen_Dijkstra']} segmen)",
        fontsize=9.5,
    )

    ox.plot_graph_route(
        G_sub,
        fw_route,
        ax=axes[1],
        route_color="#ea580c",
        route_linewidth=3.2,
        orig_dest_size=80,
        bgcolor="#ffffff",
        edge_color="#cbd5e1",
        edge_linewidth=0.7,
        node_size=0,
        show=False,
        close=False,
    )
    axes[1].set_title(
        f"Floyd-Warshall: {row['Fasilitas']}\nJarak: {row['Floyd_Warshall_m']:.2f} m ({row['Segmen_FW']} segmen)",
        fontsize=9.5,
    )

    fig.suptitle(
        f"Perbandingan Rute Dijkstra vs Floyd-Warshall (Subgraf {H.number_of_nodes()} Simpul)",
        fontsize=11,
        fontweight="bold",
    )
    fig.text(0.99, 0.01, OSM_ATTRIBUTION, ha="right", va="bottom", fontsize=7, color="#555555")
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return output_path
