"""Pengujian offline untuk modul algoritma Dijkstra dan Floyd-Warshall."""

import unittest

import networkx as nx
import pandas as pd

from src.algorithms import (
    benchmark_dijkstra_vs_floyd,
    compare_dijkstra_vs_fw_on_facilities,
    dijkstra_shortest_path,
    extract_connected_subgraph,
    floyd_warshall_all_pairs,
    generate_query_pairs,
    reconstruct_floyd_warshall_path,
    run_dijkstra_to_facilities,
    run_multi_origin_dijkstra,
    run_scaling_experiments,
    to_simple_digraph,
    verify_path_validity,
)


def build_sample_multidigraph(num_nodes: int = 12) -> nx.MultiDiGraph:
    """Membuat graf berarah berbobot sintetik menyerupai jaringan jalan dengan jalan satu arah."""
    G = nx.MultiDiGraph()
    for i in range(1, num_nodes + 1):
        G.add_node(i, x=110.85 + i * 0.001, y=-7.55 - i * 0.001)

    # Membentuk siklus berarah agar strongly connected + variasi jalan paralel
    for i in range(1, num_nodes):
        G.add_edge(i, i + 1, length=100.0 + i * 5)
        if i % 2 == 0:
            G.add_edge(i + 1, i, length=120.0 + i * 3)
    G.add_edge(num_nodes, 1, length=150.0)
    # Sisi paralel lebih panjang (harus diabaikan saat konversi ke DiGraph)
    G.add_edge(1, 2, length=999.0)
    # Simpul terisolasi untuk menguji kasus tidak terhubung
    G.add_node(999, x=110.90, y=-7.60)
    return G


