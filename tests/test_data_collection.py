"""Offline tests for OSM data collection fallbacks."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import networkx as nx
import pandas as pd

from src import data_collection


class TestDataCollectionFallbacks(unittest.TestCase):
    def test_road_download_uses_point_fallback_after_place_failures(self) -> None:
        graph = nx.MultiDiGraph()
        with tempfile.TemporaryDirectory() as temp_dir:
            graph_path = Path(temp_dir) / "roads.graphml"
            with (
                patch.object(data_collection, "DATA_DIR", Path(temp_dir)),
                patch.object(
                    data_collection.ox,
                    "graph_from_place",
                    side_effect=ValueError("No polygon returned"),
                ),
                patch.object(data_collection.ox, "graph_from_point", return_value=graph) as point_query,
                patch.object(data_collection.ox, "save_graphml"),
            ):
                result, used_query = data_collection.download_road_network(
                    place_queries=["Jebres"], graph_path=graph_path
                )

        self.assertIs(result, graph)
        self.assertIsNone(used_query)
        point_query.assert_called_once_with(
            center_point=data_collection.PLACE_FALLBACK_CENTER,
            dist=data_collection.PLACE_FALLBACK_DISTANCE_M,
            network_type=data_collection.NETWORK_TYPE,
            simplify=True,
        )

    def test_facilities_use_point_query_when_place_query_is_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            raw_path = Path(temp_dir) / "raw.csv"
            clean_path = Path(temp_dir) / "clean.csv"
            with patch.object(
                data_collection.ox, "features_from_point", return_value=pd.DataFrame()
            ) as point_query:
                result = data_collection.download_health_facilities(
                    nx.MultiDiGraph(),
                    place_query=None,
                    raw_path=raw_path,
                    clean_path=clean_path,
                )

        self.assertTrue(result.empty)
        point_query.assert_called_once_with(
            center_point=data_collection.PLACE_FALLBACK_CENTER,
            tags=data_collection.HEALTH_FACILITY_TAGS,
            dist=data_collection.PLACE_FALLBACK_DISTANCE_M,
        )


if __name__ == "__main__":
    unittest.main()