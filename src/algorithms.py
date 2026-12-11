"""Implementasi eksplisit algoritma Dijkstra dan Floyd-Warshall serta skenario eksperimen."""

from __future__ import annotations

import heapq
import math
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


def _validate_nonnegative_weights(DG: nx.DiGraph, weight: str = "length") -> None:
    """Memastikan seluruh bobot sisi valid (bukan NaN dan nonnegatif)."""
    for u, v, data in DG.edges(data=True):
        w = float(data.get(weight, 0.0))
        if math.isnan(w) or w < 0.0:
            raise ValueError(
                f"Bobot sisi tidak valid pada ({u} -> {v}): {w}. "
                "Algoritma mensyaratkan bobot nonnegatif."
            )


def reconstruct_path(
    predecessors: dict[Any, Any | None],
    source: Any,
    target: Any,
) -> list[Any]:
    """Merekonstruksi jalur dari source ke target menggunakan kamus predecessor."""
    if target not in predecessors:
        return []
    path: list[Any] = []
    curr: Any | None = target
    while curr is not None:
        path.append(curr)
        if curr == source:
            break
        curr = predecessors.get(curr)
    path.reverse()
    if not path or path[0] != source:
        return []
    return path


def dijkstra_single_source(
    DG: nx.DiGraph,
    source: Any,
    target: Any | None = None,
    weight: str = "length",
    validate_weights: bool = True,
) -> tuple[dict[Any, float], dict[Any, Any | None]]:
    """Implementasi eksplisit algoritma Dijkstra (single-source shortest path) dengan binary heap."""
    if source not in DG:
        raise nx.NodeNotFound(f"Simpul asal {source} tidak ditemukan dalam graf.")
    if target is not None and target not in DG:
        raise nx.NodeNotFound(f"Simpul tujuan {target} tidak ditemukan dalam graf.")
    if validate_weights:
        _validate_nonnegative_weights(DG, weight=weight)

    distances: dict[Any, float] = {source: 0.0}
    predecessors: dict[Any, Any | None] = {source: None}
    heap: list[tuple[float, int, Any]] = [(0.0, 0, source)]
    counter = 1

    while heap:
        dist_u, _, u = heapq.heappop(heap)
        if dist_u > distances.get(u, float("inf")):
            continue
        if target is not None and u == target:
            break

        for v, edge_data in DG[u].items():
            w = float(edge_data.get(weight, 0.0))
            if w < 0.0 or math.isnan(w):
                raise ValueError(f"Bobot negatif/tidak valid pada sisi ({u} -> {v}): {w}")
            alt = dist_u + w
            if alt < distances.get(v, float("inf")):
                distances[v] = alt
                predecessors[v] = u
                heapq.heappush(heap, (alt, counter, v))
                counter += 1

    return distances, predecessors


def dijkstra_shortest_path(
    DG: nx.DiGraph,
    source: Any,
    target: Any,
    weight: str = "length",
    validate_weights: bool = True,
) -> tuple[float, list[Any]]:
    """Menghitung jarak dan lintasan terpendek dari source ke target menggunakan Dijkstra."""
    distances, predecessors = dijkstra_single_source(
        DG,
        source=source,
        target=target,
        weight=weight,
        validate_weights=validate_weights,
    )
    if target not in distances:
        raise nx.NetworkXNoPath(f"Tidak ada lintasan dari {source} ke {target}.")
    path = reconstruct_path(predecessors, source=source, target=target)
    return float(distances[target]), path