class TestShortestPathAlgorithms(unittest.TestCase):
    def setUp(self) -> None:
        self.G = build_sample_multidigraph(12)

    def test_to_simple_digraph_keeps_minimum_parallel_edge(self) -> None:
        DG = to_simple_digraph(self.G)
        self.assertIsInstance(DG, nx.DiGraph)
        self.assertEqual(DG[1][2]["length"], 105.0)

    def test_dijkstra_to_facilities_handles_reachable_and_unreachable(self) -> None:
        facilities = pd.DataFrame(
            [
                {"name": "RS Dekat", "category": "amenity:hospital", "snapped_node": 2},
                {"name": "Klinik Jauh", "category": "amenity:clinic", "snapped_node": 4},
                {"name": "Klinik Terputus", "category": "amenity:clinic", "snapped_node": 999},
            ]
        )
        results_df, routes = run_dijkstra_to_facilities(
            self.G, origin_node=1, facilities_df=facilities
        )
        self.assertEqual(len(results_df), 3)

        row_rs = results_df[results_df["Fasilitas"] == "RS Dekat"].iloc[0]
        self.assertEqual(row_rs["Status"], "Berhasil")
        self.assertAlmostEqual(row_rs["Jarak_meter"], 105.0)
        self.assertEqual(routes[int(row_rs["No"])], [1, 2])

        row_disc = results_df[results_df["Fasilitas"] == "Klinik Terputus"].iloc[0]
        self.assertEqual(row_disc["Status"], "Tidak terhubung")
        self.assertTrue(pd.isna(row_disc["Jarak_meter"]))

    def test_extract_connected_subgraph_respects_max_nodes(self) -> None:
        with self.assertRaises(ValueError):
            extract_connected_subgraph(self.G, center_node=1, target_nodes=250)

        H = extract_connected_subgraph(self.G, center_node=1, target_nodes=6)
        self.assertEqual(H.number_of_nodes(), 6)
        self.assertNotIn(999, H.nodes)

    def test_dijkstra_and_floyd_warshall_distances_match(self) -> None:
        H = extract_connected_subgraph(self.G, center_node=1, target_nodes=10)
        pairs = generate_query_pairs(H, num_queries=15, seed=42)
        comp_df, summary = benchmark_dijkstra_vs_floyd(H, pairs, repeats=2)

        self.assertTrue(summary["jarak_konsisten"])
        self.assertLessEqual(summary["max_selisih_m"], 1e-6)
        self.assertEqual(len(comp_df), 15)

    def test_run_scaling_experiments_returns_expected_tables(self) -> None:
        size_df, query_df, comp_df = run_scaling_experiments(
            self.G,
            center_node=1,
            subgraph_sizes=[5, 8],
            query_counts=[4, 8],
            fixed_queries_for_size_test=6,
            fixed_size_for_query_test=8,
            repeats=2,
        )
        self.assertEqual(len(size_df), 2)
        self.assertEqual(len(query_df), 2)
        self.assertEqual(len(comp_df), 6)
        self.assertTrue(bool(size_df["jarak_konsisten"].all()))
        self.assertTrue(bool(query_df["jarak_konsisten"].all()))

    def test_explicit_dijkstra_and_fw_match_networkx_and_validate_paths(self) -> None:
        DG = to_simple_digraph(self.G)
        H = extract_connected_subgraph(DG, center_node=1, target_nodes=10)
        nodes, idx_map, dist_mat, next_hop = floyd_warshall_all_pairs(H)

        for s in list(H.nodes)[:5]:
            for t in list(H.nodes)[:5]:
                if not nx.has_path(H, s, t):
                    with self.assertRaises(nx.NetworkXNoPath):
                        dijkstra_shortest_path(H, s, t, weight="length")
                    self.assertEqual(dist_mat[idx_map[s]][idx_map[t]], float("inf"))
                    continue
                nx_dist, _ = nx.single_source_dijkstra(H, s, t, weight="length")
                d_dist, d_path = dijkstra_shortest_path(H, s, t, weight="length")
                fw_dist = float(dist_mat[idx_map[s]][idx_map[t]])
                fw_path = reconstruct_floyd_warshall_path(nodes, idx_map, next_hop, s, t)

                self.assertAlmostEqual(d_dist, nx_dist, places=6)
                self.assertAlmostEqual(fw_dist, nx_dist, places=6)
                self.assertTrue(verify_path_validity(H, d_path, d_dist))
                self.assertTrue(verify_path_validity(H, fw_path, fw_dist))

    def test_negative_weights_raise_value_error(self) -> None:
        G_neg = nx.DiGraph()
        G_neg.add_edge(1, 2, length=10.0)
        G_neg.add_edge(2, 3, length=-5.0)
        with self.assertRaises(ValueError):
            dijkstra_shortest_path(G_neg, 1, 3)
        with self.assertRaises(ValueError):
            floyd_warshall_all_pairs(G_neg)

    def test_multi_origin_and_facility_comparison(self) -> None:
        origins = [
            {"id": "o1", "name": "Asal 1", "snapped_node": 1},
            {"id": "o2", "name": "Asal 2", "snapped_node": 5},
        ]
        facilities = pd.DataFrame(
            [
                {"name": "RS A", "category": "amenity:hospital", "snapped_node": 3},
                {"name": "Klinik B", "category": "amenity:clinic", "snapped_node": 8},
            ]
        )
        all_df, nearest_df, _ = run_multi_origin_dijkstra(self.G, origins, facilities)
        self.assertEqual(len(all_df), 4)
        self.assertEqual(len(nearest_df), 2)

        comp_df, summary, _, _ = compare_dijkstra_vs_fw_on_facilities(
            self.G,
            origin_info={"name": "Asal 1", "snapped_node": 1},
            facilities_df=facilities,
            max_nodes=12,
            repeats=2,
        )
        self.assertEqual(len(comp_df), 2)
        self.assertTrue(summary["semua_rute_valid"])
        self.assertLessEqual(summary["max_selisih_m"], 1e-6)


if __name__ == "__main__":
    unittest.main()
