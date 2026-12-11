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
            s=45,
            zorder=4,
            label="Fasilitas Kesehatan (OSM)",
            edgecolors="#ffffff",
            linewidths=0.6,
        )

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

    ax.set_title("Jaringan Jalan Kecamatan Jebres & Sebaran Fasilitas Kesehatan", fontsize=11)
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
