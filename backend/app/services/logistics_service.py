import math
import httpx
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from app.core.config import get_settings


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def _fetch_osrm_matrix_and_geometry(
    points: list[tuple[float, float]],
    osrm_base_url: str,
) -> tuple[list[list[float]], list[list[float]], list[list[float]]] | None:
    """Returns (distance_km_matrix, duration_min_matrix, polyline_coords) via OSRM, or None on network error."""
    coords_str = ";".join(f"{lng},{lat}" for lat, lng in points)
    table_url = f"{osrm_base_url.rstrip('/')}/table/v1/driving/{coords_str}?annotations=distance,duration"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(table_url)
            if resp.status_code != 200:
                return None
            data = resp.json()
            if data.get("code") != "Ok":
                return None
            distances_m = data["distances"]
            durations_s = data["durations"]
            dist_km = [[round((d or 0.0) / 1000.0, 2) for d in row] for row in distances_m]
            dur_min = [[round((t or 0.0) / 60.0, 1) for t in row] for row in durations_s]
            return dist_km, dur_min, []
    except Exception:
        return None


async def _fetch_osrm_route_geometry(
    ordered_points: list[tuple[float, float]],
    osrm_base_url: str,
) -> list[list[float]]:
    if len(ordered_points) < 2:
        return [[lat, lng] for lat, lng in ordered_points]
    coords_str = ";".join(f"{lng},{lat}" for lat, lng in ordered_points)
    url = f"{osrm_base_url.rstrip('/')}/route/v1/driving/{coords_str}?overview=full&geometries=geojson"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                routes = data.get("routes") or []
                if routes and routes[0].get("geometry", {}).get("coordinates"):
                    # GeoJSON uses [lng, lat], Leaflet uses [lat, lng]
                    return [[c[1], c[0]] for c in routes[0]["geometry"]["coordinates"]]
    except Exception:
        pass
    return [[lat, lng] for lat, lng in ordered_points]


async def _fetch_google_maps_matrix(
    points: list[tuple[float, float]],
    api_key: str,
) -> tuple[list[list[float]], list[list[float]]] | None:
    origins = "|".join(f"{lat},{lng}" for lat, lng in points)
    url = "https://maps.googleapis.com/maps/api/distancematrix/json"
    params = {"origins": origins, "destinations": origins, "key": api_key}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code != 200:
                return None
            data = resp.json()
            if data.get("status") != "OK":
                return None
            dist_km: list[list[float]] = []
            dur_min: list[list[float]] = []
            for row in data["rows"]:
                d_row, t_row = [], []
                for el in row["elements"]:
                    if el.get("status") == "OK":
                        d_row.append(round(el["distance"]["value"] / 1000.0, 2))
                        t_row.append(round(el["duration"]["value"] / 60.0, 1))
                    else:
                        d_row.append(9999.0)
                        t_row.append(9999.0)
                dist_km.append(d_row)
                dur_min.append(t_row)
            return dist_km, dur_min
    except Exception:
        return None


def _build_haversine_matrices(points: list[tuple[float, float]]) -> tuple[list[list[float]], list[list[float]]]:
    n = len(points)
    dist_km = [[0.0] * n for _ in range(n)]
    dur_min = [[0.0] * n for _ in range(n)]
    avg_speed_kmh = 48.0
    road_circuity_factor = 1.25
    for i in range(n):
        for j in range(n):
            if i != j:
                km = haversine_km(points[i][0], points[i][1], points[j][0], points[j][1]) * road_circuity_factor
                dist_km[i][j] = round(km, 2)
                dur_min[i][j] = round((km / avg_speed_kmh) * 60.0, 1)
    return dist_km, dur_min


def _solve_ortools_tsp(
    dist_matrix_km: list[list[float]],
    demands: list[int],
    vehicle_capacity: int,
    return_to_depot: bool,
) -> list[int]:
    n = len(dist_matrix_km)
    if n <= 2:
        return list(range(n)) + ([0] if return_to_depot and n > 1 else [])

    scaled_matrix = [[int(round(d * 100)) for d in row] for row in dist_matrix_km]
    manager = pywrapcp.RoutingIndexManager(n, 1, 0)
    routing = pywrapcp.RoutingModel(manager)

    def distance_callback(from_index, to_index):
        f_node = manager.IndexToNode(from_index)
        t_node = manager.IndexToNode(to_index)
        if not return_to_depot and t_node == 0:
            return 0
        return scaled_matrix[f_node][t_node]

    transit_idx = routing.RegisterTransitCallback(distance_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_idx)

    # Capacity constraint if total demand fits
    if sum(demands) <= vehicle_capacity:
        def demand_callback(from_index):
            return demands[manager.IndexToNode(from_index)]
        demand_idx = routing.RegisterUnaryTransitCallback(demand_callback)
        routing.AddDimensionWithVehicleCapacity(demand_idx, 0, [vehicle_capacity], True, "Capacity")

    search_params = pywrapcp.DefaultRoutingSearchParameters()
    search_params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_params.time_limit.seconds = 2

    solution = routing.SolveWithParameters(search_params)
    if not solution:
        return list(range(n)) + ([0] if return_to_depot else [])

    order_indices: list[int] = []
    index = routing.Start(0)
    while not routing.IsEnd(index):
        node = manager.IndexToNode(index)
        order_indices.append(node)
        index = solution.Value(routing.NextVar(index))
    if return_to_depot:
        order_indices.append(0)
    return order_indices


