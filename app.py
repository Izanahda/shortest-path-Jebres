"""Aplikasi web interaktif Streamlit untuk demo Dijkstra & Floyd-Warshall di Kec. Jebres."""

from __future__ import annotations

import json
import time
from typing import Any

import matplotlib.pyplot as plt
import networkx as nx
import osmnx as ox
import pandas as pd
import streamlit as st

from src.algorithms import (
    dijkstra_shortest_path,
    extract_connected_subgraph,
    floyd_warshall_all_pairs,
    reconstruct_floyd_warshall_path,
    to_simple_digraph,
)
from src.config import METADATA_PATH, OUTPUT_DIR, SUBGRAPH_TARGET_SIZES
from src.data_collection import load_health_facilities, load_road_network, resolve_origin

st.set_page_config(
    page_title="Shortest Path Jebres — Dijkstra vs Floyd-Warshall",
    page_icon="🗺️",
    layout="wide",
)


@st.cache_resource(show_spinner="Memuat jaringan jalan Kecamatan Jebres...")
def load_app_data() -> tuple[nx.MultiDiGraph, nx.DiGraph, pd.DataFrame, dict[str, Any]]:
    G = load_road_network()
    DG = to_simple_digraph(G, weight="length")
    facilities_df = load_health_facilities(G)
    if METADATA_PATH.exists():
        metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
        origin_info = metadata["origin"]
    else:
        origin_info = resolve_origin(G)
        metadata = {"origin": origin_info}
    return G, DG, facilities_df, metadata


@st.cache_resource(show_spinner="Membentuk subgraf terhubung...")
def get_cached_subgraph(_DG: nx.DiGraph, center_node: Any, size: int) -> nx.DiGraph:
    return extract_connected_subgraph(_DG, center_node=center_node, target_nodes=size)


def plot_single_route(
    G: nx.MultiDiGraph,
    route: list[Any],
    title: str,
    route_color: str = "#e63946",
) -> plt.Figure:
    fig, ax = ox.plot_graph_route(
        G,
        route,
        route_color=route_color,
        route_linewidth=3.2,
        orig_dest_size=90,
        bgcolor="#ffffff",
        edge_color="#cbd5e1",
        edge_linewidth=0.6,
        node_size=0,
        show=False,
        close=False,
    )
    ax.set_title(title, fontsize=11)
    fig.text(
        0.99,
        0.01,
        "© OpenStreetMap contributors (ODbL)",
        ha="right",
        va="bottom",
        fontsize=8,
        color="#555555",
    )
    return fig


def build_node_labels(
    H: nx.DiGraph,
    origin_node: Any,
    facilities_df: pd.DataFrame,
) -> dict[Any, str]:
    """Membuat label simpul yang mudah dibaca (lokasi UNS, fasilitas, atau nama jalan)."""
    facility_map: dict[int, str] = {}
    for row in facilities_df.itertuples(index=False):
        if pd.notna(row.snapped_node):
            facility_map.setdefault(int(row.snapped_node), str(row.name))

    labels: dict[Any, str] = {}
    for node_id in H.nodes:
        nid = int(node_id) if isinstance(node_id, (int, float)) else node_id
        if nid == origin_node:
            labels[node_id] = f"⭐ Gerbang Utama UNS (Node {node_id})"
            continue
        if isinstance(nid, int) and nid in facility_map:
            labels[node_id] = f"🏥 {facility_map[nid]} (Node {node_id})"
            continue

        street_names: list[str] = []
        for _, _, data in list(H.out_edges(node_id, data=True)) + list(
            H.in_edges(node_id, data=True)
        ):
            raw_name = data.get("name")
            if isinstance(raw_name, list):
                for item in raw_name:
                    if item and str(item) not in street_names:
                        street_names.append(str(item))
            elif raw_name and str(raw_name) not in street_names:
                street_names.append(str(raw_name))
            if len(street_names) >= 2:
                break

        if street_names:
            labels[node_id] = f"📍 {' / '.join(street_names[:2])} (Node {node_id})"
        else:
            ndata = H.nodes[node_id]
            labels[node_id] = (
                f"📍 Jalan Lokal ({ndata.get('y', 0):.5f}, {ndata.get('x', 0):.5f})"
            )
    return labels


