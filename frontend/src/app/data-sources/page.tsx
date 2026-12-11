"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Database, FileSpreadsheet, RefreshCw, Trash2, Upload } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, ConfirmDialog } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const TARGET_FIELDS = [
  { key: "name", label: "Product Name *" },
  { key: "sku", label: "SKU *" },
  { key: "category", label: "Category" },
  { key: "purchase_price", label: "Purchase Price" },
  { key: "selling_price", label: "Selling Price" },
  { key: "current_stock", label: "Current Stock" },
  { key: "reorder_level", label: "Reorder Level" },
  { key: "lead_time_days", label: "Lead Time (Days)" },
  { key: "warehouse", label: "Warehouse" },
  { key: "supplier", label: "Supplier" },
];

export default function DataSourcesPage() {
  const { refreshUser } = useAuth();
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<{
    filename: string;
    columns: string[];
    total_rows: number;
    preview_rows: Record<string, unknown>[];
  } | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [confirmReset, setConfirmReset] = useState(false);

  const { data: statusData } = useQuery<{
    has_demo_data: boolean;
    import_jobs: {
      id: string;
      filename: string;
      total_rows: number;
      imported_rows: number;
      skipped_duplicates: number;
      error_count: number;
      errors: { row?: number; sku?: string; error: string }[];
      status: string;
    }[];
  }>({
    queryKey: ["data-sources-status"],
    queryFn: () => apiFetch("/api/data-sources/status"),
  });

  const previewMutation = useMutation({
    mutationFn: (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return apiFetch<{
        filename: string;
        columns: string[];
        total_rows: number;
        preview_rows: Record<string, unknown>[];
      }>("/api/data-sources/preview", { method: "POST", body: fd });
    },
    onSuccess: (res) => {
      setPreview(res);
      const auto: Record<string, string> = {};
      const colLower = Object.fromEntries(res.columns.map((c) => [c.toLowerCase().trim(), c]));
      TARGET_FIELDS.forEach((f) => {
        if (colLower[f.key]) auto[f.key] = colLower[f.key];
      });
      setMapping(auto);
    },
    onError: (err: Error) => {
      toast({ title: "Preview failed", description: err.message, type: "error" });
    },
  });

  const importMutation = useMutation({
    mutationFn: () => {
      if (!selectedFile) throw new Error("Select a file first");
      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("column_mapping", JSON.stringify(mapping));
      return apiFetch<{ imported_rows: number; skipped_duplicates: number; error_count: number }>(
        "/api/data-sources/import/products",
        { method: "POST", body: fd }
      );
    },
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["data-sources-status"] });
      queryClient.invalidateQueries({ queryKey: ["inventory-products"] });
      toast({
        title: "Import completed",
        description: `Imported ${res.imported_rows}, skipped ${res.skipped_duplicates} duplicates, ${res.error_count} errors.`,
        type: "success",
      });
    },
    onError: (err: Error) => {
      toast({ title: "Import failed", description: err.message, type: "error" });
    },
  });

  const resetDemoMutation = useMutation({
    mutationFn: () => apiFetch("/api/data-sources/demo/reset", { method: "POST" }),
    onSuccess: async () => {
      setConfirmReset(false);
      await refreshUser();
      await queryClient.invalidateQueries();
      toast({ title: "Demo dataset reset", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Demo reset failed", description: err.message, type: "error" });
    },
  });

  const clearDemoMutation = useMutation({
    mutationFn: () => apiFetch("/api/data-sources/demo", { method: "DELETE" }),
    onSuccess: async () => {
      await refreshUser();
      await queryClient.invalidateQueries();
      toast({ title: "Demo data cleared", type: "info" });
    },
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#172033]">Data Sources & Import</h1>
          <p className="text-xs text-[#64748B] mt-1">
            Upload CSV or Excel datasets with column mapping, duplicate detection, and isolated demo management
          </p>
        </div>

        {/* Demo Environment Controls */}
        <Card className="p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="rounded-xl bg-[#F0FDFA] p-2.5 text-[#0D9488]">
              <Database className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-bold text-[#172033]">Demo Retail Dataset</h2>
                <Badge variant={statusData?.has_demo_data ? "teal" : "neutral"}>
                  {statusData?.has_demo_data ? "Active (Isolated)" : "Not Loaded"}
                </Badge>
              </div>
              <p className="text-xs text-[#64748B] mt-0.5">
                All demo records are explicitly tagged <code>is_demo=true</code> and separated from imported business records.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => setConfirmReset(true)}>
              <RefreshCw className="h-3.5 w-3.5" /> Seed / Reset Demo
            </Button>
            {statusData?.has_demo_data && (
              <Button
                variant="danger"
                size="sm"
                onClick={() => clearDemoMutation.mutate()}
                loading={clearDemoMutation.isPending}
              >
                <Trash2 className="h-3.5 w-3.5" /> Remove Demo
              </Button>
            )}
          </div>
        </Card>

        {/* CSV / Excel Upload */}
        <Card className="p-5 space-y-4">
          <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
            <FileSpreadsheet className="h-4 w-4 text-[#4F46E5]" />
            Import Products (CSV / XLSX)
          </h2>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
            <input
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={(e) => {
                const file = e.target.files?.[0] || null;
                setSelectedFile(file);
                if (file) previewMutation.mutate(file);
              }}
              className="text-xs file:mr-3 file:rounded-xl file:border-0 file:bg-[#EEF2FF] file:px-4 file:py-2 file:text-xs file:font-semibold file:text-[#4F46E5]"
            />
          </div>

          {preview && (
            <div className="space-y-4 border-t border-[#E2E8F0] pt-4">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-[#172033]">
                  Column Mapping ({preview.total_rows} rows detected in {preview.filename})
                </span>
                <Button onClick={() => importMutation.mutate()} loading={importMutation.isPending}>
                  <Upload className="h-4 w-4" /> Execute Validated Import
                </Button>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 text-xs">
                {TARGET_FIELDS.map((f) => (
                  <div key={f.key}>
                    <label className="font-medium text-[#64748B] block mb-1">{f.label}</label>
                    <select
                      value={mapping[f.key] || ""}
                      onChange={(e) => setMapping({ ...mapping, [f.key]: e.target.value })}
                      className="w-full rounded-xl border border-[#E2E8F0] px-2.5 py-1.5"
                    >
                      <option value="">-- Skip --</option>
                      {preview.columns.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>

              <div className="overflow-x-auto rounded-xl border border-[#E2E8F0]">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[#64748B]">
                    <tr>
                      {preview.columns.map((c) => (
                        <th key={c} className="px-3 py-2">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0]">
                    {preview.preview_rows.slice(0, 5).map((r, i) => (
                      <tr key={i}>
                        {preview.columns.map((c) => (
                          <td key={c} className="px-3 py-2">{String(r[c] ?? "")}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </Card>

        {/* Import History */}
        <Card className="p-5 space-y-3">
          <h2 className="text-sm font-semibold text-[#172033]">Import History & Error Reports</h2>
          <div className="space-y-2">
            {(statusData?.import_jobs || []).map((j) => (
              <div key={j.id} className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#172033]">{j.filename}</span>
                  <Badge variant={j.error_count > 0 ? "warning" : "success"}>{j.status}</Badge>
                </div>
                <div className="text-[#64748B]">
                  Total: {j.total_rows} • Imported: {j.imported_rows} • Duplicates Skipped: {j.skipped_duplicates} • Errors: {j.error_count}
                </div>
                {j.errors.length > 0 && (
                  <div className="text-[11px] text-[#DC2626]">
                    {j.errors.slice(0, 3).map((er, idx) => (
                      <div key={idx}>Row {er.row}: {er.error}</div>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {(statusData?.import_jobs || []).length === 0 && (
              <p className="text-xs text-[#64748B]">No files imported yet.</p>
            )}
          </div>
        </Card>
      </div>

      <ConfirmDialog
        open={confirmReset}
        title="Reset Demo Retail Dataset?"
        description="This clears existing demo-labelled records and re-seeds the 45-day retail dataset for your organization. Your imported non-demo records remain untouched."
        confirmLabel="Reset Demo Data"
        variant="primary"
        loading={resetDemoMutation.isPending}
        onCancel={() => setConfirmReset(false)}
        onConfirm={() => resetDemoMutation.mutate()}
      />
    </AppShell>
  );
}
