"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ClipboardPlus,
  Edit3,
  Package,
  Plus,
  Search,
  Trash2,
  TrendingDown,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import {
  Badge,
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  Skeleton,
} from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";

interface ProductItem {
  id: string;
  name: string;
  sku: string;
  description: string;
  category_id: string | null;
  category_name: string;
  supplier_id: string | null;
  supplier_name: string;
  warehouse_id: string | null;
  warehouse_name: string;
  purchase_price: number;
  selling_price: number;
  current_stock: number;
  reorder_level: number;
  lead_time_days: number;
  stock_value: number;
  stock_status: string;
  is_demo: boolean;
}

interface ForecastItem {
  product_id: string;
  sku: string;
  product_name: string;
  warehouse_name: string;
  supplier_name: string;
  current_stock: number;
  avg_daily_sales: number;
  recent_demand_trend_pct: number;
  forecast_daily_demand: number;
  forecast_30d_demand: number;
  lead_time_days: number;
  safety_stock_days: number;
  safety_stock_units: number;
  estimated_days_until_stockout: number | null;
  estimated_stockout_date: string | null;
  risk_level: string;
  recommended_reorder_qty: number;
  model_used: string;
  model_limitations: string;
  explanation: string;
}

export default function InventoryPage() {
  const { toast } = useToast();
  const router = useRouter();
  const queryClient = useQueryClient();

  const [tab, setTab] = useState<"catalog" | "forecast" | "movements">("catalog");
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [warehouseFilter, setWarehouseFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<ProductItem | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<ProductItem | null>(null);

  const [formState, setFormState] = useState({
    name: "",
    sku: "",
    category_name: "Electronics & Audio",
    description: "",
    purchase_price: "50",
    selling_price: "120",
    current_stock: "40",
    reorder_level: "20",
    lead_time_days: "7",
    warehouse_id: "",
    supplier_id: "",
  });

  const qs = new URLSearchParams({
    page: String(page),
    page_size: "15",
    ...(search ? { search } : {}),
    ...(categoryFilter ? { category_id: categoryFilter } : {}),
    ...(warehouseFilter ? { warehouse_id: warehouseFilter } : {}),
    ...(statusFilter ? { stock_status: statusFilter } : {}),
  }).toString();

  const { data: productsRes, isLoading } = useQuery<{
    items: ProductItem[];
    total: number;
    summary: {
      total_products: number;
      total_stock_value: number;
      low_stock_count: number;
      out_of_stock_count: number;
      overstocked_count: number;
    };
  }>({
    queryKey: ["inventory-products", qs],
    queryFn: () => apiFetch(`/api/inventory/products?${qs}`),
  });

  const { data: categories = [] } = useQuery<{ id: string; name: string }[]>({
    queryKey: ["inventory-categories"],
    queryFn: () => apiFetch("/api/inventory/categories"),
  });

  const { data: warehouses = [] } = useQuery<{ id: string; name: string }[]>({
    queryKey: ["inventory-warehouses"],
    queryFn: () => apiFetch("/api/inventory/warehouses"),
  });

  const { data: suppliers = [] } = useQuery<{ id: string; name: string }[]>({
    queryKey: ["inventory-suppliers"],
    queryFn: () => apiFetch("/api/inventory/suppliers"),
  });

  const { data: forecasts = [], isLoading: forecastsLoading } = useQuery<ForecastItem[]>({
    queryKey: ["inventory-forecasts"],
    queryFn: () => apiFetch("/api/forecast/stockouts"),
  });

  const { data: movements = [] } = useQuery<
    {
      id: string;
      product_name: string;
      sku: string;
      warehouse_name: string;
      movement_type: string;
      quantity_change: number;
      reference_type: string;
      notes: string;
      created_at: string;
    }[]
  >({
    queryKey: ["inventory-movements"],
    queryFn: () => apiFetch("/api/inventory/movements"),
    enabled: tab === "movements",
  });

  const saveMutation = useMutation({
    mutationFn: () => {
      const body = {
        name: formState.name,
        sku: formState.sku,
        category_name: formState.category_name,
        description: formState.description,
        purchase_price: Number(formState.purchase_price),
        selling_price: Number(formState.selling_price),
        current_stock: Number(formState.current_stock),
        reorder_level: Number(formState.reorder_level),
        lead_time_days: Number(formState.lead_time_days),
        warehouse_id: formState.warehouse_id || null,
        supplier_id: formState.supplier_id || null,
      };
      if (editing) {
        return apiFetch(`/api/inventory/products/${editing.id}`, {
          method: "PATCH",
          body: JSON.stringify(body),
        });
      }
      return apiFetch("/api/inventory/products", {
        method: "POST",
        body: JSON.stringify(body),
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["inventory-products"] });
      queryClient.invalidateQueries({ queryKey: ["inventory-forecasts"] });
      setModalOpen(false);
      setEditing(null);
      toast({ title: editing ? "Product updated" : "Product created", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Failed to save product", description: err.message, type: "error" });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/inventory/products/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["inventory-products"] });
      queryClient.invalidateQueries({ queryKey: ["inventory-forecasts"] });
      setDeleteTarget(null);
      toast({ title: "Product deleted", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Delete failed", description: err.message, type: "error" });
    },
  });

  const draftPoMutation = useMutation({
    mutationFn: () =>
      apiFetch<{ purchase_order_id: string; po_number: string }>("/api/forecast/draft-po", {
        method: "POST",
        body: JSON.stringify({ include_risk_levels: ["Critical", "High"] }),
      }),
    onSuccess: (res) => {
      toast({
        title: `Drafted ${res.po_number} for Approval`,
        description: "Redirecting to Purchase Order review.",
        type: "success",
      });
      router.push(`/orders/${res.purchase_order_id}`);
    },
    onError: (err: Error) => {
      toast({ title: "Could not draft PO", description: err.message, type: "error" });
    },
  });

  const openCreateModal = () => {
    setEditing(null);
    setFormState({
      name: "",
      sku: "",
      category_name: categories[0]?.name || "General",
      description: "",
      purchase_price: "50",
      selling_price: "120",
      current_stock: "40",
      reorder_level: "20",
      lead_time_days: "7",
      warehouse_id: warehouses[0]?.id || "",
      supplier_id: suppliers[0]?.id || "",
    });
    setModalOpen(true);
  };

  const openEditModal = (p: ProductItem) => {
    setEditing(p);
    setFormState({
      name: p.name,
      sku: p.sku,
      category_name: p.category_name,
      description: p.description,
      purchase_price: String(p.purchase_price),
      selling_price: String(p.selling_price),
      current_stock: String(p.current_stock),
      reorder_level: String(p.reorder_level),
      lead_time_days: String(p.lead_time_days),
      warehouse_id: p.warehouse_id || "",
      supplier_id: p.supplier_id || "",
    });
    setModalOpen(true);
  };

  const atRiskCount = forecasts.filter((f) => f.risk_level === "Critical" || f.risk_level === "High").length;
  const summary = productsRes?.summary;

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-[#172033]">Inventory Intelligence</h1>
            <p className="text-xs text-[#64748B] mt-1">
              Real-time stock tracking, statistical demand forecasting, and replenishment planning
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              onClick={() => draftPoMutation.mutate()}
              loading={draftPoMutation.isPending}
              disabled={atRiskCount === 0}
            >
              <ClipboardPlus className="h-4 w-4" />
              Draft PO for At-Risk SKUs ({atRiskCount})
            </Button>
            <Button onClick={openCreateModal}>
              <Plus className="h-4 w-4" />
              Add Product
            </Button>
          </div>
        </div>

        {/* Summary KPIs */}
        <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Total Products</div>
            <div className="mt-1 text-xl font-bold text-[#172033]">{summary?.total_products ?? 0}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Total Stock Value</div>
            <div className="mt-1 text-xl font-bold text-[#172033]">
              ${(summary?.total_stock_value ?? 0).toLocaleString()}
            </div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Low Stock</div>
            <div className="mt-1 text-xl font-bold text-[#D97706]">{summary?.low_stock_count ?? 0}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Out of Stock</div>
            <div className="mt-1 text-xl font-bold text-[#DC2626]">{summary?.out_of_stock_count ?? 0}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Overstocked</div>
            <div className="mt-1 text-xl font-bold text-[#4F46E5]">{summary?.overstocked_count ?? 0}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Stockout Risk (C/H)</div>
            <div className="mt-1 text-xl font-bold text-[#DC2626]">{atRiskCount}</div>
          </Card>
        </div>

        {/* Navigation Tabs */}
        <div className="inline-flex rounded-xl border border-[#E2E8F0] bg-white p-1">
          {[
            { id: "catalog", label: "Product Catalog" },
            { id: "forecast", label: "Stockout Predictions & ML Forecast" },
            { id: "movements", label: "Movement History" },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id as "catalog" | "forecast" | "movements")}
              className={`rounded-lg px-4 py-2 text-xs font-semibold transition-colors ${
                tab === t.id ? "bg-[#4F46E5] text-white" : "text-[#64748B] hover:text-[#172033]"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {tab === "catalog" && (
          <Card className="p-5 space-y-4">
            {/* Search & Filters */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              <div className="relative">
                <Search className="h-4 w-4 text-[#64748B] absolute left-3 top-3" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    setPage(1);
                  }}
                  placeholder="Search SKU or name..."
                  className="w-full rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] pl-9 pr-3 py-2 text-xs focus:border-[#4F46E5] focus:outline-none"
                />
              </div>

              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-xs"
              >
                <option value="">All Categories</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>

              <select
                value={warehouseFilter}
                onChange={(e) => setWarehouseFilter(e.target.value)}
                className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-xs"
              >
                <option value="">All Warehouses</option>
                {warehouses.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>

              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-xs"
              >
                <option value="">All Stock Statuses</option>
                <option value="Healthy">Healthy</option>
                <option value="Low Stock">Low Stock</option>
                <option value="Out of Stock">Out of Stock</option>
                <option value="Overstocked">Overstocked</option>
              </select>
            </div>

            {isLoading ? (
              <div className="space-y-3">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            ) : !productsRes || productsRes.items.length === 0 ? (
              <EmptyState
                icon={<Package className="h-5 w-5" />}
                title="No matching products"
                description="Add a new product, adjust your filters, or import a CSV/Excel catalog."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-[#64748B]">
                    <tr>
                      <th className="px-3 py-3 font-semibold">Product / SKU</th>
                      <th className="px-3 py-3 font-semibold">Category</th>
                      <th className="px-3 py-3 font-semibold">Warehouse</th>
                      <th className="px-3 py-3 font-semibold">Stock / Reorder</th>
                      <th className="px-3 py-3 font-semibold">Cost / Price</th>
                      <th className="px-3 py-3 font-semibold">Status</th>
                      <th className="px-3 py-3 font-semibold text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0]">
                    {productsRes.items.map((p) => (
                      <tr key={p.id} className="hover:bg-[#F8FAFC]">
                        <td className="px-3 py-3">
                          <Link
                            href={`/inventory/${p.id}`}
                            className="font-semibold text-[#172033] hover:text-[#4F46E5]"
                          >
                            {p.name}
                          </Link>
                          <div className="text-[11px] text-[#64748B]">
                            {p.sku} {p.is_demo && "• Demo"}
                          </div>
                        </td>
                        <td className="px-3 py-3 text-[#64748B]">{p.category_name}</td>
                        <td className="px-3 py-3 text-[#64748B]">{p.warehouse_name}</td>
                        <td className="px-3 py-3 font-medium">
                          {p.current_stock} / <span className="text-[#64748B]">{p.reorder_level}</span>
                        </td>
                        <td className="px-3 py-3">
                          ${p.purchase_price.toFixed(2)} / ${p.selling_price.toFixed(2)}
                        </td>
                        <td className="px-3 py-3">
                          <Badge
                            variant={
                              p.stock_status === "Healthy"
                                ? "success"
                                : p.stock_status === "Low Stock"
                                ? "warning"
                                : p.stock_status === "Out of Stock"
                                ? "danger"
                                : "indigo"
                            }
                          >
                            {p.stock_status}
                          </Badge>
                        </td>
                        <td className="px-3 py-3 text-right">
                          <div className="inline-flex items-center gap-1">
                            <button
                              onClick={() => openEditModal(p)}
                              className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#F1F5F9] hover:text-[#172033]"
                              title="Edit product"
                            >
                              <Edit3 className="h-3.5 w-3.5" />
                            </button>
                            <button
                              onClick={() => setDeleteTarget(p)}
                              className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#FEF2F2] hover:text-[#DC2626]"
                              title="Delete product"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        )}

        {tab === "forecast" && (
          <div className="space-y-4">
            {forecastsLoading ? (
              <Card className="p-6">
                <Skeleton className="h-24 w-full" />
              </Card>
            ) : (
              forecasts.map((f) => (
                <Card key={f.product_id} className="p-5">
                  <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
                    <div className="space-y-1.5">
                      <div className="flex items-center gap-2 flex-wrap">
                        <Link
                          href={`/inventory/${f.product_id}`}
                          className="text-sm font-bold text-[#172033] hover:text-[#4F46E5]"
                        >
                          {f.product_name}
                        </Link>
                        <Badge
                          variant={
                            f.risk_level === "Critical"
                              ? "danger"
                              : f.risk_level === "High"
                              ? "warning"
                              : f.risk_level === "Medium"
                              ? "indigo"
                              : "success"
                          }
                        >
                          {f.risk_level} Risk
                        </Badge>
                        <Badge variant="neutral">{f.model_used}</Badge>
                      </div>
                      <p className="text-xs text-[#172033] leading-relaxed">{f.explanation}</p>
                      <p className="text-[11px] text-[#64748B]">
                        <AlertTriangle className="inline h-3 w-3 mr-1 text-[#D97706]" />
                        <strong>Model Limitation:</strong> {f.model_limitations}
                      </p>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 shrink-0 text-xs">
                      <div className="rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] p-3">
                        <div className="text-[#64748B]">Stock / Safety</div>
                        <div className="font-bold text-[#172033] mt-0.5">
                          {f.current_stock} / {f.safety_stock_units} ({f.safety_stock_days}d)
                        </div>
                      </div>
                      <div className="rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] p-3">
                        <div className="text-[#64748B]">Forecast Demand</div>
                        <div className="font-bold text-[#172033] mt-0.5">
                          {f.forecast_daily_demand}/day ({f.recent_demand_trend_pct >= 0 ? "+" : ""}
                          {f.recent_demand_trend_pct}%)
                        </div>
                      </div>
                      <div className="rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] p-3">
                        <div className="text-[#64748B]">Est. Stockout</div>
                        <div className="font-bold text-[#172033] mt-0.5">
                          {f.estimated_stockout_date || "Immediate"}
                        </div>
                      </div>
                      <div className="rounded-xl bg-[#EEF2FF] border border-[#C7D2FE] p-3">
                        <div className="text-[#4F46E5]">Reorder Qty</div>
                        <div className="font-bold text-[#4F46E5] mt-0.5">+{f.recommended_reorder_qty} units</div>
                      </div>
                    </div>
                  </div>
                </Card>
              ))
            )}
          </div>
        )}

        {tab === "movements" && (
          <Card className="p-5">
            <h2 className="text-sm font-semibold text-[#172033] mb-4 flex items-center gap-2">
              <TrendingDown className="h-4 w-4 text-[#4F46E5]" />
              Recent Inventory Movements
            </h2>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-xs">
                <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-[#64748B]">
                  <tr>
                    <th className="px-3 py-2.5 font-semibold">Product</th>
                    <th className="px-3 py-2.5 font-semibold">Warehouse</th>
                    <th className="px-3 py-2.5 font-semibold">Type</th>
                    <th className="px-3 py-2.5 font-semibold">Delta</th>
                    <th className="px-3 py-2.5 font-semibold">Reference</th>
                    <th className="px-3 py-2.5 font-semibold">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E2E8F0]">
                  {movements.map((m) => (
                    <tr key={m.id}>
                      <td className="px-3 py-2.5 font-medium">
                        {m.product_name} <span className="text-[#64748B]">({m.sku})</span>
                      </td>
                      <td className="px-3 py-2.5 text-[#64748B]">{m.warehouse_name}</td>
                      <td className="px-3 py-2.5">
                        <Badge variant={m.movement_type === "IN" ? "success" : "neutral"}>
                          {m.movement_type}
                        </Badge>
                      </td>
                      <td className="px-3 py-2.5 font-semibold">
                        {m.quantity_change > 0 ? `+${m.quantity_change}` : m.quantity_change}
                      </td>
                      <td className="px-3 py-2.5 text-[#64748B]">{m.reference_type}</td>
                      <td className="px-3 py-2.5 text-[#64748B]">{m.notes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}
      </div>

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#172033]/30 p-4">
          <Card className="w-full max-w-lg p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            <h2 className="text-base font-bold text-[#172033]">
              {editing ? `Edit ${editing.name}` : "Add New Product"}
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div>
                <label className="font-semibold block mb-1">Product Name</label>
                <input
                  value={formState.name}
                  onChange={(e) => setFormState({ ...formState, name: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">SKU</label>
                <input
                  disabled={Boolean(editing)}
                  value={formState.sku}
                  onChange={(e) => setFormState({ ...formState, sku: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2 disabled:bg-[#F1F5F9]"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Category</label>
                <input
                  value={formState.category_name}
                  onChange={(e) => setFormState({ ...formState, category_name: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Warehouse</label>
                <select
                  value={formState.warehouse_id}
                  onChange={(e) => setFormState({ ...formState, warehouse_id: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                >
                  <option value="">Default Warehouse</option>
                  {warehouses.map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Supplier</label>
                <select
                  value={formState.supplier_id}
                  onChange={(e) => setFormState({ ...formState, supplier_id: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                >
                  <option value="">Unassigned</option>
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Current Stock</label>
                <input
                  type="number"
                  value={formState.current_stock}
                  onChange={(e) => setFormState({ ...formState, current_stock: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Purchase Price ($)</label>
                <input
                  type="number"
                  step="0.01"
                  value={formState.purchase_price}
                  onChange={(e) => setFormState({ ...formState, purchase_price: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Selling Price ($)</label>
                <input
                  type="number"
                  step="0.01"
                  value={formState.selling_price}
                  onChange={(e) => setFormState({ ...formState, selling_price: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Reorder Level</label>
                <input
                  type="number"
                  value={formState.reorder_level}
                  onChange={(e) => setFormState({ ...formState, reorder_level: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Lead Time (Days)</label>
                <input
                  type="number"
                  value={formState.lead_time_days}
                  onChange={(e) => setFormState({ ...formState, lead_time_days: e.target.value })}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="outline" onClick={() => setModalOpen(false)}>
                Cancel
              </Button>
              <Button onClick={() => saveMutation.mutate()} loading={saveMutation.isPending}>
                {editing ? "Save Changes" : "Create Product"}
              </Button>
            </div>
          </Card>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title={`Delete ${deleteTarget?.name}?`}
        description="This permanently removes the product and its inventory records from your organization."
        confirmLabel="Delete Product"
        loading={deleteMutation.isPending}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
      />
    </AppShell>
  );
}
