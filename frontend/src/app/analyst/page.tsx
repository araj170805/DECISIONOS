"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bookmark,
  CheckCircle2,
  Code2,
  Database,
  Download,
  History,
  Loader2,
  MessageSquarePlus,
  Play,
  Send,
  ShieldCheck,
  Sparkles,
  Table2,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ChartConfig, DynamicChart } from "@/components/DynamicChart";
import { Badge, Button, Card } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { ApiError, apiFetch } from "@/lib/api";

interface AnalystMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sql_query?: string | null;
  chart_config?: ChartConfig | null;
  data_preview?: Record<string, unknown>[] | null;
  provenance?: Record<string, unknown> | null;
  execution_steps?: { step_name: string; agent_name: string; status: string }[] | null;
  created_at?: string;
}

const SUGGESTED_QUESTIONS = [
  "What were our top five selling products this month?",
  "Compare revenue between the previous two months.",
  "Which product has the highest profit margin?",
  "Show sales performance by warehouse.",
  "Why did revenue decline or spike this week?",
  "Which products have critical stockout risk?",
];

function AnalystWorkspaceInner() {
  const searchParams = useSearchParams();
  const initialQ = searchParams.get("q") || "";
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [selectedMsg, setSelectedMsg] = useState<AnalystMessage | null>(null);
  const [showTableFor, setShowTableFor] = useState<Record<string, boolean>>({});
  const [input, setInput] = useState(initialQ);

  const exportCsv = (rows: Record<string, unknown>[], filename = "decisionos-analysis.csv") => {
    if (!rows.length) return;
    const cols = Object.keys(rows[0]);
    const csvLines = [
      cols.join(","),
      ...rows.map((r) =>
        cols
          .map((c) => {
            const val = String(r[c] ?? "").replace(/"/g, '""');
            return `"${val}"`;
          })
          .join(",")
      ),
    ];
    const blob = new Blob([csvLines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const { data: statusData } = useQuery<{
    llm_configured: boolean;
    active_provider: string | null;
    schema_summary: string;
    templates: { key: string; title: string; question: string }[];
  }>({
    queryKey: ["analyst-status"],
    queryFn: () => apiFetch("/api/analyst/status"),
  });

  const { data: conversations = [] } = useQuery<
    { id: string; title: string; updated_at: string }[]
  >({
    queryKey: ["analyst-conversations"],
    queryFn: () => apiFetch("/api/analyst/conversations"),
  });

  const { data: savedQueries = [] } = useQuery<
    { id: string; title: string; question: string; sql_query: string }[]
  >({
    queryKey: ["analyst-saved-queries"],
    queryFn: () => apiFetch("/api/analyst/saved-queries"),
  });

  const { data: convDetail } = useQuery<{ id: string; title: string; messages: AnalystMessage[] }>({
    queryKey: ["analyst-conversation", activeConvId],
    queryFn: () => apiFetch(`/api/analyst/conversations/${activeConvId}`),
    enabled: Boolean(activeConvId),
  });

  useEffect(() => {
    if (convDetail?.messages?.length) {
      const lastAssistant = [...convDetail.messages].reverse().find((m) => m.role === "assistant");
      if (lastAssistant) setSelectedMsg(lastAssistant);
    }
  }, [convDetail]);

  const askMutation = useMutation({
    mutationFn: (question: string) =>
      apiFetch<{ conversation_id: string; message: AnalystMessage }>("/api/analyst/query", {
        method: "POST",
        body: JSON.stringify({ question, conversation_id: activeConvId }),
      }),
    onSuccess: async (res) => {
      setActiveConvId(res.conversation_id);
      setSelectedMsg(res.message);
      setInput("");
      await queryClient.invalidateQueries({ queryKey: ["analyst-conversations"] });
      await queryClient.invalidateQueries({ queryKey: ["analyst-conversation", res.conversation_id] });
    },
    onError: (err: unknown) => {
      const msg = err instanceof ApiError ? err.message : "Query failed";
      toast({ title: "AI Analyst", description: msg, type: "error" });
    },
  });

  const templateMutation = useMutation({
    mutationFn: (templateKey: string) =>
      apiFetch<{ conversation_id: string; message: AnalystMessage }>(
        `/api/analyst/templates/${templateKey}${activeConvId ? `?conversation_id=${activeConvId}` : ""}`,
        { method: "POST" }
      ),
    onSuccess: async (res) => {
      setActiveConvId(res.conversation_id);
      setSelectedMsg(res.message);
      await queryClient.invalidateQueries({ queryKey: ["analyst-conversations"] });
      await queryClient.invalidateQueries({ queryKey: ["analyst-conversation", res.conversation_id] });
      toast({ title: "Executed verified SQL template", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Template failed", description: err.message, type: "error" });
    },
  });

  const saveQueryMutation = useMutation({
    mutationFn: (msg: AnalystMessage) =>
      apiFetch("/api/analyst/saved-queries", {
        method: "POST",
        body: JSON.stringify({
          title: msg.chart_config?.title || "Saved Analysis",
          question: msg.content.slice(0, 160),
          sql_query: msg.sql_query || "",
        }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["analyst-saved-queries"] });
      toast({ title: "Query saved to workspace", type: "success" });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || askMutation.isPending) return;
    askMutation.mutate(input.trim());
  };

  const messages = convDetail?.messages || [];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      {/* LEFT SIDEBAR: History, Saved Queries, Verified Templates */}
      <Card className="lg:col-span-3 p-4 space-y-5">
        <Button
          variant="outline"
          className="w-full justify-start"
          onClick={() => {
            setActiveConvId(null);
            setSelectedMsg(null);
          }}
        >
          <MessageSquarePlus className="h-4 w-4 text-[#4F46E5]" />
          New Conversation
        </Button>

        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[#64748B] uppercase tracking-wider mb-2">
            <History className="h-3.5 w-3.5" />
            Conversation History
          </div>
          <div className="space-y-1 max-h-48 overflow-y-auto">
            {conversations.map((c) => (
              <button
                key={c.id}
                onClick={() => setActiveConvId(c.id)}
                className={`w-full text-left rounded-xl px-3 py-2 text-xs transition-colors truncate ${
                  activeConvId === c.id
                    ? "bg-[#EEF2FF] text-[#4F46E5] font-semibold"
                    : "text-[#172033] hover:bg-[#F8FAFC]"
                }`}
              >
                {c.title}
              </button>
            ))}
            {conversations.length === 0 && (
              <p className="text-xs text-[#64748B] px-2 py-1">No conversations yet.</p>
            )}
          </div>
        </div>

        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[#64748B] uppercase tracking-wider mb-2">
            <Play className="h-3.5 w-3.5" />
            Verified SQL Analyses
          </div>
          <div className="space-y-1.5">
            {(statusData?.templates || []).map((t) => (
              <button
                key={t.key}
                onClick={() => templateMutation.mutate(t.key)}
                disabled={templateMutation.isPending}
                className="w-full text-left rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] hover:bg-[#EEF2FF] hover:border-[#C7D2FE] px-3 py-2 text-xs text-[#172033] transition-colors"
              >
                <div className="font-medium">{t.title}</div>
                <div className="text-[11px] text-[#64748B] truncate">{t.question}</div>
              </button>
            ))}
          </div>
        </div>

        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[#64748B] uppercase tracking-wider mb-2">
            <Bookmark className="h-3.5 w-3.5" />
            Saved Queries ({savedQueries.length})
          </div>
          <div className="space-y-1 max-h-36 overflow-y-auto">
            {savedQueries.map((sq) => (
              <button
                key={sq.id}
                onClick={() => setInput(sq.question)}
                className="w-full text-left rounded-xl px-3 py-1.5 text-xs text-[#172033] hover:bg-[#F8FAFC] truncate"
              >
                {sq.title}
              </button>
            ))}
          </div>
        </div>
      </Card>

      {/* MAIN AREA: Conversation & Charts */}
      <Card className="lg:col-span-6 p-5 flex flex-col min-h-[720px]">
        <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-3 mb-4">
          <div>
            <h1 className="text-base font-bold text-[#172033] flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[#4F46E5]" />
              AI Data Analyst Workspace
            </h1>
            <p className="text-xs text-[#64748B]">
              Safe Text-to-SQL • Read-Only DB Execution • Pandas & Recharts
            </p>
          </div>
          {statusData?.llm_configured ? (
            <Badge variant="success">LLM: {statusData.active_provider}</Badge>
          ) : (
            <Badge variant="warning">LLM Key Not Configured</Badge>
          )}
        </div>

        {statusData && !statusData.llm_configured && (
          <div className="mb-4 rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-3.5 flex items-start gap-2.5 text-xs text-[#92400E]">
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-[#D97706]" />
            <div>
              <span className="font-semibold">LLM API Key Required for Natural-Language SQL Generation.</span>{" "}
              Add <code className="font-mono">GOOGLE_API_KEY</code> or{" "}
              <code className="font-mono">OPENAI_API_KEY</code> in <code className="font-mono">.env</code> (check{" "}
              <Link href="/settings/integrations" className="underline font-semibold">
                Settings → Integrations
              </Link>
              ). Meanwhile, you can run the <strong>Verified SQL Analyses</strong> on the left to execute real DB + Pandas + Recharts queries!
            </div>
          </div>
        )}

        {/* Messages Feed */}
        <div className="flex-1 space-y-4 overflow-y-auto pr-1">
          {messages.length === 0 && (
            <div className="py-8 space-y-4">
              <div className="text-center">
                <p className="text-sm font-semibold text-[#172033]">Ask a business question in plain English</p>
                <p className="text-xs text-[#64748B] mt-1">
                  The Orchestrator, Memory, and Data Analyst agents validate SQL against your schema and build charts from real records.
                </p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    onClick={() => setInput(q)}
                    className="text-left rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] hover:bg-[#EEF2FF] hover:border-[#C7D2FE] px-3 py-2.5 text-xs text-[#172033] transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) => (
            <div
              key={m.id}
              onClick={() => m.role === "assistant" && setSelectedMsg(m)}
              className={`rounded-2xl p-4 ${
                m.role === "user"
                  ? "bg-[#EEF2FF] border border-[#C7D2FE] ml-8"
                  : "bg-[#F8FAFC] border border-[#E2E8F0] mr-2 cursor-pointer hover:border-[#CBD5E1]"
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
                  {m.role === "user" ? "You" : "DecisionOS Analyst"}
                </span>
                {m.role === "assistant" && m.sql_query && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      saveQueryMutation.mutate(m);
                    }}
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-[#4F46E5] hover:underline"
                  >
                    <Bookmark className="h-3 w-3" /> Save
                  </button>
                )}
              </div>

              {m.execution_steps && m.execution_steps.length > 0 && (
                <div className="mb-3 flex flex-wrap items-center gap-1.5">
                  {m.execution_steps.map((st, idx) => (
                    <span
                      key={idx}
                      className="inline-flex items-center gap-1 rounded-full bg-white border border-[#E2E8F0] px-2 py-0.5 text-[10px] font-medium text-[#172033]"
                    >
                      <CheckCircle2
                        className={`h-3 w-3 ${
                          st.status === "FAILED" ? "text-[#DC2626]" : "text-[#16A34A]"
                        }`}
                      />
                      {st.step_name}
                    </span>
                  ))}
                </div>
              )}

              <p className="text-sm text-[#172033] whitespace-pre-wrap leading-relaxed">{m.content}</p>

              {m.chart_config && (
                <div className="mt-4 rounded-xl border border-[#E2E8F0] bg-white p-4 space-y-3">
                  <div className="flex items-center justify-end gap-2">
                    {m.data_preview && m.data_preview.length > 0 && (
                      <>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setShowTableFor((prev) => ({ ...prev, [m.id]: !prev[m.id] }));
                          }}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#E2E8F0] px-2.5 py-1 text-[11px] font-medium text-[#172033] hover:bg-[#F8FAFC]"
                        >
                          <Table2 className="h-3 w-3" />
                          {showTableFor[m.id] ? "Show Chart" : "View Table"}
                        </button>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            exportCsv(m.data_preview || []);
                          }}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#E2E8F0] px-2.5 py-1 text-[11px] font-medium text-[#172033] hover:bg-[#F8FAFC]"
                        >
                          <Download className="h-3 w-3" />
                          Export CSV
                        </button>
                      </>
                    )}
                  </div>
                  <DynamicChart
                    config={
                      showTableFor[m.id] && m.data_preview
                        ? { ...m.chart_config, type: "table", data: m.data_preview }
                        : m.chart_config
                    }
                  />
                </div>
              )}
            </div>
          ))}

          {(askMutation.isPending || templateMutation.isPending) && (
            <div className="rounded-2xl border border-[#C7D2FE] bg-[#EEF2FF]/60 p-4 flex items-center gap-3 text-xs text-[#4F46E5]">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>
                Executing LangGraph workflow (Orchestrator → Memory → Read-Only SQL → Pandas Analysis)...
              </span>
            </div>
          )}
        </div>

        {/* Input Bar */}
        <form onSubmit={handleSubmit} className="mt-4 pt-3 border-t border-[#E2E8F0] flex items-center gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about sales, margins, warehouses, or stockouts..."
            className="flex-1 rounded-xl border border-[#E2E8F0] bg-white px-3.5 py-2.5 text-sm text-[#172033] focus:border-[#4F46E5] focus:outline-none"
          />
          <Button type="submit" loading={askMutation.isPending}>
            <Send className="h-4 w-4" />
            Ask
          </Button>
        </form>
      </Card>

      {/* RIGHT PANEL: SQL Details, Provenance, Data Sources */}
      <Card className="lg:col-span-3 p-4 space-y-5">
        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[#172033] mb-2">
            <Code2 className="h-4 w-4 text-[#4F46E5]" />
            SQL Execution Details
          </div>
          {selectedMsg?.sql_query ? (
            <pre className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-[11px] font-mono text-[#172033] overflow-x-auto whitespace-pre-wrap">
              {selectedMsg.sql_query}
            </pre>
          ) : (
            <p className="text-xs text-[#64748B]">
              Run an analysis or select a response to inspect the validated read-only SQL query.
            </p>
          )}
        </div>

        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[#172033] mb-2">
            <ShieldCheck className="h-4 w-4 text-[#0D9488]" />
            Data Provenance & Security
          </div>
          {selectedMsg?.provenance ? (
            <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3 space-y-1.5 text-xs">
              {Object.entries(selectedMsg.provenance).map(([k, v]) => (
                <div key={k} className="flex justify-between gap-2">
                  <span className="text-[#64748B] capitalize">{k.replace(/_/g, " ")}:</span>
                  <span className="font-medium text-[#172033] text-right">
                    {Array.isArray(v) ? (v.length ? v.join(", ") : "None") : String(v)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-xs text-[#64748B] space-y-1">
              <p>• Read-only transaction mode enforced</p>
              <p>• DML/DDL statements blocked by AST validator</p>
              <p>• Strict organization_id tenant filter verified</p>
              <p>• Row limit capped at 500 records</p>
            </div>
          )}
        </div>

        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[#172033] mb-2">
            <Database className="h-4 w-4 text-[#4F46E5]" />
            Connected Schema Tables
          </div>
          <div className="flex flex-wrap gap-1.5">
            {[
              "products",
              "inventory",
              "sales",
              "sale_items",
              "orders",
              "warehouses",
              "suppliers",
              "purchase_orders",
              "route_plans",
            ].map((tbl) => (
              <Badge key={tbl} variant="neutral">
                {tbl}
              </Badge>
            ))}
          </div>
        </div>
      </Card>
    </div>
  );
}

export default function AnalystPage() {
  return (
    <AppShell>
      <Suspense fallback={<div className="p-6 text-sm text-[#64748B]">Loading AI Analyst...</div>}>
        <AnalystWorkspaceInner />
      </Suspense>
    </AppShell>
  );
}
