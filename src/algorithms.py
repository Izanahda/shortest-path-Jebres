"""Implementasi algoritma Dijkstra dan Floyd-Warshall serta skenario eksperimen."""

from __future__ import annotations

import random
import statistics
import time
from typing import Any

import networkx as nx
import numpy as np
import pandas as pd

from src.config import (
    BENCHMARK_REPEATS,
    DEFAULT_QUERY_COUNTS,
    DISTANCE_ATOL,
    DISTANCE_RTOL,
    MAX_FLOYD_NODES,
    RANDOM_SEED,
    SUBGRAPH_TARGET_SIZES,
)


def to_simple_digraph(
    G: nx.MultiDiGraph | nx.DiGraph, weight: str = "length"
) -> nx.DiGraph:
    """Mengonversi graf menjadi DiGraph sederhana dengan bobot sisi minimum antar pasangan simpul."""
    if isinstance(G, nx.DiGraph) and not isinstance(G, nx.MultiDiGraph):
        return G.copy()

    DG = nx.DiGraph(**G.graph)
    for node, data in G.nodes(data=True):
        DG.add_node(node, **data)

    for u, v, data in G.edges(data=True):
        w = float(data.get(weight, 0.0))
        if DG.has_edge(u, v):
            if w < float(DG[u][v].get(weight, float("inf"))):
                DG[u][v].update(data)
                DG[u][v][weight] = w
        else:
            edge_attrs = dict(data)
            edge_attrs[weight] = w
            DG.add_edge(u, v, **edge_attrs)
    return DG


def run_dijkstra_to_facilities(
    G: nx.MultiDiGraph | nx.DiGraph,
    origin_node: Any,
    facilities_df: pd.DataFrame,
    weight: str = "length",
) -> tuple[pd.DataFrame, dict[int, list[Any]]]:
    """Menjalankan Dijkstra (Eksperimen A) dari titik asal ke setiap fasilitas kesehatan."""
    DG = to_simple_digraph(G, weight=weight)
    records: list[dict[str, Any]] = []
    routes: dict[int, list[Any]] = {}

    for idx, row in facilities_df.iterrows():
        facility_name = str(row.get("name", f"Fasilitas {idx + 1}"))
        category = str(row.get("category", "unknown"))
        target_raw = row.get("snapped_node")

        if pd.isna(target_raw):
            records.append(
                {
                    "No": idx + 1,
                    "Fasilitas": facility_name,
                    "Kategori": category,
                    "Node_Tujuan": None,
                    "Jarak_meter": np.nan,
                    "Waktu_detik": np.nan,
                    "Jumlah_Segmen": 0,
                    "Status": "Node tidak valid",
                }
            )
            continue

        target_node = int(target_raw) if isinstance(target_raw, (int, float)) else target_raw
        t0 = time.perf_counter()
        try:
            distance, route = nx.single_source_dijkstra(
                DG, source=origin_node, target=target_node, weight=weight
            )
            elapsed = time.perf_counter() - t0
            row_id = int(idx) + 1
            routes[row_id] = route
            records.append(
                {
                    "No": row_id,
                    "Fasilitas": facility_name,
                    "Kategori": category,
                    "Node_Tujuan": target_node,
                    "Jarak_meter": round(float(distance), 2),
                    "Waktu_detik": elapsed,
                    "Jumlah_Segmen": max(0, len(route) - 1),
                    "Status": "Berhasil",
                }
            )
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            elapsed = time.perf_counter() - t0
            records.append(
                {
                    "No": int(idx) + 1,
                    "Fasilitas": facility_name,
                    "Kategori": category,
                    "Node_Tujuan": target_node,
                    "Jarak_meter": np.nan,
                    "Waktu_detik": elapsed,
                    "Jumlah_Segmen": 0,
                    "Status": "Tidak terhubung",
                }
            )

    results_df = pd.DataFrame(records)
    if not results_df.empty:
        results_df = results_df.sort_values(
            by=["Status", "Jarak_meter"],
            ascending=[True, True],
            na_position="last",
        ).reset_index(drop=True)
    return results_df, routes


def extract_connected_subgraph(
    G: nx.MultiDiGraph | nx.DiGraph,
    center_node: Any = None,
    target_nodes: int = 50,
    max_nodes: int = MAX_FLOYD_NODES,
    weight: str = "length",
) -> nx.DiGraph:
    """Mengambil subgraf berarah terhubung dengan ukuran terbatas secara deterministik."""
    if target_nodes > max_nodes:
        raise ValueError(
            f"Ukuran subgraf ({target_nodes}) melebihi batas MAX_FLOYD_NODES={max_nodes}."
        )
    if target_nodes < 2:
        raise ValueError("target_nodes minimal 2 simpul.")

    DG = to_simple_digraph(G, weight=weight)
    sccs = list(nx.strongly_connected_components(DG))
    if not sccs:
        raise ValueError("Graf kosong; tidak dapat membentuk subgraf.")

    largest_scc = max(sccs, key=len)
    if len(largest_scc) >= 2:
        base_graph = DG.subgraph(largest_scc).copy()
    else:
        largest_wcc = max(nx.weakly_connected_components(DG), key=len)
        base_graph = DG.subgraph(largest_wcc).copy()

    start_node = (
        center_node
        if center_node is not None and center_node in base_graph
        else next(iter(base_graph.nodes))
    )

    undirected = base_graph.to_undirected()
    selected: list[Any] = [start_node]
    visited = {start_node}
    queue = [start_node]

    while queue and len(selected) < target_nodes:
        current = queue.pop(0)
        for neighbor in sorted(undirected.neighbors(current), key=str):
            if neighbor not in visited:
                visited.add(neighbor)
                selected.append(neighbor)
                queue.append(neighbor)
                if len(selected) >= target_nodes:
                    break

    return base_graph.subgraph(selected).copy()


