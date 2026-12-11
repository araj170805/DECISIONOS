"use client";

import React, { useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MapPin, Navigation, Plus, Route, Truck } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, EmptyState, Skeleton } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";

const LogisticsMap = dynamic(
  () => import("@/components/LogisticsMap").then((m) => m.LogisticsMap),
  { ssr: false, loading: () => <Skeleton className="h-[420px] w-full" /> }
);

interface Warehouse {
  id: string;
  name: string;
  code: string;
  address: string;
  city: string;
  latitude: number | null;
  longitude: number | null;
}

interface OrderStop {
  id: string;
  order_number: string;
  customer_name: string;
  status: string;
  delivery_address: string;
  latitude: number | null;
  longitude: number | null;
  total_amount: number;
}

interface RoutePlan {
  id: string;
  name: string;
  warehouse_name: string;
  routing_provider: string;
  original_sequence: { stop_number: number; node_type: string; name: string; latitude: number; longitude: number; cumulative_km: number }[];
  optimized_sequence: { stop_number: number; node_type: string; name: string; latitude: number; longitude: number; cumulative_km: number }[];
  original_distance_km: number;
  optimized_distance_km: number;
  original_duration_min: number;
  optimized_duration_min: number;
  distance_saved_km: number;
  distance_saved_pct: number;
  route_geometry: [number, number][];
  status: string;
}

