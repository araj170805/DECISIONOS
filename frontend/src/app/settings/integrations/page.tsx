"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Building, CheckCircle2, MapPin, Plug, Sparkles, Users, AlertCircle } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, Skeleton } from "@/components/ui/Primitives";
import { apiFetch } from "@/lib/api";

export default function IntegrationsPage() {
  const { data, isLoading } = useQuery<{
    ai_provider: {
      selected: string;
      active: string | null;
      gemini_configured: boolean;
      gemini_model: string;
      openai_configured: boolean;
      openai_model: string;
    };
    database: {
      engine: string;
      pgvector_enabled_setting: boolean;
      pgvector_extension_active: boolean;
    };
    maps: {
      provider: string;
      google_maps_configured: boolean;
      osrm_base_url: string;
    };
    observability: {
      langsmith_configured: boolean;
      tracing_enabled: boolean;
    };
  }>({
    queryKey: ["integrations-status"],
    queryFn: () => apiFetch("/api/settings/integrations"),
  });

  return (
    <AppShell>
      <div className="space-y-6 max-w-4xl">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#172033]">Integrations & Environment</h1>
          <p className="text-xs text-[#64748B] mt-1">
            Live backend configuration status (API keys are securely stored only in backend environment variables)
          </p>
        </div>

        <div className="flex gap-2">
          <Link href="/settings">
            <Button size="sm" variant="outline">
              <Building className="h-3.5 w-3.5" /> Organization
            </Button>
          </Link>
          <Link href="/settings/team">
            <Button size="sm" variant="outline">
              <Users className="h-3.5 w-3.5" /> Team & Roles
            </Button>
          </Link>
          <Link href="/settings/integrations">
            <Button size="sm" variant="primary">
              <Plug className="h-3.5 w-3.5" /> Integrations
            </Button>
          </Link>
        </div>

        {isLoading ? (
          <Skeleton className="h-48 w-full" />
        ) : (
          data && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Card className="p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-sm font-bold text-[#172033]">
                    <Sparkles className="h-4 w-4 text-[#4F46E5]" /> AI LLM Provider
                  </div>
                  <Badge variant={data.ai_provider.active ? "success" : "warning"}>
                    {data.ai_provider.active ? `Active: ${data.ai_provider.active}` : "Not Configured"}
                  </Badge>
                </div>
                <div className="text-xs text-[#64748B] space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span>Google Gemini ({data.ai_provider.gemini_model})</span>
                    {data.ai_provider.gemini_configured ? (
                      <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
                    ) : (
                      <AlertCircle className="h-4 w-4 text-[#D97706]" />
                    )}
                  </div>
                  <div className="flex items-center justify-between">
                    <span>OpenAI ({data.ai_provider.openai_model})</span>
                    {data.ai_provider.openai_configured ? (
                      <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
                    ) : (
                      <AlertCircle className="h-4 w-4 text-[#D97706]" />
                    )}
                  </div>
                </div>
              </Card>

              <Card className="p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-sm font-bold text-[#172033]">
                    <MapPin className="h-4 w-4 text-[#0D9488]" /> Maps & Routing
                  </div>
                  <Badge variant="indigo">{data.maps.provider}</Badge>
                </div>
                <div className="text-xs text-[#64748B] space-y-1">
                  <div>
                    Google Maps API: {data.maps.google_maps_configured ? "Configured" : "Not set (using OpenStreetMap + OSRM)"}
                  </div>
                  <div>OSRM Endpoint: {data.maps.osrm_base_url}</div>
                </div>
              </Card>

              <Card className="p-5 space-y-2 md:col-span-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-[#172033]">Database & Vector Retrieval</span>
                  <Badge variant="teal">{data.database.engine}</Badge>
                </div>
                <p className="text-xs text-[#64748B]">
                  pgvector active: <strong>{data.database.pgvector_extension_active ? "Yes (Native pgvector)" : "Fallback vector similarity (NumPy cosine)"}</strong> •
                  LangSmith tracing: <strong>{data.observability.langsmith_configured && data.observability.tracing_enabled ? "Enabled" : "Disabled"}</strong>
                </p>
              </Card>
            </div>
          )
        )}
      </div>
    </AppShell>
  );
}
