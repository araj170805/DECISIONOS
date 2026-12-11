"use client";

import React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Check, History, Send, Truck, X } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, ErrorState, Skeleton } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";

export default function OrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const { data: po, isLoading, error } = useQuery<{
    id: string;
    po_number: string;
    supplier_name: string;
    warehouse_name: string;
    status: string;
    subtotal: number;
    tax_rate: number;
    tax_amount: number;
    total_amount: number;
    ai_generated: boolean;
    ai_rationale: string;
    notes: string;
    items: { id: string; product_name: string; sku: string; quantity: number; unit_cost: number; line_total: number }[];
    approval_history: { id: string; action: string; actor_name: string; comment: string; created_at: string }[];
  }>({
    queryKey: ["purchase-order", id],
    queryFn: () => apiFetch(`/api/orders/${id}`),
  });

  const actionMutation = useMutation({
    mutationFn: (action: string) =>
      apiFetch(`/api/orders/${id}/${action}`, {
        method: "POST",
        body: action === "approve" || action === "reject" ? JSON.stringify({ comment: "" }) : undefined,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["purchase-order", id] });
      toast({ title: "Purchase order status updated", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Action failed", description: err.message, type: "error" });
    },
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <Link href="/orders" className="inline-flex items-center gap-1.5 text-xs font-medium text-[#4F46E5] hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Purchase Orders
        </Link>

        {isLoading && <Skeleton className="h-64 w-full" />}
        {error && <ErrorState message={(error as Error).message} />}

        {po && (
          <>
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div>
                <div className="flex items-center gap-2.5">
                  <h1 className="text-2xl font-bold text-[#172033]">{po.po_number}</h1>
                  <Badge variant={po.status === "Approved" || po.status === "Received" ? "success" : "warning"}>
                    {po.status}
                  </Badge>
                  {po.ai_generated && <Badge variant="indigo">AI Generated</Badge>}
                </div>
                <p className="text-xs text-[#64748B] mt-1">
                  Supplier: {po.supplier_name} • Destination: {po.warehouse_name}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {po.status === "Pending Approval" && (
                  <>
                    <Button variant="secondary" onClick={() => actionMutation.mutate("approve")}>
                      <Check className="h-4 w-4" /> Approve
                    </Button>
                    <Button variant="danger" onClick={() => actionMutation.mutate("reject")}>
                      <X className="h-4 w-4" /> Reject
                    </Button>
                  </>
                )}
                {po.status === "Approved" && (
                  <Button onClick={() => actionMutation.mutate("send")}>
                    <Send className="h-4 w-4" /> Send to Supplier
                  </Button>
                )}
                {(po.status === "Approved" || po.status === "Sent") && (
                  <Button variant="outline" onClick={() => actionMutation.mutate("receive")}>
                    <Truck className="h-4 w-4" /> Mark Received
                  </Button>
                )}
              </div>
            </div>

            {po.ai_rationale && (
              <Card className="p-4 border-[#C7D2FE] bg-[#EEF2FF]/50">
                <div className="text-xs font-semibold text-[#4F46E5] mb-1">Agent Rationale</div>
                <p className="text-xs text-[#172033]">{po.ai_rationale}</p>
              </Card>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <Card className="p-5 lg:col-span-2">
                <h2 className="text-sm font-semibold text-[#172033] mb-3">Order Line Items</h2>
                <table className="min-w-full text-left text-xs">
                  <thead className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-[#64748B]">
                    <tr>
                      <th className="px-3 py-2">Product</th>
                      <th className="px-3 py-2">Quantity</th>
                      <th className="px-3 py-2">Unit Cost</th>
                      <th className="px-3 py-2 text-right">Line Total</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0]">
                    {po.items.map((item) => (
                      <tr key={item.id}>
                        <td className="px-3 py-2.5 font-medium">
                          {item.product_name} <span className="text-[#64748B]">({item.sku})</span>
                        </td>
                        <td className="px-3 py-2.5">{item.quantity}</td>
                        <td className="px-3 py-2.5">${item.unit_cost.toFixed(2)}</td>
                        <td className="px-3 py-2.5 text-right font-semibold">${item.line_total.toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <div className="mt-4 border-t border-[#E2E8F0] pt-3 space-y-1 text-xs text-right">
                  <div className="text-[#64748B]">Subtotal: ${po.subtotal.toLocaleString()}</div>
                  <div className="text-[#64748B]">
                    Tax ({(po.tax_rate * 100).toFixed(1)}%): ${po.tax_amount.toLocaleString()}
                  </div>
                  <div className="text-base font-bold text-[#172033]">
                    Total: ${po.total_amount.toLocaleString()}
                  </div>
                </div>
              </Card>

              <Card className="p-5 space-y-3">
                <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
                  <History className="h-4 w-4 text-[#4F46E5]" /> Approval Audit Trail
                </h2>
                <div className="space-y-3">
                  {po.approval_history.map((h) => (
                    <div key={h.id} className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-xs">
                      <div className="flex items-center justify-between">
                        <Badge variant={h.action === "APPROVED" ? "success" : h.action === "REJECTED" ? "danger" : "neutral"}>
                          {h.action}
                        </Badge>
                        <span className="text-[11px] text-[#64748B]">{h.actor_name}</span>
                      </div>
                      <p className="mt-1.5 text-[#172033]">{h.comment}</p>
                    </div>
                  ))}
                  {po.approval_history.length === 0 && (
                    <p className="text-xs text-[#64748B]">No approval events recorded yet.</p>
                  )}
                </div>
              </Card>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