export default function LogisticsPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery<{
    warehouses: Warehouse[];
    suppliers: { id: string; name: string; city: string; latitude: number | null; longitude: number | null }[];
    orders: OrderStop[];
    saved_routes: RoutePlan[];
  }>({
    queryKey: ["logistics-overview"],
    queryFn: () => apiFetch("/api/logistics/overview"),
  });

  const [selectedWhId, setSelectedWhId] = useState<string>("");
  const [selectedOrderIds, setSelectedOrderIds] = useState<string[]>([]);
  const [customStops, setCustomStops] = useState<
    { name: string; address: string; latitude: number; longitude: number; demand_units: number }[]
  >([]);
  const [customName, setCustomName] = useState("");
  const [customLat, setCustomLat] = useState("");
  const [customLng, setCustomLng] = useState("");
  const [routeName, setRouteName] = useState("Bay Area Optimized Dispatch");
  const [vehicleCapacity, setVehicleCapacity] = useState("500");
  const [returnToDepot, setReturnToDepot] = useState(true);
  const [activePlan, setActivePlan] = useState<RoutePlan | null>(null);

  const activeWh = useMemo(() => {
    if (!data?.warehouses.length) return null;
    return data.warehouses.find((w) => w.id === selectedWhId) || data.warehouses[0];
  }, [data, selectedWhId]);

  const selectedDestinations = useMemo(() => {
    const fromOrders = (data?.orders || [])
      .filter((o) => selectedOrderIds.includes(o.id) && o.latitude !== null && o.longitude !== null)
      .map((o) => ({
        name: `${o.customer_name} (${o.order_number})`,
        address: o.delivery_address,
        latitude: o.latitude as number,
        longitude: o.longitude as number,
        demand_units: 15,
        order_id: o.id,
      }));
    return [...fromOrders, ...customStops];
  }, [data, selectedOrderIds, customStops]);

  const optimizeMutation = useMutation({
    mutationFn: () =>
      apiFetch<RoutePlan>("/api/logistics/optimize", {
        method: "POST",
        body: JSON.stringify({
          warehouse_id: activeWh?.id,
          name: routeName,
          destinations: selectedDestinations,
          vehicle_capacity: Number(vehicleCapacity) || 500,
          return_to_depot: returnToDepot,
          save_plan: true,
        }),
      }),
    onSuccess: (plan) => {
      setActivePlan(plan);
      queryClient.invalidateQueries({ queryKey: ["logistics-overview"] });
      toast({
        title: "Route Optimized & Saved",
        description: `Reduced distance by ${plan.distance_saved_km} km (${plan.distance_saved_pct}%).`,
        type: "success",
      });
    },
    onError: (err: Error) => {
      toast({ title: "Route Optimization Failed", description: err.message, type: "error" });
    },
  });

  const toggleOrder = (id: string) => {
    setSelectedOrderIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const addCustomStop = () => {
    const lat = parseFloat(customLat);
    const lng = parseFloat(customLng);
    if (!customName.trim() || Number.isNaN(lat) || Number.isNaN(lng)) {
      toast({ title: "Invalid destination coordinates", description: "Provide valid name, latitude, and longitude.", type: "error" });
      return;
    }
    setCustomStops((prev) => [
      ...prev,
      { name: customName.trim(), address: `${lat.toFixed(4)}, ${lng.toFixed(4)}`, latitude: lat, longitude: lng, demand_units: 10 },
    ]);
    setCustomName("");
    setCustomLat("");
    setCustomLng("");
  };

  const mapPoints = useMemo(() => {
    const pts: { name: string; latitude: number; longitude: number; kind: "warehouse" | "supplier" | "destination"; subtitle?: string }[] = [];
    if (activeWh && activeWh.latitude !== null && activeWh.longitude !== null) {
      pts.push({
        name: activeWh.name,
        latitude: activeWh.latitude,
        longitude: activeWh.longitude,
        kind: "warehouse",
        subtitle: "Origin Warehouse",
      });
    }
    if (activePlan) {
      activePlan.optimized_sequence
        .filter((s) => s.node_type === "DESTINATION")
        .forEach((s) => {
          pts.push({
            name: s.name,
            latitude: s.latitude,
            longitude: s.longitude,
            kind: "destination",
            subtitle: `Cumulative: ${s.cumulative_km} km`,
          });
        });
    } else {
      selectedDestinations.forEach((d) => {
        pts.push({
          name: d.name,
          latitude: d.latitude,
          longitude: d.longitude,
          kind: "destination",
          subtitle: d.address,
        });
      });
    }
    return pts;
  }, [activeWh, activePlan, selectedDestinations]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-[#172033]">Logistics Optimization</h1>
            <p className="text-xs text-[#64748B] mt-1">
              Google OR-Tools vehicle routing solver + OpenStreetMap / OSRM & Google Maps distance matrix
            </p>
          </div>
          {activePlan && <Badge variant="indigo">{activePlan.routing_provider}</Badge>}
        </div>

        {isLoading ? (
          <Skeleton className="h-96 w-full" />
        ) : !data || data.warehouses.length === 0 ? (
          <EmptyState
            icon={<Truck className="h-5 w-5" />}
            title="No warehouses configured"
            description="Load the demo dataset or create a warehouse with valid coordinates to optimize delivery routes."
          />
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Left Configuration Panel */}
            <Card className="lg:col-span-4 p-5 space-y-4">
              <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
                <Route className="h-4 w-4 text-[#4F46E5]" />
                Route Planner Configuration
              </h2>

              <div className="space-y-3 text-xs">
                <div>
                  <label className="font-semibold block mb-1">Route Plan Name</label>
                  <input
                    value={routeName}
                    onChange={(e) => setRouteName(e.target.value)}
                    className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                  />
                </div>

                <div>
                  <label className="font-semibold block mb-1">Origin Warehouse</label>
                  <select
                    value={activeWh?.id || ""}
                    onChange={(e) => setSelectedWhId(e.target.value)}
                    className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                  >
                    {data.warehouses.map((w) => (
                      <option key={w.id} value={w.id}>
                        {w.name} ({w.city})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="font-semibold block mb-1">Vehicle Capacity</label>
                    <input
                      type="number"
                      value={vehicleCapacity}
                      onChange={(e) => setVehicleCapacity(e.target.value)}
                      className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                    />
                  </div>
                  <label className="flex items-center gap-2 pt-5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={returnToDepot}
                      onChange={(e) => setReturnToDepot(e.target.checked)}
                    />
                    <span>Return to Depot</span>
                  </label>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-semibold text-[#172033]">
                    Select Delivery Orders ({selectedOrderIds.length})
                  </span>
                  <button
                    onClick={() =>
                      setSelectedOrderIds(
                        data.orders
                          .filter((o) => o.latitude !== null && o.longitude !== null)
                          .slice(0, 5)
                          .map((o) => o.id)
                      )
                    }
                    className="text-[11px] font-medium text-[#4F46E5] hover:underline"
                  >
                    Select Top 5
                  </button>
                </div>
                <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                  {data.orders.map((o) => (
                    <label
                      key={o.id}
                      className="flex items-start gap-2 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-2.5 text-xs cursor-pointer hover:border-[#C7D2FE]"
                    >
                      <input
                        type="checkbox"
                        checked={selectedOrderIds.includes(o.id)}
                        onChange={() => toggleOrder(o.id)}
                        disabled={o.latitude === null || o.longitude === null}
                        className="mt-0.5"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="font-semibold text-[#172033] truncate">
                          {o.order_number} • {o.customer_name}
                        </div>
                        <div className="text-[11px] text-[#64748B] truncate">{o.delivery_address}</div>
                      </div>
                    </label>
                  ))}
                </div>
              </div>

              {/* Add Custom Real-Coordinate Stop */}
              <div className="border-t border-[#E2E8F0] pt-3 space-y-2">
                <div className="text-xs font-semibold text-[#172033]">Add Custom Destination</div>
                <input
                  placeholder="Destination name"
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-1.5 text-xs"
                />
                <div className="grid grid-cols-2 gap-2">
                  <input
                    placeholder="Latitude (e.g. 37.6879)"
                    value={customLat}
                    onChange={(e) => setCustomLat(e.target.value)}
                    className="rounded-xl border border-[#E2E8F0] px-3 py-1.5 text-xs"
                  />
                  <input
                    placeholder="Longitude (e.g. -122.4702)"
                    value={customLng}
                    onChange={(e) => setCustomLng(e.target.value)}
                    className="rounded-xl border border-[#E2E8F0] px-3 py-1.5 text-xs"
                  />
                </div>
                <Button variant="outline" size="sm" onClick={addCustomStop} className="w-full">
                  <Plus className="h-3.5 w-3.5" /> Add Destination Stop
                </Button>
              </div>

              <Button
                className="w-full"
                size="lg"
                loading={optimizeMutation.isPending}
                disabled={selectedDestinations.length === 0 || !activeWh}
                onClick={() => optimizeMutation.mutate()}
              >
                <Navigation className="h-4 w-4" />
                Generate & Save Optimized Route
              </Button>
            </Card>

            {/* Right Map + Comparison */}
            <div className="lg:col-span-8 space-y-6">
              <Card className="p-4">
                <LogisticsMap points={mapPoints} routeGeometry={activePlan?.route_geometry} />
                <div className="mt-3 flex flex-wrap items-center gap-4 text-[11px] text-[#64748B]">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-[#4F46E5]" /> Origin Warehouse
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-[#D97706]" /> Delivery Destinations
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <MapPin className="h-3.5 w-3.5 text-[#4F46E5]" /> Real OpenStreetMap positions
                  </span>
                </div>
              </Card>

              {activePlan && (
                <Card className="p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-[#172033]">
                      Original vs Optimized Route Comparison
                    </h3>
                    <Badge variant="success">
                      Saved {activePlan.distance_saved_km} km ({activePlan.distance_saved_pct}%)
                    </Badge>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                    <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 space-y-2">
                      <div className="font-semibold text-[#64748B]">Original Sequence</div>
                      <div className="text-lg font-bold text-[#172033]">
                        {activePlan.original_distance_km} km • {activePlan.original_duration_min} min
                      </div>
                      <ol className="space-y-1 text-[#64748B] list-decimal list-inside">
                        {activePlan.original_sequence.map((s) => (
                          <li key={s.stop_number}>{s.name}</li>
                        ))}
                      </ol>
                    </div>

                    <div className="rounded-xl border border-[#C7D2FE] bg-[#EEF2FF]/60 p-4 space-y-2">
                      <div className="font-semibold text-[#4F46E5]">OR-Tools Optimized Sequence</div>
                      <div className="text-lg font-bold text-[#172033]">
                        {activePlan.optimized_distance_km} km • {activePlan.optimized_duration_min} min
                      </div>
                      <ol className="space-y-1 text-[#172033] list-decimal list-inside">
                        {activePlan.optimized_sequence.map((s) => (
                          <li key={s.stop_number}>
                            {s.name}{" "}
                            <span className="text-[#64748B]">({s.cumulative_km} km)</span>
                          </li>
                        ))}
                      </ol>
                    </div>
                  </div>
                </Card>
              )}

              {data.saved_routes.length > 0 && (
                <Card className="p-5 space-y-3">
                  <h3 className="text-sm font-semibold text-[#172033]">Saved Route Plans</h3>
                  <div className="divide-y divide-[#E2E8F0]">
                    {data.saved_routes.map((r) => (
                      <div
                        key={r.id}
                        onClick={() => setActivePlan(r)}
                        className="py-2.5 flex items-center justify-between text-xs cursor-pointer hover:bg-[#F8FAFC] px-2 rounded-lg"
                      >
                        <div>
                          <div className="font-semibold text-[#172033]">{r.name}</div>
                          <div className="text-[#64748B]">
                            {r.warehouse_name} • {r.routing_provider}
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="font-bold text-[#172033]">{r.optimized_distance_km} km</div>
                          <div className="text-[11px] text-[#16A34A]">-{r.distance_saved_pct}% distance</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