def generate_query_pairs(
    H: nx.DiGraph,
    num_queries: int,
    seed: int = RANDOM_SEED,
    weight: str = "length",
) -> list[tuple[Any, Any]]:
    """Menghasilkan daftar pasangan (asal, tujuan) yang terhubung pada subgraf H."""
    nodes = list(H.nodes)
    reachable_pairs: list[tuple[Any, Any]] = []

    for src in nodes:
        lengths = nx.single_source_dijkstra_path_length(H, src, weight=weight)
        for dst in lengths:
            if dst != src:
                reachable_pairs.append((src, dst))

    if not reachable_pairs:
        raise ValueError("Tidak ada pasangan simpul yang terhubung pada subgraf H.")

    rng = random.Random(seed)
    if num_queries <= len(reachable_pairs):
        return rng.sample(reachable_pairs, num_queries)
    return [rng.choice(reachable_pairs) for _ in range(num_queries)]


def benchmark_dijkstra_vs_floyd(
    H: nx.DiGraph,
    pairs: list[tuple[Any, Any]],
    repeats: int = BENCHMARK_REPEATS,
    weight: str = "length",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Membandingkan hasil jarak dan waktu komputasi Dijkstra vs Floyd-Warshall."""
    if H.number_of_nodes() > MAX_FLOYD_NODES:
        raise ValueError(
            f"Jumlah simpul ({H.number_of_nodes()}) melebihi batas {MAX_FLOYD_NODES}."
        )
    if not pairs:
        raise ValueError("Daftar pasangan query tidak boleh kosong.")

    nodes = list(H.nodes)
    idx_map = {node: i for i, node in enumerate(nodes)}

    dijkstra_times: list[float] = []
    dijkstra_dist: list[float] = []
    for run_idx in range(repeats):
        t0 = time.perf_counter()
        dists = [
            float(nx.shortest_path_length(H, s, t, weight=weight, method="dijkstra"))
            for s, t in pairs
        ]
        dijkstra_times.append(time.perf_counter() - t0)
        if run_idx == 0:
            dijkstra_dist = dists

    floyd_matrix_times: list[float] = []
    floyd_total_times: list[float] = []
    floyd_dist: list[float] = []
    for run_idx in range(repeats):
        t0 = time.perf_counter()
        fw = np.asarray(nx.floyd_warshall_numpy(H, nodelist=nodes, weight=weight))
        t_matrix = time.perf_counter() - t0
        dists = [float(fw[idx_map[s], idx_map[t]]) for s, t in pairs]
        t_total = time.perf_counter() - t0
        floyd_matrix_times.append(t_matrix)
        floyd_total_times.append(t_total)
        if run_idx == 0:
            floyd_dist = dists

    comparison_df = pd.DataFrame(
        {
            "Asal": [s for s, _ in pairs],
            "Tujuan": [t for _, t in pairs],
            "Dijkstra_m": dijkstra_dist,
            "Floyd_Warshall_m": floyd_dist,
        }
    )
    comparison_df["Selisih_m"] = (
        comparison_df["Dijkstra_m"] - comparison_df["Floyd_Warshall_m"]
    ).abs()

    is_consistent = bool(
        np.allclose(dijkstra_dist, floyd_dist, rtol=DISTANCE_RTOL, atol=DISTANCE_ATOL)
    )

    summary = {
        "V_nodes": int(H.number_of_nodes()),
        "E_edges": int(H.number_of_edges()),
        "jumlah_query": len(pairs),
        "pengulangan": repeats,
        "dijkstra_mean_s": statistics.mean(dijkstra_times),
        "dijkstra_median_s": statistics.median(dijkstra_times),
        "floyd_matrix_mean_s": statistics.mean(floyd_matrix_times),
        "floyd_total_mean_s": statistics.mean(floyd_total_times),
        "floyd_total_median_s": statistics.median(floyd_total_times),
        "max_selisih_m": float(comparison_df["Selisih_m"].max()),
        "jarak_konsisten": is_consistent,
    }
    return comparison_df, summary


def run_scaling_experiments(
    G: nx.MultiDiGraph | nx.DiGraph,
    center_node: Any = None,
    subgraph_sizes: list[int] | None = None,
    query_counts: list[int] | None = None,
    fixed_queries_for_size_test: int = 50,
    fixed_size_for_query_test: int = 100,
    repeats: int = BENCHMARK_REPEATS,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Menjalankan Eksperimen B untuk variasi ukuran graf dan variasi jumlah query."""
    sizes = subgraph_sizes or SUBGRAPH_TARGET_SIZES
    q_counts = query_counts or DEFAULT_QUERY_COUNTS

    size_summaries: list[dict[str, Any]] = []
    representative_comparison = pd.DataFrame()

    for size in sizes:
        H = extract_connected_subgraph(
            G, center_node=center_node, target_nodes=size
        )
        pairs = generate_query_pairs(H, num_queries=fixed_queries_for_size_test)
        comp_df, summary = benchmark_dijkstra_vs_floyd(H, pairs, repeats=repeats)
        size_summaries.append(summary)
        if representative_comparison.empty or size == fixed_size_for_query_test:
            representative_comparison = comp_df

    H_fixed = extract_connected_subgraph(
        G, center_node=center_node, target_nodes=fixed_size_for_query_test
    )
    query_summaries: list[dict[str, Any]] = []
    for n_q in q_counts:
        pairs = generate_query_pairs(H_fixed, num_queries=n_q)
        _, summary = benchmark_dijkstra_vs_floyd(H_fixed, pairs, repeats=repeats)
        query_summaries.append(summary)

    return (
        pd.DataFrame(size_summaries),
        pd.DataFrame(query_summaries),
        representative_comparison,
    )