def floyd_warshall_all_pairs(
    DG: nx.DiGraph,
    weight: str = "length",
    validate_weights: bool = True,
) -> tuple[list[Any], dict[Any, int], list[list[float]], list[list[int | None]]]:
    """Implementasi eksplisit algoritma Floyd-Warshall (all-pairs shortest path)."""
    if validate_weights:
        _validate_nonnegative_weights(DG, weight=weight)

    nodes = list(DG.nodes)
    n = len(nodes)
    idx_map = {node: i for i, node in enumerate(nodes)}
    inf = float("inf")

    dist: list[list[float]] = [[inf] * n for _ in range(n)]
    next_hop: list[list[int | None]] = [[None] * n for _ in range(n)]

    for i in range(n):
        dist[i][i] = 0.0
        next_hop[i][i] = i

    for u, v, data in DG.edges(data=True):
        i = idx_map[u]
        j = idx_map[v]
        w = float(data.get(weight, 0.0))
        if w < dist[i][j]:
            dist[i][j] = w
            next_hop[i][j] = j

    for k in range(n):
        dist_k = dist[k]
        for i in range(n):
            d_ik = dist[i][k]
            if d_ik == inf:
                continue
            dist_i = dist[i]
            next_i = next_hop[i]
            next_ik = next_i[k]
            for j in range(n):
                d_kj = dist_k[j]
                if d_kj == inf:
                    continue
                alt = d_ik + d_kj
                if alt < dist_i[j]:
                    dist_i[j] = alt
                    next_i[j] = next_ik

    return nodes, idx_map, dist, next_hop


def reconstruct_floyd_warshall_path(
    nodes: list[Any],
    idx_map: dict[Any, int],
    next_hop: list[list[int | None]],
    source: Any,
    target: Any,
) -> list[Any]:
    """Merekonstruksi lintasan terpendek dari matriks next_hop Floyd-Warshall."""
    if source not in idx_map or target not in idx_map:
        return []
    u = idx_map[source]
    v = idx_map[target]
    if next_hop[u][v] is None:
        return []

    path = [nodes[u]]
    while u != v:
        nxt = next_hop[u][v]
        if nxt is None:
            return []
        u = nxt
        path.append(nodes[u])
    return path


def compute_path_distance(
    DG: nx.DiGraph,
    path: list[Any],
    weight: str = "length",
) -> float:
    """Menghitung total bobot sisi sepanjang lintasan pada graf."""
    if not path:
        return float("inf")
    if len(path) == 1:
        return 0.0 if path[0] in DG else float("inf")

    total = 0.0
    for u, v in zip(path[:-1], path[1:]):
        if not DG.has_edge(u, v):
            raise ValueError(f"Sisi tidak ditemukan pada lintasan: ({u} -> {v})")
        total += float(DG[u][v].get(weight, 0.0))
    return total


def verify_path_validity(
    DG: nx.DiGraph,
    path: list[Any],
    expected_distance: float,
    weight: str = "length",
) -> bool:
    """Memvalidasi keterhubungan lintasan dan kesesuaian total bobot terhadap jarak hasil."""
    if not path:
        return False
    try:
        actual = compute_path_distance(DG, path, weight=weight)
    except ValueError:
        return False
    return bool(math.isclose(actual, expected_distance, rel_tol=DISTANCE_RTOL, abs_tol=DISTANCE_ATOL))


