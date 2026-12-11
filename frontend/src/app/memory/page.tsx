"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  GitCompare,
  MessageSquarePlus,
  Search,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, EmptyState, Skeleton } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";

interface DemoResult {
  note: string;
  run1: {
    safety_stock_days: number;
    total_units: number;
    total_cost: number;
    items: { sku: string; product_name: string; safety_stock_units: number; recommended_reorder_qty: number }[];
  };
  feedback_applied: {
    comment: string;
    extracted_preference: { pref_key: string; pref_value: string; description: string } | null;
  };
  run2: {
    safety_stock_days: number;
    total_units: number;
    total_cost: number;
    items: { sku: string; product_name: string; safety_stock_units: number; recommended_reorder_qty: number }[];
    memories_retrieved: { id: string; memory_type: string; title: string; relevance_score: number }[];
  };
  comparison: {
    safety_stock_days_delta: number;
    total_units_delta: number;
    total_cost_delta: number;
    explanation: string;
    sku_deltas: {
      sku: string;
      product_name: string;
      run1_safety_units: number;
      run2_safety_units: number;
      run1_reorder_qty: number;
      run2_reorder_qty: number;
      qty_delta: number;
    }[];
  };
}

export default function MemoryPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const [memType, setMemType] = useState("");
  const [searchQ, setSearchQ] = useState("");
  const [feedbackDemoText, setFeedbackDemoText] = useState(
    "Maintain 10 days of safety stock instead of the default 5 days."
  );
  const [demoResult, setDemoResult] = useState<DemoResult | null>(null);

  const [prefKey, setPrefKey] = useState("safety_stock_days");
  const [prefVal, setPrefVal] = useState("10");
  const [prefDesc, setPrefDesc] = useState("Maintain 10 days of safety stock buffer.");
  const [fbComment, setFbComment] = useState("");

  const qs = new URLSearchParams({
    ...(memType ? { memory_type: memType } : {}),
    ...(searchQ.trim() ? { q: searchQ.trim() } : {}),
  }).toString();

  const { data, isLoading } = useQuery<{
    total_memories: number;
    counts_by_type: { short_term: number; long_term: number; episodic: number; feedback: number };
    memories: {
      id: string;
      memory_type: string;
      title: string;
      content: string;
      relevance_score: number | null;
      importance_score: number;
      created_at: string;
    }[];
    preferences: { id: string; category: string; pref_key: string; pref_value: string; description: string }[];
    recommendations: {
      id: string;
      run_label: string;
      title: string;
      decision_status: string;
      assumptions_json: Record<string, unknown>;
      actual_outcome: string;
    }[];
    feedback_history: {
      id: string;
      feedback_type: string;
      comment: string;
      extracted_preference_key: string | null;
      extracted_preference_value: string | null;
    }[];
  }>({
    queryKey: ["memory-overview", qs],
    queryFn: () => apiFetch(`/api/memory/overview${qs ? `?${qs}` : ""}`),
  });

  const demoMutation = useMutation({
    mutationFn: () =>
      apiFetch<DemoResult>("/api/memory/demo", {
        method: "POST",
        body: JSON.stringify({ feedback_text: feedbackDemoText }),
      }),
    onSuccess: (res) => {
      setDemoResult(res);
      queryClient.invalidateQueries({ queryKey: ["memory-overview"] });
      queryClient.invalidateQueries({ queryKey: ["inventory-forecasts"] });
      toast({
        title: "Memory Improvement Demo Completed",
        description: `Safety stock updated to ${res.run2.safety_stock_days} days (+${res.comparison.total_units_delta} units).`,
        type: "success",
      });
    },
    onError: (err: Error) => {
      toast({ title: "Demo failed", description: err.message, type: "error" });
    },
  });

  const prefMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/memory/preferences", {
        method: "POST",
        body: JSON.stringify({
          category: "inventory",
          pref_key: prefKey,
          pref_value: prefVal,
          description: prefDesc,
        }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["memory-overview"] });
      queryClient.invalidateQueries({ queryKey: ["inventory-forecasts"] });
      toast({ title: "Business preference saved to Long-Term Memory", type: "success" });
    },
  });

  const fbMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/feedback", {
        method: "POST",
        body: JSON.stringify({ feedback_type: "CORRECTION", comment: fbComment }),
      }),
    onSuccess: () => {
      setFbComment("");
      queryClient.invalidateQueries({ queryKey: ["memory-overview"] });
      toast({ title: "Feedback persisted to Memory", type: "success" });
    },
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-[#172033]">Agent Memory Center</h1>
            <p className="text-xs text-[#64748B] mt-1">
              Persistent Short-Term, Long-Term, Episodic & Feedback Memory — turning manager corrections into improved future decisions
            </p>
          </div>
          <Badge variant="indigo">Vector + Preference Retrieval</Badge>
        </div>

        {/* Memory KPIs */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Total Stored Memories</div>
            <div className="mt-1 text-2xl font-bold text-[#172033]">{data?.total_memories ?? 0}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Long-Term Policies</div>
            <div className="mt-1 text-2xl font-bold text-[#4F46E5]">{data?.counts_by_type.long_term ?? 0}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Episodic Runs</div>
            <div className="mt-1 text-2xl font-bold text-[#0D9488]">{data?.counts_by_type.episodic ?? 0}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Feedback Memories</div>
            <div className="mt-1 text-2xl font-bold text-[#D97706]">{data?.counts_by_type.feedback ?? 0}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-[#64748B]">Short-Term Context</div>
            <div className="mt-1 text-2xl font-bold text-[#172033]">{data?.counts_by_type.short_term ?? 0}</div>
          </Card>
        </div>

        {/* Critical Demonstration Feature: RUN 01 vs RUN 02 */}
        <Card className="p-6 border-[#C7D2FE] space-y-5">
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <GitCompare className="h-5 w-5 text-[#4F46E5]" />
                <h2 className="text-base font-bold text-[#172033]">
                  Memory Improvement Demo: Run 01 vs Run 02
                </h2>
              </div>
              <p className="text-xs text-[#64748B] mt-1">
                Demonstrates real improvement across runs by persisting manager feedback into Business Preferences & Long-Term Memory (without claiming model retraining).
              </p>
            </div>
            <Button onClick={() => demoMutation.mutate()} loading={demoMutation.isPending}>
              <Sparkles className="h-4 w-4" />
              Execute Run 01 → Feedback → Run 02
            </Button>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5 text-xs">
            <span className="font-semibold text-[#172033] shrink-0">Manager Feedback Input:</span>
            <input
              value={feedbackDemoText}
              onChange={(e) => setFeedbackDemoText(e.target.value)}
              className="flex-1 rounded-lg border border-[#E2E8F0] bg-white px-3 py-1.5 text-xs"
            />
          </div>

          {demoResult && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {/* RUN 01 */}
                <div className="rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC] p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <Badge variant="neutral">RUN 01 — Baseline</Badge>
                    <span className="text-xs font-semibold text-[#64748B]">
                      Safety Stock: {demoResult.run1.safety_stock_days} days
                    </span>
                  </div>
                  <div className="text-xl font-bold text-[#172033]">
                    {demoResult.run1.total_units} units • ${demoResult.run1.total_cost.toLocaleString()}
                  </div>
                  <p className="text-xs text-[#64748B]">
                    Generated using default system policy ({demoResult.run1.safety_stock_days}-day buffer).
                  </p>
                </div>

                {/* RUN 02 */}
                <div className="rounded-2xl border border-[#C7D2FE] bg-[#EEF2FF]/60 p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <Badge variant="indigo">RUN 02 — Memory-Guided</Badge>
                    <span className="text-xs font-semibold text-[#4F46E5]">
                      Safety Stock: {demoResult.run2.safety_stock_days} days
                    </span>
                  </div>
                  <div className="text-xl font-bold text-[#172033]">
                    {demoResult.run2.total_units} units • ${demoResult.run2.total_cost.toLocaleString()}
                    <span className="ml-2 text-xs font-semibold text-[#16A34A]">
                      (+{demoResult.comparison.total_units_delta} units)
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {demoResult.run2.memories_retrieved.map((m) => (
                      <Badge key={m.id} variant="teal">
                        Retrieved: {m.title} ({Math.round(m.relevance_score * 100)}%)
                      </Badge>
                    ))}
                  </div>
                </div>
              </div>

              <div className="rounded-xl border border-[#BBF7D0] bg-[#F0FDF4] p-4 text-xs text-[#166534] space-y-1">
                <div className="font-semibold flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4" /> What Changed & Why
                </div>
                <p>{demoResult.comparison.explanation}</p>
                <p className="text-[11px] opacity-80">{demoResult.note}</p>
              </div>

              <div className="overflow-x-auto rounded-xl border border-[#E2E8F0]">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[#64748B]">
                    <tr>
                      <th className="px-3 py-2.5">Product</th>
                      <th className="px-3 py-2.5">Run 01 Safety</th>
                      <th className="px-3 py-2.5">Run 02 Safety</th>
                      <th className="px-3 py-2.5">Run 01 Reorder</th>
                      <th className="px-3 py-2.5">Run 02 Reorder</th>
                      <th className="px-3 py-2.5">Delta</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0] bg-white">
                    {demoResult.comparison.sku_deltas.map((d) => (
                      <tr key={d.sku}>
                        <td className="px-3 py-2 font-medium">
                          {d.product_name} <span className="text-[#64748B]">({d.sku})</span>
                        </td>
                        <td className="px-3 py-2">{d.run1_safety_units}</td>
                        <td className="px-3 py-2 font-semibold text-[#4F46E5]">{d.run2_safety_units}</td>
                        <td className="px-3 py-2">{d.run1_reorder_qty}</td>
                        <td className="px-3 py-2 font-semibold">{d.run2_reorder_qty}</td>
                        <td className="px-3 py-2 font-bold text-[#16A34A]">
                          {d.qty_delta >= 0 ? `+${d.qty_delta}` : d.qty_delta}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </Card>

        {/* Preferences + Submit Feedback */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card className="p-5 space-y-4">
            <h2 className="text-sm font-semibold text-[#172033]">Active Business Preferences</h2>
            <div className="space-y-2">
              {(data?.preferences || []).map((p) => (
                <div
                  key={p.id}
                  className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3 flex items-center justify-between text-xs"
                >
                  <div>
                    <div className="font-semibold text-[#172033]">
                      {p.pref_key} = <span className="text-[#4F46E5]">{p.pref_value}</span>
                    </div>
                    <div className="text-[#64748B]">{p.description}</div>
                  </div>
                  <Badge variant="indigo">{p.category}</Badge>
                </div>
              ))}
            </div>
            <div className="border-t border-[#E2E8F0] pt-3 grid grid-cols-3 gap-2 text-xs">
              <input
                value={prefKey}
                onChange={(e) => setPrefKey(e.target.value)}
                placeholder="Key"
                className="rounded-xl border border-[#E2E8F0] px-2.5 py-1.5"
              />
              <input
                value={prefVal}
                onChange={(e) => setPrefVal(e.target.value)}
                placeholder="Value"
                className="rounded-xl border border-[#E2E8F0] px-2.5 py-1.5"
              />
              <Button size="sm" onClick={() => prefMutation.mutate()} loading={prefMutation.isPending}>
                Save Policy
              </Button>
            </div>
          </Card>

          <Card className="p-5 space-y-4">
            <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
              <MessageSquarePlus className="h-4 w-4 text-[#0D9488]" />
              Submit Operational Feedback
            </h2>
            <div className="flex gap-2">
              <input
                value={fbComment}
                onChange={(e) => setFbComment(e.target.value)}
                placeholder='e.g. "Maintain 12 days of safety stock for peak season."'
                className="flex-1 rounded-xl border border-[#E2E8F0] px-3 py-2 text-xs"
              />
              <Button
                variant="secondary"
                disabled={!fbComment.trim()}
                onClick={() => fbMutation.mutate()}
                loading={fbMutation.isPending}
              >
                Save <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </div>
            <div className="space-y-2 max-h-48 overflow-y-auto">
              {(data?.feedback_history || []).map((f) => (
                <div key={f.id} className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-xs">
                  <div className="flex items-center justify-between">
                    <Badge variant="warning">{f.feedback_type}</Badge>
                    {f.extracted_preference_key && (
                      <Badge variant="success">
                        Extracted: {f.extracted_preference_key}={f.extracted_preference_value}
                      </Badge>
                    )}
                  </div>
                  <p className="mt-1.5 text-[#172033]">{f.comment}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* Semantic Memory Browser */}
        <Card className="p-5 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
              <BrainCircuit className="h-4 w-4 text-[#4F46E5]" />
              Persistent Memory Store & Semantic Search
            </h2>
            <div className="flex items-center gap-2">
              <div className="relative">
                <Search className="h-3.5 w-3.5 text-[#64748B] absolute left-3 top-2.5" />
                <input
                  value={searchQ}
                  onChange={(e) => setSearchQ(e.target.value)}
                  placeholder="Semantic memory search..."
                  className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] pl-8 pr-3 py-1.5 text-xs"
                />
              </div>
              <select
                value={memType}
                onChange={(e) => setMemType(e.target.value)}
                className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-1.5 text-xs"
              >
                <option value="">All Memory Types</option>
                <option value="long_term">Long-Term</option>
                <option value="episodic">Episodic</option>
                <option value="feedback">Feedback</option>
                <option value="short_term">Short-Term</option>
              </select>
            </div>
          </div>

          {isLoading ? (
            <Skeleton className="h-32 w-full" />
          ) : !data || data.memories.length === 0 ? (
            <EmptyState
              title="No memories stored yet"
              description="Run the Memory Improvement Demo above, submit feedback, or ask the AI Analyst to start building organizational memory."
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {data.memories.map((m) => (
                <div key={m.id} className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <Badge
                      variant={
                        m.memory_type === "long_term"
                          ? "indigo"
                          : m.memory_type === "feedback"
                          ? "warning"
                          : "teal"
                      }
                    >
                      {m.memory_type}
                    </Badge>
                    {m.relevance_score !== null && (
                      <span className="text-[11px] font-semibold text-[#4F46E5]">
                        Relevance: {Math.round(m.relevance_score * 100)}%
                      </span>
                    )}
                  </div>
                  <div className="text-xs font-bold text-[#172033]">{m.title}</div>
                  <p className="text-xs text-[#64748B] leading-relaxed">{m.content}</p>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
