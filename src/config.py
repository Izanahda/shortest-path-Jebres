"""Konfigurasi terpusat untuk pengambilan data OSM dan parameter eksperimen."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

GRAPH_PATH = DATA_DIR / "road_network.graphml"
FACILITIES_RAW_PATH = DATA_DIR / "fasilitas_kesehatan_raw.csv"
FACILITIES_PATH = DATA_DIR / "fasilitas_kesehatan.csv"
METADATA_PATH = DATA_DIR / "metadata_osm.json"

# Query wilayah utama dan cadangan jika geocoder Nominatim gagal mengenali nama utama
PLACE_QUERIES = [
    "Kecamatan Jebres, Kota Surakarta, Jawa Tengah, Indonesia",
    "Jebres, Kota Surakarta, Jawa Tengah, Indonesia",
    "Jebres, Surakarta, Central Java, Indonesia",
]

NETWORK_TYPE = "drive"

# Fallback berbasis koordinat + radius jika geocoder tidak memiliki poligon batas kecamatan
FALLBACK_CENTER_COORDS = (-7.5580, 110.8480)  # Area tengah Kecamatan Jebres, Surakarta
FALLBACK_RADIUS_M = 3000

# Titik asal: Gerbang Utama UNS beserta koordinat cadangan (area Gerbang Utama UNS, Kentingan)
ORIGIN_NAME = "Gerbang Utama Universitas Sebelas Maret, Surakarta"
ORIGIN_FALLBACK_COORDS = (-7.5580, 110.8560)  # (lat, lon)

# Tag OpenStreetMap untuk kandidat fasilitas kesehatan
HEALTH_FACILITY_TAGS = {
    "amenity": ["hospital", "clinic"],
    "healthcare": ["hospital", "clinic", "centre"],
}

# Parameter Eksperimen B (perbandingan Dijkstra vs Floyd-Warshall)
SUBGRAPH_TARGET_SIZES = [50, 100, 150]
MAX_FLOYD_NODES = 200
DEFAULT_QUERY_COUNTS = [10, 50, 100, 250]
BENCHMARK_REPEATS = 5
RANDOM_SEED = 42
DISTANCE_RTOL = 1e-7
DISTANCE_ATOL = 1e-6
