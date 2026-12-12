"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Building2, PackageCheck, SlidersHorizontal, TrendingUp } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, ErrorState, Skeleton } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";

export default function ProductDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const [adjustOpen, setAdjustOpen] = useState(false);
  const [adjustDelta, setAdjustDelta] = useState("10");
  const [adjustType, setAdjustType] = useState("ADJUSTMENT");
  const [adjustNotes, setAdjustNotes] = useState("");

  const { data, isLoading, error } = useQuery<{
    product: {
      id: string;
      name: string;
      sku: string;
      description: string;
      category_name: string;
      warehouse_name: string;
      purchase_price: number;
      selling_price: number;
      current_stock: number;
      reorder_level: number;
      lead_time_days: number;
      stock_status: string;
    };
    forecast: {
      model_used: string;
      model_limitations: string;
      risk_level: string;
      explanation: string;
      forecast_daily_demand: number;
      safety_stock_days: number;
      safety_stock_units: number;
      estimated_days_until_stockout: number | null;
      recommended_reorder_qty: number;
    };
    supplier: {
      name: string;
      contact_email: string;
      phone: string;
      city: string;
      default_lead_time_days: number;
      reliability_score: number;
    } | null;
    movements: {
      id: string;
      warehouse_name: string;
      movement_type: string;
      quantity_change: number;
      reference_type: string;
      notes: string;
      created_at: string;
    }[];
    demand_trend: { date: string; units: number; revenue: number }[];
  }>({
    queryKey: ["inventory-product", id],
    queryFn: () => apiFetch(`/api/inventory/products/${id}`),
  });

  const adjustMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/inventory/adjust", {
        method: "POST",
        body: JSON.stringify({
          product_id: id,
          quantity_change: parseInt(adjustDelta, 10) || 0,
          movement_type: adjustType,
          notes: adjustNotes,
        }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["inventory-product", id] });
      queryClient.invalidateQueries({ queryKey: ["inventory-products"] });
      setAdjustOpen(false);
      setAdjustNotes("");
      toast({ title: "Stock adjusted", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Adjustment failed", description: err.message, type: "error" });
    },
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <Link href="/inventory" className="inline-flex items-center gap-1.5 text-xs font-medium text-[#4F46E5] hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Inventory Intelligence
        </Link>

        {isLoading && <Skeleton className="h-48 w-full" />}
        {error && <ErrorState message={(error as Error).message} />}

        {data && (
          <>
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div>
                <div className="flex items-center gap-2.5">
                  <h1 className="text-2xl font-bold text-[#172033]">{data.product.name}</h1>
                  <Badge variant={data.product.stock_status === "Healthy" ? "success" : "warning"}>
                    {data.product.stock_status}
                  </Badge>
                </div>
                <p className="text-xs text-[#64748B] mt-1">
                  {data.product.sku} • {data.product.category_name} • {data.product.warehouse_name}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-3 text-xs">
                <Card className="px-4 py-2.5">
                  <div className="text-[#64748B]">Cost / Selling</div>
                  <div className="font-bold text-[#172033]">
                    ${data.product.purchase_price} / ${data.product.selling_price}
                  </div>
                </Card>
                <Card className="px-4 py-2.5">
                  <div className="text-[#64748B]">Current Stock</div>
                  <div className="font-bold text-[#172033]">{data.product.current_stock} units</div>
                </Card>
                <Button size="sm" onClick={() => setAdjustOpen(true)}>
                  <SlidersHorizontal className="h-3.5 w-3.5" /> Adjust Stock
                </Button>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <Card className="p-5 lg:col-span-2 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
                    <TrendingUp className="h-4 w-4 text-[#4F46E5]" />
                    Historical Daily Demand Trend
                  </h2>
                  <Badge variant="indigo">{data.forecast.model_used}</Badge>
                </div>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={data.demand_trend}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748B" }} />
                      <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                      <Tooltip />
                      <Area type="monotone" dataKey="units" stroke="#4F46E5" fill="#4F46E5" fillOpacity={0.14} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <div className="space-y-4">
                <Card className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
                      <PackageCheck className="h-4 w-4 text-[#0D9488]" />
                      Stockout Prediction
                    </h2>
                    <Badge variant={data.forecast.risk_level === "Critical" ? "danger" : "warning"}>
                      {data.forecast.risk_level}
                    </Badge>
                  </div>
                  <p className="text-xs text-[#172033] leading-relaxed">{data.forecast.explanation}</p>
                  <div className="text-xs text-[#64748B] space-y-1 border-t border-[#E2E8F0] pt-2">
                    <div>Daily Forecast: <strong>{data.forecast.forecast_daily_demand} units/day</strong></div>
                    <div>Safety Buffer ({data.forecast.safety_stock_days}d): <strong>{data.forecast.safety_stock_units} units</strong></div>
                    <div>Recommended Reorder: <strong>+{data.forecast.recommended_reorder_qty} units</strong></div>
                    <div className="text-[11px] pt-1">{data.forecast.model_limitations}</div>
                  </div>
                </Card>

                <Card className="p-5 space-y-2">
                  <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
                    <Building2 className="h-4 w-4 text-[#4F46E5]" />
                    Supplier Information
                  </h2>
                  {data.supplier ? (
                    <div className="text-xs text-[#64748B] space-y-1">
                      <div className="font-semibold text-[#172033]">{data.supplier.name}</div>
                      <div>{data.supplier.city} • Lead time: {data.supplier.default_lead_time_days} days</div>
                      <div>Reliability: {(data.supplier.reliability_score * 100).toFixed(0)}%</div>
                      <div>{data.supplier.contact_email}</div>
                    </div>
                  ) : (
                    <p className="text-xs text-[#64748B]">No supplier assigned.</p>
                  )}
                </Card>
              </div>
            </div>

            <Card className="p-5">
              <h2 className="text-sm font-semibold text-[#172033] mb-3">Stock Movement Ledger</h2>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-[#64748B]">
                    <tr>
                      <th className="px-3 py-2">Type</th>
                      <th className="px-3 py-2">Quantity</th>
                      <th className="px-3 py-2">Warehouse</th>
                      <th className="px-3 py-2">Reference</th>
                      <th className="px-3 py-2">Notes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0]">
                    {data.movements.map((m) => (
                      <tr key={m.id}>
                        <td className="px-3 py-2"><Badge>{m.movement_type}</Badge></td>
                        <td className="px-3 py-2 font-semibold">{m.quantity_change}</td>
                        <td className="px-3 py-2">{m.warehouse_name}</td>
                        <td className="px-3 py-2">{m.reference_type}</td>
                        <td className="px-3 py-2 text-[#64748B]">{m.notes}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </>
        )}
      </div>

      {adjustOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#172033]/30 p-4">
          <Card className="w-full max-w-md p-6 space-y-4">
            <h2 className="text-base font-bold text-[#172033]">Adjust Inventory Stock</h2>
            <div className="space-y-3 text-xs">
              <div>
                <label className="font-semibold block mb-1">Movement Type</label>
                <select
                  value={adjustType}
                  onChange={(e) => setAdjustType(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                >
                  <option value="ADJUSTMENT">ADJUSTMENT</option>
                  <option value="IN">IN (Restock)</option>
                  <option value="OUT">OUT (Write-off / Dispatch)</option>
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Quantity Delta (use negative e.g. -5 to deduct)</label>
                <input
                  type="number"
                  value={adjustDelta}
                  onChange={(e) => setAdjustDelta(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Reason / Notes</label>
                <input
                  value={adjustNotes}
                  onChange={(e) => setAdjustNotes(e.target.value)}
                  placeholder="Cycle count adjustment..."
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setAdjustOpen(false)}>
                Cancel
              </Button>
              <Button onClick={() => adjustMutation.mutate()} loading={adjustMutation.isPending}>
                Apply Adjustment
              </Button>
            </div>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
