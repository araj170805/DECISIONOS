"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity, Bot, CheckCircle2, Clock, XCircle } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Badge, Card, EmptyState, Skeleton } from "@/components/ui/Primitives";
import { apiFetch } from "@/lib/api";

const MULTI_AGENT_ROSTER = [
  { name: "Orchestrator Agent", role: "Intent routing, state management & workflow orchestration" },
  { name: "Data Analyst Agent", role: "Safe Text-to-SQL, read-only queries, Pandas & Recharts insights" },
  { name: "Inventory Agent", role: "Demand forecasting, stockout risk scoring & reorder sizing" },
  { name: "Logistics Agent", role: "OR-Tools TSP/CVRP solver + OSRM / Google Maps routing" },
  { name: "Memory Agent", role: "Vector + preference retrieval & episodic outcome persistence" },
  { name: "Approval Agent", role: "Drafts POs & enforces human authorization before execution" },
];

export default function AgentsPage() {
  const { data: runs = [], isLoading } = useQuery<
    {
      id: string;
      agent_name: string;
      workflow_type: string;
      status: string;
      input_summary: string;
      output_summary: string;
      error_message: string | null;
      duration_ms: number;
      created_at: string;
      logs: { id: string; step_name: string; agent_name: string; status: string; details_json: Record<string, unknown> }[];
    }[]
  >({
    queryKey: ["agent-runs"],
    queryFn: () => apiFetch("/api/agents/runs"),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#172033]">Agent Activity & Architecture</h1>
          <p className="text-xs text-[#64748B] mt-1">
            Coordinated LangGraph state machine logs, step timings, and checkpoint audit trail
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {MULTI_AGENT_ROSTER.map((a) => (
            <Card key={a.name} className="p-4 flex items-start gap-3">
              <div className="rounded-xl bg-[#EEF2FF] p-2 text-[#4F46E5] shrink-0">
                <Bot className="h-4 w-4" />
              </div>
              <div>
                <div className="text-xs font-bold text-[#172033]">{a.name}</div>
                <p className="text-[11px] text-[#64748B] mt-0.5 leading-relaxed">{a.role}</p>
              </div>
            </Card>
          ))}
        </div>

        <Card className="p-5 space-y-4">
          <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
            <Activity className="h-4 w-4 text-[#4F46E5]" /> Execution Run History
          </h2>

          {isLoading ? (
            <Skeleton className="h-40 w-full" />
          ) : runs.length === 0 ? (
            <EmptyState
              title="No agent runs recorded yet"
              description="Ask a question in AI Analyst or draft a replenishment PO to inspect real LangGraph execution traces."
            />
          ) : (
            <div className="space-y-3">
              {runs.map((r) => (
                <div key={r.id} className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-[#172033]">{r.agent_name}</span>
                      <Badge variant="neutral">{r.workflow_type}</Badge>
                      <Badge
                        variant={
                          r.status === "COMPLETED"
                            ? "success"
                            : r.status === "FAILED"
                            ? "danger"
                            : "warning"
                        }
                      >
                        {r.status}
                      </Badge>
                    </div>
                    <span className="inline-flex items-center gap-1 text-[11px] text-[#64748B]">
                      <Clock className="h-3 w-3" /> {r.duration_ms} ms
                    </span>
                  </div>
                  <p className="text-xs text-[#172033]">
                    <strong>Input:</strong> {r.input_summary}
                  </p>
                  <p className="text-xs text-[#64748B]">
                    <strong>Output:</strong> {r.output_summary}
                  </p>
                  {r.logs.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {r.logs.map((lg) => (
                        <span
                          key={lg.id}
                          className="inline-flex items-center gap-1 rounded-full border border-[#E2E8F0] bg-white px-2.5 py-0.5 text-[10px] font-medium"
                        >
                          {lg.status === "FAILED" ? (
                            <XCircle className="h-3 w-3 text-[#DC2626]" />
                          ) : (
                            <CheckCircle2 className="h-3 w-3 text-[#16A34A]" />
                          )}
                          {lg.step_name} ({lg.agent_name})
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