def main() -> None:
    st.title("🗺️ Analisis Jalur Terpendek Kecamatan Jebres, Surakarta")
    st.caption(
        "Demo interaktif perbandingan algoritma **Dijkstra** dan **Floyd-Warshall** "
        "berdasarkan panjang ruas jalan dalam meter (`© OpenStreetMap contributors, ODbL`)."
    )

    try:
        G, DG, facilities_df, metadata = load_app_data()
    except FileNotFoundError as exc:
        st.error(
            f"Data belum ditemukan: {exc}\n\n"
            "Jalankan `python run_all.py` terlebih dahulu untuk mengunduh peta OSM."
        )
        return

    origin_info = metadata["origin"]
    origin_node = int(origin_info["snapped_node"])

    with st.sidebar:
        st.header("ℹ️ Info Dataset")
        st.metric("Simpul (V)", f"{G.number_of_nodes():,}")
        st.metric("Sisi Berarah (E)", f"{G.number_of_edges():,}")
        st.metric("Fasilitas Kesehatan", f"{len(facilities_df)}")
        st.caption(
            f"**Titik Asal Default:** {origin_info.get('name', 'Gerbang Utama UNS')}\n\n"
            f"**Query Wilayah:** `{metadata.get('place_query', '-')}`"
        )
        st.warning(
            "Bobot graf adalah **panjang jalan (meter)**, bukan waktu tempuh atau kondisi lalu lintas."
        )

    tab1, tab2, tab3 = st.tabs(
        [
            "🏥 Rute ke Fasilitas Kesehatan (Dijkstra)",
            "⚖️ Bandingkan Dijkstra vs Floyd-Warshall",
            "📊 Ringkasan Hasil Eksperimen",
        ]
    )

    with tab1:
        st.subheader("Cari Rute Terpendek Menuju Fasilitas Kesehatan")
        st.write(
            "Menggunakan **Algoritma Dijkstra** pada jaringan jalan penuh Kecamatan Jebres "
            f"({G.number_of_nodes():,} simpul)."
        )

        if facilities_df.empty:
            st.warning("Daftar fasilitas kesehatan kosong.")
        else:
            col_in1, col_in2 = st.columns(2)
            with col_in1:
                origin_options = ["Gerbang Utama UNS (Default)"] + [
                    f"Dari Fasilitas: {row.name}"
                    for row in facilities_df.itertuples(index=False)
                ]
                selected_origin_label = st.selectbox("Titik Asal", origin_options)
                if selected_origin_label == "Gerbang Utama UNS (Default)":
                    src_node = origin_node
                else:
                    fac_name = selected_origin_label.replace("Dari Fasilitas: ", "", 1)
                    src_node = int(
                        facilities_df.loc[
                            facilities_df["name"] == fac_name, "snapped_node"
                        ].iloc[0]
                    )

            with col_in2:
                target_name = st.selectbox(
                    "Fasilitas Kesehatan Tujuan",
                    facilities_df["name"].tolist(),
                )
                target_row = facilities_df.loc[facilities_df["name"] == target_name].iloc[0]
                dst_node = int(target_row["snapped_node"])

            if st.button("Hitung Rute Dijkstra", type="primary"):
                if src_node == dst_node:
                    st.info("Titik asal dan tujuan berada pada simpul jaringan yang sama (0 meter).")
                else:
                    t0 = time.perf_counter()
                    try:
                        distance_m, route = dijkstra_shortest_path(
                            DG, source=src_node, target=dst_node, weight="length"
                        )
                        elapsed = time.perf_counter() - t0

                        m1, m2, m3 = st.columns(3)
                        m1.metric("Jarak Jaringan", f"{distance_m:,.2f} m")
                        m2.metric("Jumlah Segmen Jalan", f"{max(0, len(route) - 1)} segmen")
                        m3.metric("Waktu Komputasi", f"{elapsed:.6f} detik")

                        fig = plot_single_route(
                            G,
                            route,
                            title=f"Rute Dijkstra: {selected_origin_label} → {target_name} ({distance_m:,.1f} m)",
                        )
                        st.pyplot(fig, use_container_width=True)
                        plt.close(fig)
                    except (nx.NetworkXNoPath, nx.NodeNotFound):
                        st.error(
                            "Tidak ada lintasan berarah dari titik asal ke tujuan tersebut "
                            "(terhalang aturan satu arah atau komponen graf terputus)."
                        )

    with tab2:
        st.subheader("Perbandingan Langsung: Dijkstra vs Floyd-Warshall")
        st.write(
            "Pilih dua titik pada **subgraf berarah terhubung** di sekitar Gerbang Utama UNS. "
            "Kedua algoritma akan menghitung jarak terpendek untuk pasangan titik yang sama."
        )

        subgraph_size = st.select_slider(
            "Ukuran Subgraf Uji (Jumlah Simpul V)",
            options=SUBGRAPH_TARGET_SIZES,
            value=SUBGRAPH_TARGET_SIZES[1] if len(SUBGRAPH_TARGET_SIZES) > 1 else SUBGRAPH_TARGET_SIZES[0],
        )
        H = get_cached_subgraph(DG, origin_node, subgraph_size)
        node_labels = build_node_labels(H, origin_node, facilities_df)

        def _sort_key(n: Any) -> tuple[int, str]:
            lbl = node_labels[n]
            if lbl.startswith("⭐"):
                return (0, lbl)
            if lbl.startswith("🏥"):
                return (1, lbl)
            if "Jalan Lokal" not in lbl:
                return (2, lbl)
            return (3, lbl)

        h_nodes = sorted(H.nodes, key=_sort_key)

        c1, c2 = st.columns(2)
        with c1:
            src_sub = st.selectbox(
                "Simpul Asal (Start)",
                options=h_nodes,
                index=0,
                format_func=lambda n: node_labels[n],
            )
        with c2:
            default_dst_idx = min(len(h_nodes) - 1, 10)
            dst_sub = st.selectbox(
                "Simpul Tujuan (Goal)",
                options=h_nodes,
                index=default_dst_idx,
                format_func=lambda n: node_labels[n],
            )

        if st.button("Jalankan & Bandingkan Kedua Algoritma", type="primary"):
            if src_sub == dst_sub:
                st.info("Pilih simpul asal dan tujuan yang berbeda.")
            else:
                # 1. Dijkstra
                t0 = time.perf_counter()
                try:
                    d_dist, d_route = dijkstra_shortest_path(
                        H, source=src_sub, target=dst_sub, weight="length"
                    )
                    d_time = time.perf_counter() - t0
                    d_ok = True
                except nx.NetworkXNoPath:
                    d_time = time.perf_counter() - t0
                    d_dist, d_route, d_ok = float("inf"), [], False

                # 2. Floyd-Warshall (hitung matriks semua pasangan lalu ambil hasil)
                t0 = time.perf_counter()
                fw_nodes, fw_idx, fw_dist_mat, fw_next = floyd_warshall_all_pairs(
                    H, weight="length"
                )
                fw_matrix_time = time.perf_counter() - t0

                t_lookup0 = time.perf_counter()
                fw_dist = float(fw_dist_mat[fw_idx[src_sub]][fw_idx[dst_sub]])
                if fw_dist < float("inf"):
                    fw_route = reconstruct_floyd_warshall_path(
                        fw_nodes, fw_idx, fw_next, src_sub, dst_sub
                    )
                    fw_ok = True
                else:
                    fw_route = []
                    fw_ok = False
                fw_total_time = fw_matrix_time + (time.perf_counter() - t_lookup0)

                if d_ok and fw_ok:
                    diff_m = abs(float(d_dist) - float(fw_dist))
                    st.success(
                        f"Kedua algoritma menemukan lintasan! Selisih jarak: **{diff_m:.2e} meter** "
                        f"(konsisten)."
                    )

                col_d, col_fw = st.columns(2)
                with col_d:
                    st.markdown("### 🔹 Algoritma Dijkstra")
                    if d_ok:
                        st.metric("Jarak Terpendek", f"{d_dist:,.2f} m")
                        st.metric("Waktu Eksekusi (1 Query)", f"{d_time:.6f} detik")
                        st.write(f"**Jumlah Simpul Dilalui:** {len(d_route)} simpul")
                        st.code(" -> ".join(str(n) for n in d_route))
                    else:
                        st.error("Tidak terhubung (Unreachable)")

                with col_fw:
                    st.markdown("### 🔸 Algoritma Floyd-Warshall")
                    if fw_ok:
                        st.metric("Jarak Terpendek", f"{fw_dist:,.2f} m")
                        st.metric(
                            "Waktu Total (Matriks + Lookup)",
                            f"{fw_total_time:.6f} detik",
                            help=f"Waktu bentuk matriks semua pasangan: {fw_matrix_time:.6f} detik",
                        )
                        st.write(f"**Jumlah Simpul Dilalui:** {len(fw_route)} simpul")
                        st.code(" -> ".join(str(n) for n in fw_route))
                    else:
                        st.error("Tidak terhubung (Unreachable)")

                if d_ok or fw_ok:
                    st.markdown("### Visualisasi Rute pada Subgraf")
                    G_sub = G.subgraph(h_nodes).copy()
                    p_col1, p_col2 = st.columns(2)
                    if d_ok:
                        with p_col1:
                            fig_d = plot_single_route(
                                G_sub,
                                d_route,
                                title=f"Rute Dijkstra ({d_dist:,.1f} m)",
                                route_color="#2563eb",
                            )
                            st.pyplot(fig_d, use_container_width=True)
                            plt.close(fig_d)
                    if fw_ok:
                        with p_col2:
                            fig_fw = plot_single_route(
                                G_sub,
                                fw_route,
                                title=f"Rute Floyd-Warshall ({fw_dist:,.1f} m)",
                                route_color="#ea580c",
                            )
                            st.pyplot(fig_fw, use_container_width=True)
                            plt.close(fig_fw)

    with tab3:
        st.subheader("Ringkasan Hasil Eksperimen Tersimpan")
        dijkstra_csv = OUTPUT_DIR / "hasil_dijkstra.csv"
        scale_csv = OUTPUT_DIR / "ringkasan_skala_graf.csv"
        query_csv = OUTPUT_DIR / "ringkasan_jumlah_query.csv"

        if dijkstra_csv.exists():
            st.markdown("**1. Hasil Eksperimen A (Dijkstra ke Fasilitas Kesehatan)**")
            st.dataframe(pd.read_csv(dijkstra_csv), use_container_width=True)
        if scale_csv.exists():
            st.markdown("**2. Variasi Ukuran Subgraf (Eksperimen B)**")
            st.dataframe(pd.read_csv(scale_csv), use_container_width=True)
        if query_csv.exists():
            st.markdown("**3. Variasi Jumlah Query (Eksperimen B)**")
            st.dataframe(pd.read_csv(query_csv), use_container_width=True)

        img1 = OUTPUT_DIR / "grafik_waktu_ukuran_graf.png"
        img2 = OUTPUT_DIR / "grafik_waktu_jumlah_query.png"
        if img1.exists() or img2.exists():
            g_col1, g_col2 = st.columns(2)
            if img1.exists():
                g_col1.image(str(img1), caption="Pengaruh Ukuran Graf terhadap Waktu Komputasi")
            if img2.exists():
                g_col2.image(str(img2), caption="Pengaruh Jumlah Query terhadap Waktu Komputasi")


if __name__ == "__main__":
    main()
