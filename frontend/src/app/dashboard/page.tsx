"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  Database,
  DollarSign,
  Package,
  ShoppingCart,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, EmptyState, ErrorState, Skeleton } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface DashboardOverview {
  is_demo_environment: boolean;
  organization_name: string;
  currency: string;
  warehouses?: { id: string; name: string; code: string }[];
  kpis: {
    total_revenue: number;
    revenue_delta_pct: number;
    gross_margin_pct: number;
    total_orders: number;
    total_sales_transactions: number;
    total_inventory_value: number;
    total_products: number;
    products_at_stockout_risk: number;
    pending_purchase_orders: number;
    pending_approvals: number;
  };
  sales_performance_chart: { date: string; revenue: number; cost: number; sales_count: number }[];
  inventory_health_summary: { status: string; count: number; color: string }[];
  stockout_risk_items: {
    product_id: string;
    sku: string;
    product_name: string;
    current_stock: number;
    estimated_days_until_stockout: number | null;
    risk_level: string;
    recommended_reorder_qty: number;
  }[];
  recent_orders: {
    id: string;
    order_number: string;
    status: string;
    delivery_address: string;
    total_amount: number;
    order_date: string;
    is_demo: boolean;
  }[];
  pending_pos: {
    id: string;
    po_number: string;
    status: string;
    total_amount: number;
    ai_generated: boolean;
    created_at: string;
  }[];
  recent_ai_activities: {
    id: string;
    agent_name: string;
    workflow_type: string;
    status: string;
    input_summary: string;
    duration_ms: number;
    created_at: string;
  }[];
  insights: {
    id: string;
    severity: "danger" | "warning" | "info" | "success";
    title: string;
    detail: string;
    action_href: string;
    action_label: string;
  }[];
}

const DATE_RANGES = [
  { key: "today", label: "Today" },
  { key: "7d", label: "Last 7 Days" },
  { key: "30d", label: "Last 30 Days" },
  { key: "90d", label: "Last 90 Days" },
  { key: "custom", label: "Custom Range" },
];