def _sequence_totals(seq: list[int], dist_km: list[list[float]], dur_min: list[list[float]]) -> tuple[float, float]:
    total_km = 0.0
    total_min = 0.0
    for a, b in zip(seq, seq[1:]):
        total_km += dist_km[a][b]
        total_min += dur_min[a][b]
    return round(total_km, 2), round(total_min, 1)


async def optimize_delivery_route(
    warehouse_node: dict,
    destinations: list[dict],
    vehicle_capacity: int = 500,
    max_stops: int | None = None,
    return_to_depot: bool = True,
) -> dict:
    settings = get_settings()
    stops = destinations[:max_stops] if max_stops else destinations
    nodes = [warehouse_node] + stops
    points = [(float(n["latitude"]), float(n["longitude"])) for n in nodes]
    demands = [0] + [int(n.get("demand_units", 0)) for n in stops]

    provider_used = "Haversine Geodesic Fallback (OSRM unreachable)"
    dist_km: list[list[float]] | None = None
    dur_min: list[list[float]] | None = None

    if settings.GOOGLE_MAPS_API_KEY:
        gm = await _fetch_google_maps_matrix(points, settings.GOOGLE_MAPS_API_KEY)
        if gm:
            dist_km, dur_min = gm
            provider_used = "Google Maps Distance Matrix + OR-Tools"

    if dist_km is None:
        osrm_res = await _fetch_osrm_matrix_and_geometry(points, settings.OSRM_BASE_URL)
        if osrm_res:
            dist_km, dur_min, _ = osrm_res
            provider_used = "OpenStreetMap + OSRM + OR-Tools"

    if dist_km is None or dur_min is None:
        dist_km, dur_min = _build_haversine_matrices(points)

    orig_indices = list(range(len(nodes))) + ([0] if return_to_depot else [])
    opt_indices = _solve_ortools_tsp(dist_km, demands, vehicle_capacity, return_to_depot)

    orig_km, orig_min = _sequence_totals(orig_indices, dist_km, dur_min)
    opt_km, opt_min = _sequence_totals(opt_indices, dist_km, dur_min)

    ordered_coords = [(float(nodes[i]["latitude"]), float(nodes[i]["longitude"])) for i in opt_indices]
    route_geometry = await _fetch_osrm_route_geometry(ordered_coords, settings.OSRM_BASE_URL)

    saved_km = round(max(0.0, orig_km - opt_km), 2)
    saved_pct = round((saved_km / orig_km) * 100, 1) if orig_km > 0 else 0.0

    def map_seq(indices: list[int]) -> list[dict]:
        seq = []
        cum_km = 0.0
        for step_idx, node_idx in enumerate(indices):
            if step_idx > 0:
                cum_km = round(cum_km + dist_km[indices[step_idx - 1]][node_idx], 2)
            node = nodes[node_idx]
            seq.append(
                {
                    "stop_number": step_idx,
                    "node_type": "WAREHOUSE" if node_idx == 0 else "DESTINATION",
                    "name": node["name"],
                    "address": node.get("address", ""),
                    "latitude": node["latitude"],
                    "longitude": node["longitude"],
                    "demand_units": node.get("demand_units", 0),
                    "cumulative_km": cum_km,
                }
            )
        return seq

    return {
        "routing_provider": provider_used,
        "original_sequence": map_seq(orig_indices),
        "optimized_sequence": map_seq(opt_indices),
        "original_distance_km": orig_km,
        "optimized_distance_km": opt_km,
        "original_duration_min": orig_min,
        "optimized_duration_min": opt_min,
        "distance_saved_km": saved_km,
        "distance_saved_pct": saved_pct,
        "route_geometry": route_geometry,
    }
