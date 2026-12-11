"""Modul pengunduhan, pembersihan, dan pemetaan data OpenStreetMap untuk Kec. Jebres."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import networkx as nx
import osmnx as ox
import pandas as pd

from src.config import (
    DATA_DIR,
    FACILITIES_PATH,
    FACILITIES_RAW_PATH,
    FALLBACK_CENTER_COORDS,
    FALLBACK_RADIUS_M,
    GRAPH_PATH,
    HEALTH_FACILITY_TAGS,
    METADATA_PATH,
    NETWORK_TYPE,
    ORIGIN_FALLBACK_COORDS,
    ORIGIN_NAME,
    PLACE_QUERIES,
    REPRESENTATIVE_ORIGINS,
)


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Menghitung jarak garis lurus (Haversine) dalam meter antara dua koordinat."""
    radius_m = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius_m * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _ensure_numeric_length(G: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """Memastikan seluruh sisi memiliki atribut length bertipe float nonnegatif."""
    for _, _, _, data in G.edges(keys=True, data=True):
        length = data.get("length", 0.0)
        try:
            data["length"] = max(0.0, float(length))
        except (TypeError, ValueError):
            data["length"] = 0.0
    return G


def download_road_network(
    place_queries: list[str] | None = None,
    network_type: str = NETWORK_TYPE,
    graph_path: Path = GRAPH_PATH,
) -> tuple[nx.MultiDiGraph, str]:
    """Mengunduh jaringan jalan dari OSM dan menyimpannya ke format GraphML."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    queries = place_queries or PLACE_QUERIES
    last_error: Exception | None = None

    for query in queries:
        try:
            G = ox.graph_from_place(query, network_type=network_type, simplify=True)
            G = _ensure_numeric_length(G)
            ox.save_graphml(G, graph_path)
            return G, query
        except Exception as exc:  # pragma: no cover - bergantung jaringan/OSM
            last_error = exc

    try:
        G = ox.graph_from_point(
            FALLBACK_CENTER_COORDS,
            dist=FALLBACK_RADIUS_M,
            network_type=network_type,
            simplify=True,
        )
        G = _ensure_numeric_length(G)
        ox.save_graphml(G, graph_path)
        fallback_label = (
            f"point:{FALLBACK_CENTER_COORDS[0]},{FALLBACK_CENTER_COORDS[1]};"
            f"dist={FALLBACK_RADIUS_M}m"
        )
        return G, fallback_label
    except Exception as exc:  # pragma: no cover - bergantung jaringan/OSM
        raise RuntimeError(
            f"Gagal mengunduh jaringan jalan untuk query {queries} maupun fallback radius."
        ) from (last_error or exc)


def load_road_network(graph_path: Path = GRAPH_PATH) -> nx.MultiDiGraph:
    """Memuat graf jaringan jalan dari berkas GraphML lokal."""
    if not graph_path.exists():
        raise FileNotFoundError(
            f"Berkas graf belum ditemukan di {graph_path}. Jalankan pengunduhan data terlebih dahulu."
        )
    G = ox.load_graphml(graph_path)
    return _ensure_numeric_length(G)


def resolve_origin(
    G: nx.MultiDiGraph,
    origin_name: str = ORIGIN_NAME,
    fallback_coords: tuple[float, float] = ORIGIN_FALLBACK_COORDS,
) -> dict[str, Any]:
    """Menentukan koordinat dan node jalan terdekat untuk titik asal (Gerbang Utama UNS)."""
    source = "osm_geocode"
    try:
        lat, lon = ox.geocode(origin_name)
    except Exception:  # pragma: no cover - bergantung layanan geocoder
        lat, lon = fallback_coords
        source = "fallback_coordinates"

    node_id = int(ox.distance.nearest_nodes(G, X=lon, Y=lat))
    node_data = G.nodes[node_id]
    snap_dist = haversine_meters(lat, lon, float(node_data["y"]), float(node_data["x"]))

    return {
        "name": origin_name,
        "source": source,
        "latitude": float(lat),
        "longitude": float(lon),
        "snapped_node": node_id,
        "snap_distance_m": round(snap_dist, 2),
    }


def resolve_representative_origins(
    G: nx.MultiDiGraph,
    origins_config: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Memetakan beberapa titik asal representatif di Kec. Jebres ke node graf terdekat."""
    configs = origins_config or REPRESENTATIVE_ORIGINS
    resolved: list[dict[str, Any]] = []
    for item in configs:
        lat, lon = item["coords"]
        node_id = int(ox.distance.nearest_nodes(G, X=lon, Y=lat))
        node_data = G.nodes[node_id]
        snap_dist = haversine_meters(lat, lon, float(node_data["y"]), float(node_data["x"]))
        resolved.append(
            {
                "id": item["id"],
                "name": item["name"],
                "source": "osm_verified_coords",
                "latitude": float(lat),
                "longitude": float(lon),
                "snapped_node": node_id,
                "snap_distance_m": round(snap_dist, 2),
            }
        )
    return resolved


def _extract_category(row: pd.Series) -> str:
    """Mengambil label kategori fasilitas dari kolom amenity atau healthcare."""
    for col in ("amenity", "healthcare"):
        val = row.get(col)
        if pd.notna(val) and str(val).strip():
            return f"{col}:{str(val).strip()}"
    return "unknown"


def download_health_facilities(
    G: nx.MultiDiGraph,
    place_query: str,
    tags: dict[str, list[str]] | None = None,
    raw_path: Path = FACILITIES_RAW_PATH,
    clean_path: Path = FACILITIES_PATH,
) -> pd.DataFrame:
    """Mengunduh fasilitas kesehatan OSM, mengekstrak koordinat, dan memetakan node terdekat."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    active_tags = tags or HEALTH_FACILITY_TAGS

    if place_query.startswith("point:"):
        gdf = ox.features_from_point(
            FALLBACK_CENTER_COORDS, tags=active_tags, dist=FALLBACK_RADIUS_M
        )
    else:
        gdf = ox.features_from_place(place_query, tags=active_tags)
    if gdf.empty:
        empty_df = pd.DataFrame(
            columns=[
                "osm_id",
                "name",
                "category",
                "latitude",
                "longitude",
                "snapped_node",
                "snap_distance_m",
                "verified",
            ]
        )
        empty_df.to_csv(raw_path, index=False)
        empty_df.to_csv(clean_path, index=False)
        return empty_df

    gdf = gdf[gdf.geometry.notna()].copy()
    points = gdf.geometry.representative_point()
    gdf["latitude"] = points.y.astype(float)
    gdf["longitude"] = points.x.astype(float)
    gdf["osm_id"] = [str(idx) for idx in gdf.index]
    gdf["category"] = gdf.apply(_extract_category, axis=1)

    if "name" not in gdf.columns:
        gdf["name"] = ""

    raw_cols = ["osm_id", "name", "category", "latitude", "longitude"]
    raw_df = pd.DataFrame(gdf[raw_cols]).reset_index(drop=True)
    raw_df.to_csv(raw_path, index=False)

    clean_df = raw_df[raw_df["name"].notna()].copy()
    clean_df["name"] = clean_df["name"].astype(str).str.strip()
    clean_df = clean_df[clean_df["name"] != ""]
    clean_df = clean_df.drop_duplicates(subset=["name"]).reset_index(drop=True)

    if not clean_df.empty:
        snapped_nodes = ox.distance.nearest_nodes(
            G,
            X=clean_df["longitude"].tolist(),
            Y=clean_df["latitude"].tolist(),
        )
        clean_df["snapped_node"] = [int(n) for n in snapped_nodes]
        clean_df["snap_distance_m"] = [
            round(
                haversine_meters(
                    float(row.latitude),
                    float(row.longitude),
                    float(G.nodes[int(row.snapped_node)]["y"]),
                    float(G.nodes[int(row.snapped_node)]["x"]),
                ),
                2,
            )
            for row in clean_df.itertuples(index=False)
        ]
    else:
        clean_df["snapped_node"] = pd.Series(dtype="int64")
        clean_df["snap_distance_m"] = pd.Series(dtype="float64")

    clean_df["verified"] = False
    clean_df.to_csv(clean_path, index=False)
    return clean_df


def load_health_facilities(
    G: nx.MultiDiGraph | None = None,
    clean_path: Path = FACILITIES_PATH,
) -> pd.DataFrame:
    """Memuat daftar fasilitas kesehatan dari CSV lokal dan menyegarkan snapping bila perlu."""
    if not clean_path.exists():
        raise FileNotFoundError(
            f"Berkas fasilitas kesehatan belum ditemukan di {clean_path}."
        )
    df = pd.read_csv(clean_path)
    if G is not None and not df.empty:
        # Hitung ulang snapped_node jika pengguna menambahkan baris baru secara manual
        needs_snap = "snapped_node" not in df.columns or df["snapped_node"].isna().any()
        if needs_snap:
            snapped = ox.distance.nearest_nodes(
                G, X=df["longitude"].tolist(), Y=df["latitude"].tolist()
            )
            df["snapped_node"] = [int(n) for n in snapped]
            df["snap_distance_m"] = [
                round(
                    haversine_meters(
                        float(r.latitude),
                        float(r.longitude),
                        float(G.nodes[int(r.snapped_node)]["y"]),
                        float(G.nodes[int(r.snapped_node)]["x"]),
                    ),
                    2,
                )
                for r in df.itertuples(index=False)
            ]
    return df


def save_metadata(
    G: nx.MultiDiGraph,
    place_query: str,
    origin_info: dict[str, Any],
    facilities_raw_count: int,
    facilities_clean_count: int,
    metadata_path: Path = METADATA_PATH,
) -> dict[str, Any]:
    """Menyimpan metadata pengambilan data OSM untuk transparansi dan pelaporan."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    metadata = {
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "place_query": place_query,
        "network_type": NETWORK_TYPE,
        "tags": HEALTH_FACILITY_TAGS,
        "graph_nodes": int(G.number_of_nodes()),
        "graph_edges": int(G.number_of_edges()),
        "facilities_raw_count": int(facilities_raw_count),
        "facilities_clean_count": int(facilities_clean_count),
        "origin": origin_info,
        "attribution": "© OpenStreetMap contributors (ODbL)",
    }
    metadata_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


def collect_and_save_all() -> tuple[nx.MultiDiGraph, pd.DataFrame, dict[str, Any]]:
    """Menjalankan alur lengkap pengunduhan data OSM dan penyimpanan ke folder data/."""
    G, used_query = download_road_network()
    origin_info = resolve_origin(G)
    facilities_df = download_health_facilities(G, used_query)
    raw_count = len(pd.read_csv(FACILITIES_RAW_PATH)) if FACILITIES_RAW_PATH.exists() else 0
    metadata = save_metadata(
        G=G,
        place_query=used_query,
        origin_info=origin_info,
        facilities_raw_count=raw_count,
        facilities_clean_count=len(facilities_df),
    )
    return G, facilities_df, metadata
