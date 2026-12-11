"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, ClipboardCheck, Plus, Send, Truck, X } from "lucide-react";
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

interface PurchaseOrder {
  id: string;
  po_number: string;
  supplier_name: string;
  warehouse_name: string;
  status: string;
  subtotal: number;
  tax_amount: number;
  total_amount: number;
  ai_generated: boolean;
  ai_rationale: string;
  is_demo: boolean;
  created_at: string;
  items: { id: string; product_name: string; sku: string; quantity: number; unit_cost: number; line_total: number }[];
}

const STATUS_TABS = ["All", "Draft", "Pending Approval", "Approved", "Sent", "Received", "Rejected"];

export default function OrdersPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const [statusFilter, setStatusFilter] = useState("All");
  const [createOpen, setCreateOpen] = useState(false);
  const [confirmAction, setConfirmAction] = useState<{
    po: PurchaseOrder;
    action: "approve" | "reject" | "send" | "receive";
  } | null>(null);
  const [decisionComment, setDecisionComment] = useState("");

  const [supplierId, setSupplierId] = useState("");
  const [productId, setProductId] = useState("");
  const [quantity, setQuantity] = useState("50");
  const [submitNow, setSubmitNow] = useState(true);

  const { data: orders = [], isLoading } = useQuery<PurchaseOrder[]>({
    queryKey: ["purchase-orders", statusFilter],
    queryFn: () =>
      apiFetch(
        statusFilter === "All"
          ? "/api/orders"
          : `/api/orders?status_filter=${encodeURIComponent(statusFilter)}`
      ),
  });

  const { data: suppliers = [] } = useQuery<{ id: string; name: string }[]>({
    queryKey: ["inventory-suppliers"],
    queryFn: () => apiFetch("/api/inventory/suppliers"),
  });

  const { data: productsRes } = useQuery<{ items: { id: string; name: string; sku: string; purchase_price: number }[] }>({
    queryKey: ["inventory-products-all"],
    queryFn: () => apiFetch("/api/inventory/products?page_size=100"),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/orders", {
        method: "POST",
        body: JSON.stringify({
          supplier_id: supplierId || suppliers[0]?.id,
          items: [{ product_id: productId || productsRes?.items[0]?.id, quantity: Number(quantity) || 25 }],
          submit_for_approval: submitNow,
        }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["purchase-orders"] });
      setCreateOpen(false);
      toast({ title: "Purchase Order created", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Failed to create PO", description: err.message, type: "error" });
    },
  });

  const actionMutation = useMutation({
    mutationFn: ({ poId, action, comment }: { poId: string; action: string; comment: string }) => {
      const body = action === "approve" || action === "reject" ? JSON.stringify({ comment }) : undefined;
      return apiFetch(`/api/orders/${poId}/${action}`, {
        method: "POST",
        body,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["purchase-orders"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setConfirmAction(null);
      setDecisionComment("");
      toast({ title: "Purchase Order updated", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Action failed", description: err.message, type: "error" });
    },
  });

  const badgeVariant = (st: string) => {
    if (st === "Approved" || st === "Received") return "success";
    if (st === "Pending Approval") return "warning";
    if (st === "Rejected" || st === "Cancelled") return "danger";
    if (st === "Sent") return "indigo";
    return "neutral";
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-[#172033]">
              Purchase Orders & Approvals
            </h1>
            <p className="text-xs text-[#64748B] mt-1">
              Human-in-the-loop authorization gate — AI drafts replenishment orders, authorized humans approve before dispatch
            </p>
          </div>
          <Button onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" />
            New Purchase Order
          </Button>
        </div>

        <div className="flex flex-wrap gap-1.5 rounded-xl border border-[#E2E8F0] bg-white p-1 w-fit">
          {STATUS_TABS.map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                statusFilter === s ? "bg-[#4F46E5] text-white" : "text-[#64748B] hover:text-[#172033]"
              }`}
            >
              {s}
            </button>
          ))}
        </div>

        {isLoading ? (
          <Skeleton className="h-48 w-full" />
        ) : orders.length === 0 ? (
          <EmptyState
            icon={<ClipboardCheck className="h-5 w-5" />}
            title="No purchase orders found"
            description="Create a manual purchase order or draft one automatically from Stockout Predictions in Inventory Intelligence."
          />
        ) : (
          <div className="space-y-4">
            {orders.map((po) => (
              <Card key={po.id} className="p-5">
                <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <Link
                        href={`/orders/${po.id}`}
                        className="text-sm font-bold text-[#172033] hover:text-[#4F46E5]"
                      >
                        {po.po_number}
                      </Link>
                      <Badge variant={badgeVariant(po.status)}>{po.status}</Badge>
                      {po.ai_generated && <Badge variant="indigo">AI Recommended</Badge>}
                      {po.is_demo && <Badge variant="teal">Demo</Badge>}
                    </div>
                    <p className="text-xs text-[#64748B]">
                      Supplier: <strong className="text-[#172033]">{po.supplier_name}</strong> • Warehouse:{" "}
                      {po.warehouse_name} • {po.items.length} line item(s)
                    </p>
                    {po.ai_rationale && (
                      <p className="text-xs text-[#4F46E5] bg-[#EEF2FF]/70 rounded-lg px-2.5 py-1.5 mt-1">
                        {po.ai_rationale}
                      </p>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-3">
                    <div className="text-right mr-2">
                      <div className="text-xs text-[#64748B]">Total (incl. tax)</div>
                      <div className="text-base font-bold text-[#172033]">
                        ${po.total_amount.toLocaleString()}
                      </div>
                    </div>

                    {po.status === "Draft" && (
                      <Button
                        size="sm"
                        onClick={() =>
                          actionMutation.mutate({ poId: po.id, action: "submit", comment: "" })
                        }
                      >
                        Submit for Approval
                      </Button>
                    )}
                    {po.status === "Pending Approval" && (
                      <>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => setConfirmAction({ po, action: "approve" })}
                        >
                          <Check className="h-3.5 w-3.5" /> Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => setConfirmAction({ po, action: "reject" })}
                        >
                          <X className="h-3.5 w-3.5" /> Reject
                        </Button>
                      </>
                    )}
                    {po.status === "Approved" && (
                      <Button
                        size="sm"
                        onClick={() => setConfirmAction({ po, action: "send" })}
                      >
                        <Send className="h-3.5 w-3.5" /> Send to Supplier
                      </Button>
                    )}
                    {(po.status === "Approved" || po.status === "Sent") && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => setConfirmAction({ po, action: "receive" })}
                      >
                        <Truck className="h-3.5 w-3.5" /> Mark Received
                      </Button>
                    )}
                    <Link href={`/orders/${po.id}`}>
                      <Button size="sm" variant="ghost">
                        Details
                      </Button>
                    </Link>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Create PO Modal */}
      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#172033]/30 p-4">
          <Card className="w-full max-w-md p-6 space-y-4">
            <h2 className="text-base font-bold text-[#172033]">Create Purchase Order</h2>
            <div className="space-y-3 text-xs">
              <div>
                <label className="font-semibold block mb-1">Supplier</label>
                <select
                  value={supplierId || suppliers[0]?.id || ""}
                  onChange={(e) => setSupplierId(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                >
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Product</label>
                <select
                  value={productId || productsRes?.items[0]?.id || ""}
                  onChange={(e) => setProductId(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                >
                  {(productsRes?.items || []).map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.sku}) — ${p.purchase_price}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Quantity</label>
                <input
                  type="number"
                  min="1"
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={submitNow}
                  onChange={(e) => setSubmitNow(e.target.checked)}
                />
                <span>Submit immediately for Approval</span>
              </label>
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setCreateOpen(false)}>
                Cancel
              </Button>
              <Button onClick={() => createMutation.mutate()} loading={createMutation.isPending}>
                Create PO
              </Button>
            </div>
          </Card>
        </div>
      )}

      {/* Confirmation Dialog */}
      {confirmAction && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#172033]/30 p-4">
          <Card className="w-full max-w-md p-6 space-y-4">
            <h3 className="text-base font-bold text-[#172033] capitalize">
              Confirm {confirmAction.action} — {confirmAction.po.po_number}
            </h3>
            <p className="text-xs text-[#64748B]">
              {confirmAction.action === "approve" &&
                `Approving authorizes $${confirmAction.po.total_amount.toLocaleString()} to ${confirmAction.po.supplier_name}.`}
              {confirmAction.action === "reject" &&
                "Rejecting closes this order and records your reason into Agent Feedback Memory."}
              {confirmAction.action === "send" &&
                "Marks this approved purchase order as dispatched to the supplier."}
              {confirmAction.action === "receive" &&
                "Receiving immediately increments warehouse inventory stock levels and logs stock movements."}
            </p>
            {(confirmAction.action === "approve" || confirmAction.action === "reject") && (
              <textarea
                rows={2}
                placeholder="Optional approval/rejection note..."
                value={decisionComment}
                onChange={(e) => setDecisionComment(e.target.value)}
                className="w-full rounded-xl border border-[#E2E8F0] p-2.5 text-xs"
              />
            )}
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setConfirmAction(null)}>
                Cancel
              </Button>
              <Button
                variant={confirmAction.action === "reject" ? "danger" : "primary"}
                loading={actionMutation.isPending}
                onClick={() =>
                  actionMutation.mutate({
                    poId: confirmAction.po.id,
                    action: confirmAction.action,
                    comment: decisionComment,
                  })
                }
              >
                Confirm {confirmAction.action}
              </Button>
            </div>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