export default function DashboardPage() {
  const { user, refreshUser } = useAuth();
  const { toast } = useToast();
  const router = useRouter();
  const queryClient = useQueryClient();

  const [range, setRange] = useState("30d");
  const [warehouseId, setWarehouseId] = useState("");
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");
  const [quickQuery, setQuickQuery] = useState("");

  const queryParams =
    range === "custom" && customStart && customEnd
      ? `?range=custom&start_date=${encodeURIComponent(customStart)}&end_date=${encodeURIComponent(customEnd)}${warehouseId ? `&warehouse_id=${encodeURIComponent(warehouseId)}` : ""}`
      : `?range=${range}${warehouseId ? `&warehouse_id=${encodeURIComponent(warehouseId)}` : ""}`;

  const { data, isLoading, error, refetch } = useQuery<DashboardOverview>({
    queryKey: ["dashboard", range, warehouseId, customStart, customEnd],
    queryFn: () => apiFetch<DashboardOverview>(`/api/dashboard/overview${queryParams}`),
  });

  const seedMutation = useMutation({
    mutationFn: () => apiFetch("/api/auth/demo-seed", { method: "POST" }),
    onSuccess: async () => {
      await refreshUser();
      await queryClient.invalidateQueries();
      toast({
        title: "Demo retail dataset loaded",
        description: "All metrics are calculated directly from PostgreSQL/SQLite records.",
        type: "success",
      });
    },
    onError: (err: Error) => {
      toast({ title: "Failed to seed demo data", description: err.message, type: "error" });
    },
  });

  const handleQuickQuery = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickQuery.trim()) return;
    router.push(`/analyst?q=${encodeURIComponent(quickQuery.trim())}`);
  };

  const todayFormatted = new Intl.DateTimeFormat("en-US", {
    weekday: "long",
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date());

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Welcome Header & Date Filter Bar */}
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h1 className="text-2xl font-bold tracking-tight text-[#172033]">
                Welcome back, {user?.full_name.split(" ")[0]}
              </h1>
              {data?.is_demo_environment && (
                <Badge variant="teal">Demo Retail Dataset</Badge>
              )}
            </div>
            <p className="mt-1 flex items-center gap-2 text-xs text-[#64748B]">
              <Calendar className="h-3.5 w-3.5" />
              <span>{todayFormatted}</span>
              <span>•</span>
              <span>Real-time business intelligence & operational telemetry</span>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {data?.warehouses && data.warehouses.length > 0 && (
              <select
                aria-label="Filter by warehouse"
                value={warehouseId}
                onChange={(e) => setWarehouseId(e.target.value)}
                className="rounded-xl border border-[#E2E8F0] bg-white px-3 py-2 text-xs font-medium text-[#172033]"
              >
                <option value="">All Warehouses</option>
                {data.warehouses.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>
            )}
            <div className="inline-flex rounded-xl border border-[#E2E8F0] bg-white p-1">
              {DATE_RANGES.map((r) => (
                <button
                  key={r.key}
                  onClick={() => setRange(r.key)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                    range === r.key
                      ? "bg-[#4F46E5] text-white"
                      : "text-[#64748B] hover:text-[#172033]"
                  }`}
                >
                  {r.label}
                </button>
              ))}
            </div>
            {range === "custom" && (
              <div className="flex items-center gap-2">
                <input
                  type="date"
                  value={customStart}
                  onChange={(e) => setCustomStart(e.target.value)}
                  className="rounded-xl border border-[#E2E8F0] bg-white px-2.5 py-1.5 text-xs"
                />
                <span className="text-xs text-[#64748B]">to</span>
                <input
                  type="date"
                  value={customEnd}
                  onChange={(e) => setCustomEnd(e.target.value)}
                  className="rounded-xl border border-[#E2E8F0] bg-white px-2.5 py-1.5 text-xs"
                />
              </div>
            )}
          </div>
        </div>

        {/* Quick AI Query Input */}
        <Card className="p-4">
          <form onSubmit={handleQuickQuery} className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
            <div className="flex items-center gap-2.5 flex-1 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3.5 py-2.5">
              <Sparkles className="h-4 w-4 text-[#4F46E5] shrink-0" />
              <input
                type="text"
                value={quickQuery}
                onChange={(e) => setQuickQuery(e.target.value)}
                placeholder="Ask DecisionOS AI Analyst (e.g., What were our top 5 selling products this month?)"
                className="w-full bg-transparent text-sm text-[#172033] placeholder:text-[#64748B] focus:outline-none"
              />
            </div>
            <Button type="submit">
              Run Analysis
              <ArrowUpRight className="h-4 w-4" />
            </Button>
          </form>
        </Card>

        {error && <ErrorState message={(error as Error).message} onRetry={() => refetch()} />}

        {/* Empty State if no business data exists yet */}
        {!isLoading && data && data.kpis.total_products === 0 && data.kpis.total_sales_transactions === 0 && (
          <EmptyState
            icon={<Database className="h-6 w-6 text-[#4F46E5]" />}
            title="No business dataset connected yet"
            description="Import your own product catalog via CSV/Excel in Data Sources, or load the clearly labelled Demo Retail Dataset to explore live forecasting, OR-Tools routing, and AI memory."
            action={
              <div className="flex items-center gap-3">
                <Button onClick={() => seedMutation.mutate()} loading={seedMutation.isPending}>
                  Load Demo Retail Dataset
                </Button>
                <Link href="/data-sources">
                  <Button variant="outline">Import CSV / Excel</Button>
                </Link>
              </div>
            }
          />
        )}

        {/* KPI Cards */}
        {isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
            {Array.from({ length: 5 }).map((_, idx) => (
              <Card key={idx} className="p-5 space-y-3">
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-8 w-32" />
                <Skeleton className="h-3 w-20" />
              </Card>
            ))}
          </div>
        ) : (
          data && (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
                <Card className="p-5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-[#64748B]">Total Revenue</span>
                    <div className="rounded-lg bg-[#EEF2FF] p-1.5 text-[#4F46E5]">
                      <DollarSign className="h-4 w-4" />
                    </div>
                  </div>
                  <div className="mt-2 text-2xl font-bold text-[#172033]">
                    ${data.kpis.total_revenue.toLocaleString()}
                  </div>
                  <div className="mt-1 flex items-center gap-1.5 text-xs">
                    <span
                      className={
                        data.kpis.revenue_delta_pct >= 0 ? "text-[#16A34A] font-medium" : "text-[#DC2626] font-medium"
                      }
                    >
                      {data.kpis.revenue_delta_pct >= 0 ? "+" : ""}
                      {data.kpis.revenue_delta_pct}%
                    </span>
                    <span className="text-[#64748B]">• {data.kpis.gross_margin_pct}% margin</span>
                  </div>
                </Card>

                <Card className="p-5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-[#64748B]">Total Orders</span>
                    <div className="rounded-lg bg-[#F0FDFA] p-1.5 text-[#0D9488]">
                      <ShoppingCart className="h-4 w-4" />
                    </div>
                  </div>
                  <div className="mt-2 text-2xl font-bold text-[#172033]">{data.kpis.total_orders}</div>
                  <div className="mt-1 text-xs text-[#64748B]">
                    {data.kpis.total_sales_transactions} sales recorded
                  </div>
                </Card>

                <Card className="p-5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-[#64748B]">Inventory Value</span>
                    <div className="rounded-lg bg-[#EEF2FF] p-1.5 text-[#4F46E5]">
                      <Package className="h-4 w-4" />
                    </div>
                  </div>
                  <div className="mt-2 text-2xl font-bold text-[#172033]">
                    ${data.kpis.total_inventory_value.toLocaleString()}
                  </div>
                  <div className="mt-1 text-xs text-[#64748B]">{data.kpis.total_products} active SKU locations</div>
                </Card>

                <Card className="p-5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-[#64748B]">Stockout Risk</span>
                    <div className="rounded-lg bg-[#FEF2F2] p-1.5 text-[#DC2626]">
                      <AlertTriangle className="h-4 w-4" />
                    </div>
                  </div>
                  <div className="mt-2 text-2xl font-bold text-[#172033]">
                    {data.kpis.products_at_stockout_risk}
                  </div>
                  <div className="mt-1 text-xs text-[#64748B]">Critical or High risk SKUs</div>
                </Card>

                <Card className="p-5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-[#64748B]">Pending Purchase Orders</span>
                    <div className="rounded-lg bg-[#FFFBEB] p-1.5 text-[#D97706]">
                      <ClipboardCheck className="h-4 w-4" />
                    </div>
                  </div>
                  <div className="mt-2 text-2xl font-bold text-[#172033]">
                    {data.kpis.pending_purchase_orders}
                  </div>
                  <div className="mt-1 text-xs text-[#64748B]">
                    {data.kpis.pending_approvals} awaiting approval
                  </div>
                </Card>
              </div>

              {/* Charts Row */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <Card className="p-5 lg:col-span-2">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <h2 className="text-sm font-semibold text-[#172033]">Sales Performance</h2>
                      <p className="text-xs text-[#64748B]">Daily revenue vs COGS from database sales records</p>
                    </div>
                    <TrendingUp className="h-4 w-4 text-[#4F46E5]" />
                  </div>
                  {data.sales_performance_chart.length > 0 ? (
                    <div className="h-72">
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={data.sales_performance_chart}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                          <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748B" }} />
                          <YAxis tick={{ fontSize: 11, fill: "#64748B" }} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: "#FFFFFF",
                              borderColor: "#E2E8F0",
                              borderRadius: "12px",
                              fontSize: "12px",
                            }}
                          />
                          <Area
                            type="monotone"
                            dataKey="revenue"
                            name="Revenue ($)"
                            stroke="#4F46E5"
                            fill="#4F46E5"
                            fillOpacity={0.12}
                            strokeWidth={2}
                          />
                          <Area
                            type="monotone"
                            dataKey="cost"
                            name="Cost ($)"
                            stroke="#0D9488"
                            fill="#0D9488"
                            fillOpacity={0.08}
                            strokeWidth={2}
                          />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  ) : (
                    <div className="h-72 flex items-center justify-center text-xs text-[#64748B]">
                      No sales transactions in selected date range.
                    </div>
                  )}
                </Card>

                <Card className="p-5">
                  <div className="mb-4">
                    <h2 className="text-sm font-semibold text-[#172033]">Inventory Health</h2>
                    <p className="text-xs text-[#64748B]">SKU distribution by stock status</p>
                  </div>
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={data.inventory_health_summary}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                        <XAxis dataKey="status" tick={{ fontSize: 11, fill: "#64748B" }} />
                        <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748B" }} />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: "#FFFFFF",
                            borderColor: "#E2E8F0",
                            borderRadius: "12px",
                            fontSize: "12px",
                          }}
                        />
                        <Bar dataKey="count" name="SKUs" radius={[6, 6, 0, 0]}>
                          {data.inventory_health_summary.map((entry, idx) => (
                            <Cell key={idx} fill={entry.color} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              </div>

              {/* Insights + Stockout Risk */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <Card className="p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-[#172033]">Business Performance Insights</h2>
                    <Badge variant="indigo">Live Computed</Badge>
                  </div>
                  {data.insights.length === 0 ? (
                    <p className="text-xs text-[#64748B]">No anomalies or risks detected for the selected window.</p>
                  ) : (
                    <div className="space-y-3">
                      {data.insights.map((ins) => (
                        <div
                          key={ins.id}
                          className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5 flex items-start justify-between gap-3"
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <Badge
                                variant={
                                  ins.severity === "danger"
                                    ? "danger"
                                    : ins.severity === "warning"
                                    ? "warning"
                                    : ins.severity === "success"
                                    ? "success"
                                    : "indigo"
                                }
                              >
                                {ins.severity.toUpperCase()}
                              </Badge>
                              <span className="text-xs font-semibold text-[#172033]">{ins.title}</span>
                            </div>
                            <p className="mt-1.5 text-xs text-[#64748B] leading-relaxed">{ins.detail}</p>
                          </div>
                          <Link
                            href={ins.action_href}
                            className="shrink-0 text-xs font-medium text-[#4F46E5] hover:underline"
                          >
                            {ins.action_label}
                          </Link>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>

                <Card className="p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-[#172033]">Stockout Risk Watchlist</h2>
                    <Link href="/inventory" className="text-xs font-medium text-[#4F46E5] hover:underline">
                      Open Inventory
                    </Link>
                  </div>
                  {data.stockout_risk_items.length === 0 ? (
                    <div className="flex items-center gap-2 text-xs text-[#16A34A]">
                      <CheckCircle2 className="h-4 w-4" />
                      All products currently have adequate stock coverage.
                    </div>
                  ) : (
                    <div className="divide-y divide-[#E2E8F0]">
                      {data.stockout_risk_items.map((item) => (
                        <div key={item.product_id} className="py-2.5 flex items-center justify-between gap-3">
                          <div className="min-w-0">
                            <Link
                              href={`/inventory/${item.product_id}`}
                              className="text-xs font-semibold text-[#172033] hover:text-[#4F46E5] truncate block"
                            >
                              {item.product_name}
                            </Link>
                            <p className="text-[11px] text-[#64748B]">
                              {item.sku} • Stock: {item.current_stock} •{" "}
                              {item.estimated_days_until_stockout !== null
                                ? `${item.estimated_days_until_stockout}d left`
                                : "Out of stock"}
                            </p>
                          </div>
                          <div className="flex items-center gap-2 shrink-0">
                            <Badge variant={item.risk_level === "Critical" ? "danger" : "warning"}>
                              {item.risk_level}
                            </Badge>
                            <span className="text-xs font-medium text-[#172033]">
                              +{item.recommended_reorder_qty}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              </div>

              {/* Recent Orders, Pending Approvals, Recent AI Activities */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <Card className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-[#172033]">Recent Orders</h2>
                    <Link href="/logistics" className="text-xs font-medium text-[#4F46E5] hover:underline">
                      Plan Routes
                    </Link>
                  </div>
                  <div className="divide-y divide-[#E2E8F0]">
                    {data.recent_orders.slice(0, 5).map((o) => (
                      <div key={o.id} className="py-2 flex items-center justify-between text-xs">
                        <div>
                          <div className="font-semibold text-[#172033]">{o.order_number}</div>
                          <div className="text-[11px] text-[#64748B] truncate max-w-[170px]">{o.delivery_address}</div>
                        </div>
                        <div className="text-right">
                          <div className="font-semibold">${o.total_amount.toLocaleString()}</div>
                          <Badge variant="neutral">{o.status}</Badge>
                        </div>
                      </div>
                    ))}
                    {data.recent_orders.length === 0 && (
                      <p className="text-xs text-[#64748B] py-4">No delivery orders recorded.</p>
                    )}
                  </div>
                </Card>

                <Card className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-[#172033]">Pending Approvals</h2>
                    <Link href="/orders" className="text-xs font-medium text-[#4F46E5] hover:underline">
                      Review All
                    </Link>
                  </div>
                  <div className="divide-y divide-[#E2E8F0]">
                    {data.pending_pos.map((po) => (
                      <Link
                        key={po.id}
                        href={`/orders/${po.id}`}
                        className="py-2 flex items-center justify-between text-xs hover:bg-[#F8FAFC] rounded-lg px-1 transition-colors"
                      >
                        <div>
                          <div className="font-semibold text-[#172033]">{po.po_number}</div>
                          <div className="text-[11px] text-[#64748B]">
                            {po.ai_generated ? "AI Drafted" : "Manual Draft"}
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="font-semibold">${po.total_amount.toLocaleString()}</div>
                          <Badge variant="warning">{po.status}</Badge>
                        </div>
                      </Link>
                    ))}
                    {data.pending_pos.length === 0 && (
                      <p className="text-xs text-[#64748B] py-4">No pending purchase orders.</p>
                    )}
                  </div>
                </Card>

                <Card className="p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-[#172033]">Recent Agent Activity</h2>
                    <Link href="/agents" className="text-xs font-medium text-[#4F46E5] hover:underline">
                      View Logs
                    </Link>
                  </div>
                  <div className="divide-y divide-[#E2E8F0]">
                    {data.recent_ai_activities.slice(0, 5).map((run) => (
                      <div key={run.id} className="py-2 flex items-start justify-between gap-2 text-xs">
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5 font-semibold text-[#172033]">
                            <Activity className="h-3.5 w-3.5 text-[#4F46E5] shrink-0" />
                            <span className="truncate">{run.agent_name}</span>
                          </div>
                          <div className="text-[11px] text-[#64748B] truncate">{run.input_summary}</div>
                        </div>
                        <Badge
                          variant={
                            run.status === "COMPLETED"
                              ? "success"
                              : run.status === "FAILED"
                              ? "danger"
                              : "warning"
                          }
                        >
                          {run.status}
                        </Badge>
                      </div>
                    ))}
                    {data.recent_ai_activities.length === 0 && (
                      <p className="text-xs text-[#64748B] py-4">No agent runs recorded yet.</p>
                    )}
                  </div>
                </Card>
              </div>
            </>
          )
        )}
      </div>
    </AppShell>
  );
}