def run_dijkstra_to_facilities(
    G: nx.MultiDiGraph | nx.DiGraph,
    origin_node: Any,
    facilities_df: pd.DataFrame,
    weight: str = "length",
) -> tuple[pd.DataFrame, dict[int, list[Any]]]:
    """Menjalankan Dijkstra (Eksperimen A) dari satu titik asal ke setiap fasilitas kesehatan."""
    DG = to_simple_digraph(G, weight=weight)
    _validate_nonnegative_weights(DG, weight=weight)
    records: list[dict[str, Any]] = []
    routes: dict[int, list[Any]] = {}

    for idx, row in facilities_df.iterrows():
        facility_name = str(row.get("name", f"Fasilitas {idx + 1}"))
        category = str(row.get("category", "unknown"))
        target_raw = row.get("snapped_node")
        row_id = int(idx) + 1

        if pd.isna(target_raw):
            records.append(
                {
                    "No": row_id,
                    "Fasilitas": facility_name,
                    "Kategori": category,
                    "Node_Tujuan": None,
                    "Jarak_meter": np.nan,
                    "Waktu_detik": np.nan,
                    "Jumlah_Segmen": 0,
                    "Validasi_Rute": False,
                    "Status": "Node tidak valid",
                }
            )
            continue

        target_node = int(target_raw) if isinstance(target_raw, (int, float)) else target_raw
        t0 = time.perf_counter()
        try:
            distance, route = dijkstra_shortest_path(
                DG, source=origin_node, target=target_node, weight=weight, validate_weights=False
            )
            elapsed = time.perf_counter() - t0
            is_valid = verify_path_validity(DG, route, distance, weight=weight)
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
                    "Validasi_Rute": is_valid,
                    "Status": "Berhasil",
                }
            )
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            elapsed = time.perf_counter() - t0
            records.append(
                {
                    "No": row_id,
                    "Fasilitas": facility_name,
                    "Kategori": category,
                    "Node_Tujuan": target_node,
                    "Jarak_meter": np.nan,
                    "Waktu_detik": elapsed,
                    "Jumlah_Segmen": 0,
                    "Validasi_Rute": False,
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


def run_multi_origin_dijkstra(
    G: nx.MultiDiGraph | nx.DiGraph,
    origins: list[dict[str, Any]],
    facilities_df: pd.DataFrame,
    weight: str = "length",
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, dict[int, list[Any]]]]:
    """Menjalankan Dijkstra dari beberapa titik asal representatif dan menentukan faskes terdekat."""
    all_frames: list[pd.DataFrame] = []
    nearest_records: list[dict[str, Any]] = []
    routes_by_origin: dict[str, dict[int, list[Any]]] = {}

    for origin in origins:
        origin_id = str(origin.get("id", origin["name"]))
        origin_name = str(origin["name"])
        origin_node = int(origin["snapped_node"])

        res_df, routes = run_dijkstra_to_facilities(
            G, origin_node=origin_node, facilities_df=facilities_df, weight=weight
        )
        routes_by_origin[origin_id] = routes

        if not res_df.empty:
            df_with_origin = res_df.copy()
            df_with_origin.insert(0, "Asal_ID", origin_id)
            df_with_origin.insert(1, "Titik_Asal", origin_name)
            df_with_origin.insert(2, "Node_Asal", origin_node)
            all_frames.append(df_with_origin)

            success = res_df[res_df["Status"] == "Berhasil"]
            if not success.empty:
                best = success.iloc[0]
                nearest_records.append(
                    {
                        "Asal_ID": origin_id,
                        "Titik_Asal": origin_name,
                        "Node_Asal": origin_node,
                        "Faskes_Terdekat": best["Fasilitas"],
                        "Kategori": best["Kategori"],
                        "Node_Tujuan": best["Node_Tujuan"],
                        "Jarak_Terpendek_m": best["Jarak_meter"],
                        "Jumlah_Segmen": best["Jumlah_Segmen"],
                        "Waktu_Dijkstra_s": best["Waktu_detik"],
                        "No_Fasilitas": int(best["No"]),
                    }
                )

    combined_df = pd.concat(all_frames, ignore_index=True) if all_frames else pd.DataFrame()
    nearest_df = pd.DataFrame(nearest_records)
    return combined_df, nearest_df, routes_by_origin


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


def extract_corridor_subgraph(
    G: nx.MultiDiGraph | nx.DiGraph,
    origin_node: Any,
    facilities_df: pd.DataFrame,
    max_nodes: int = 160,
    weight: str = "length",
) -> tuple[nx.DiGraph, pd.DataFrame]:
    """Membentuk subgraf koridor terhubung (<= max_nodes) yang memuat titik asal dan faskes terdekat."""
    if max_nodes > MAX_FLOYD_NODES:
        raise ValueError(f"max_nodes ({max_nodes}) melebihi MAX_FLOYD_NODES={MAX_FLOYD_NODES}.")

    DG = to_simple_digraph(G, weight=weight)
    _validate_nonnegative_weights(DG, weight=weight)
    distances, predecessors = dijkstra_single_source(
        DG, source=origin_node, weight=weight, validate_weights=False
    )

    candidates: list[tuple[float, pd.Series, list[Any]]] = []
    for _, row in facilities_df.iterrows():
        raw_node = row.get("snapped_node")
        if pd.isna(raw_node):
            continue
        target_node = int(raw_node) if isinstance(raw_node, (int, float)) else raw_node
        if target_node in distances and target_node != origin_node:
            path = reconstruct_path(predecessors, origin_node, target_node)
            if path:
                candidates.append((float(distances[target_node]), row, path))

    candidates.sort(key=lambda item: item[0])

    selected_nodes: set[Any] = {origin_node}
    included_rows: list[pd.Series] = []
    for _, row, path in candidates:
        union_nodes = selected_nodes | set(path)
        if len(union_nodes) <= max_nodes:
            selected_nodes = union_nodes
            included_rows.append(row)

    # Ekspansi ringan dengan tetangga terdekat agar subgraf realistis tanpa melebihi max_nodes
    undirected = DG.to_undirected()
    queue = list(selected_nodes)
    while queue and len(selected_nodes) < max_nodes:
        curr = queue.pop(0)
        for nbr in sorted(undirected.neighbors(curr), key=str):
            if nbr not in selected_nodes:
                selected_nodes.add(nbr)
                queue.append(nbr)
                if len(selected_nodes) >= max_nodes:
                    break

    H = DG.subgraph(selected_nodes).copy()
    included_df = pd.DataFrame(included_rows).reset_index(drop=True)
    return H, included_df


def compare_dijkstra_vs_fw_on_facilities(
    G: nx.MultiDiGraph | nx.DiGraph,
    origin_info: dict[str, Any],
    facilities_df: pd.DataFrame,
    max_nodes: int = 160,
    repeats: int = BENCHMARK_REPEATS,
    weight: str = "length",
) -> tuple[pd.DataFrame, dict[str, Any], nx.DiGraph, dict[str, dict[Any, list[Any]]]]:
    """Membandingkan Dijkstra dan Floyd-Warshall secara langsung pada subgraf faskes yang identik."""
    origin_node = int(origin_info["snapped_node"])
    H, included_df = extract_corridor_subgraph(
        G,
        origin_node=origin_node,
        facilities_df=facilities_df,
        max_nodes=max_nodes,
        weight=weight,
    )
    if included_df.empty:
        raise ValueError("Tidak ada fasilitas kesehatan yang dapat dimuat dalam subgraf uji.")

    _validate_nonnegative_weights(H, weight=weight)
    target_pairs: list[tuple[str, str, int]] = [
        (str(r["name"]), str(r.get("category", "unknown")), int(r["snapped_node"]))
        for _, r in included_df.iterrows()
    ]

    dijkstra_times: list[float] = []
    dijkstra_results: dict[int, tuple[float, list[Any]]] = {}
    for run_idx in range(repeats):
        t0 = time.perf_counter()
        run_res: dict[int, tuple[float, list[Any]]] = {}
        for _, _, target_node in target_pairs:
            dist, path = dijkstra_shortest_path(
                H, source=origin_node, target=target_node, weight=weight, validate_weights=False
            )
            run_res[target_node] = (dist, path)
        dijkstra_times.append(time.perf_counter() - t0)
        if run_idx == 0:
            dijkstra_results = run_res

    fw_matrix_times: list[float] = []
    fw_total_times: list[float] = []
    fw_results: dict[int, tuple[float, list[Any]]] = {}
    for run_idx in range(repeats):
        t0 = time.perf_counter()
        nodes, idx_map, dist_mat, next_hop = floyd_warshall_all_pairs(
            H, weight=weight, validate_weights=False
        )
        t_matrix = time.perf_counter() - t0
        run_res = {}
        for _, _, target_node in target_pairs:
            d_val = float(dist_mat[idx_map[origin_node]][idx_map[target_node]])
            path = reconstruct_floyd_warshall_path(nodes, idx_map, next_hop, origin_node, target_node)
            run_res[target_node] = (d_val, path)
        t_total = time.perf_counter() - t0
        fw_matrix_times.append(t_matrix)
        fw_total_times.append(t_total)
        if run_idx == 0:
            fw_results = run_res

    records: list[dict[str, Any]] = []
    route_map: dict[str, dict[Any, list[Any]]] = {"dijkstra": {}, "floyd_warshall": {}}
    for fac_name, category, target_node in target_pairs:
        d_dist, d_path = dijkstra_results[target_node]
        fw_dist, fw_path = fw_results[target_node]
        route_map["dijkstra"][target_node] = d_path
        route_map["floyd_warshall"][target_node] = fw_path
        records.append(
            {
                "Titik_Asal": origin_info["name"],
                "Fasilitas": fac_name,
                "Kategori": category,
                "Node_Tujuan": target_node,
                "Dijkstra_m": round(d_dist, 4),
                "Floyd_Warshall_m": round(fw_dist, 4),
                "Selisih_m": abs(d_dist - fw_dist),
                "Segmen_Dijkstra": max(0, len(d_path) - 1),
                "Segmen_FW": max(0, len(fw_path) - 1),
                "Valid_Dijkstra": verify_path_validity(H, d_path, d_dist, weight=weight),
                "Valid_FW": verify_path_validity(H, fw_path, fw_dist, weight=weight),
            }
        )

    comp_df = pd.DataFrame(records).sort_values("Dijkstra_m").reset_index(drop=True)
    summary = {
        "V_nodes": int(H.number_of_nodes()),
        "E_edges": int(H.number_of_edges()),
        "jumlah_faskes_uji": len(target_pairs),
        "pengulangan": repeats,
        "dijkstra_mean_s": statistics.mean(dijkstra_times),
        "floyd_matrix_mean_s": statistics.mean(fw_matrix_times),
        "floyd_total_mean_s": statistics.mean(fw_total_times),
        "max_selisih_m": float(comp_df["Selisih_m"].max()),
        "semua_rute_valid": bool(comp_df["Valid_Dijkstra"].all() and comp_df["Valid_FW"].all()),
    }
    return comp_df, summary, H, route_map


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
        lengths, _ = dijkstra_single_source(H, src, weight=weight, validate_weights=False)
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
    """Membandingkan hasil jarak, validitas rute, dan waktu komputasi Dijkstra vs Floyd-Warshall."""
    if H.number_of_nodes() > MAX_FLOYD_NODES:
        raise ValueError(
            f"Jumlah simpul ({H.number_of_nodes()}) melebihi batas {MAX_FLOYD_NODES}."
        )
    if not pairs:
        raise ValueError("Daftar pasangan query tidak boleh kosong.")

    _validate_nonnegative_weights(H, weight=weight)

    dijkstra_times: list[float] = []
    dijkstra_dist: list[float] = []
    dijkstra_valid: list[bool] = []
    for run_idx in range(repeats):
        t0 = time.perf_counter()
        dists: list[float] = []
        paths: list[list[Any]] = []
        for s, t in pairs:
            d_val, p_val = dijkstra_shortest_path(
                H, source=s, target=t, weight=weight, validate_weights=False
            )
            dists.append(d_val)
            paths.append(p_val)
        dijkstra_times.append(time.perf_counter() - t0)
        if run_idx == 0:
            dijkstra_dist = dists
            dijkstra_valid = [verify_path_validity(H, p, d, weight=weight) for p, d in zip(paths, dists)]

    floyd_matrix_times: list[float] = []
    floyd_total_times: list[float] = []
    floyd_dist: list[float] = []
    floyd_valid: list[bool] = []
    for run_idx in range(repeats):
        t0 = time.perf_counter()
        nodes, idx_map, dist_mat, next_hop = floyd_warshall_all_pairs(
            H, weight=weight, validate_weights=False
        )
        t_matrix = time.perf_counter() - t0
        dists = []
        paths = []
        for s, t in pairs:
            d_val = float(dist_mat[idx_map[s]][idx_map[t]])
            p_val = reconstruct_floyd_warshall_path(nodes, idx_map, next_hop, s, t)
            dists.append(d_val)
            paths.append(p_val)
        t_total = time.perf_counter() - t0
        floyd_matrix_times.append(t_matrix)
        floyd_total_times.append(t_total)
        if run_idx == 0:
            floyd_dist = dists
            floyd_valid = [verify_path_validity(H, p, d, weight=weight) for p, d in zip(paths, dists)]

    comparison_df = pd.DataFrame(
        {
            "Asal": [s for s, _ in pairs],
            "Tujuan": [t for _, t in pairs],
            "Dijkstra_m": dijkstra_dist,
            "Floyd_Warshall_m": floyd_dist,
            "Valid_Dijkstra": dijkstra_valid,
            "Valid_FW": floyd_valid,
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
        "semua_rute_valid": bool(all(dijkstra_valid) and all(floyd_valid)),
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
