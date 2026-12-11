"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building, Plug, Users } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Button, Card, Skeleton } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";

export default function SettingsPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const { data: org, isLoading } = useQuery<{
    id: string;
    name: string;
    slug: string;
    industry: string;
    currency: string;
    tax_rate: number;
  }>({
    queryKey: ["org-settings"],
    queryFn: () => apiFetch("/api/settings/organization"),
  });

  const [name, setName] = useState("");
  const [industry, setIndustry] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [taxRate, setTaxRate] = useState("0.08");

  useEffect(() => {
    if (org) {
      setName(org.name);
      setIndustry(org.industry);
      setCurrency(org.currency);
      setTaxRate(String(org.tax_rate));
    }
  }, [org]);

  const updateMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/settings/organization", {
        method: "PATCH",
        body: JSON.stringify({
          name,
          industry,
          currency,
          tax_rate: parseFloat(taxRate) || 0.08,
        }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["org-settings"] });
      toast({ title: "Organization settings updated", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Update failed", description: err.message, type: "error" });
    },
  });

  return (
    <AppShell>
      <div className="space-y-6 max-w-4xl">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#172033]">Settings</h1>
          <p className="text-xs text-[#64748B] mt-1">
            Manage organization profile, team access control, and external AI/map integrations
          </p>
        </div>

        <div className="flex gap-2">
          <Link href="/settings">
            <Button size="sm" variant="primary">
              <Building className="h-3.5 w-3.5" /> Organization
            </Button>
          </Link>
          <Link href="/settings/team">
            <Button size="sm" variant="outline">
              <Users className="h-3.5 w-3.5" /> Team & Roles
            </Button>
          </Link>
          <Link href="/settings/integrations">
            <Button size="sm" variant="outline">
              <Plug className="h-3.5 w-3.5" /> Integrations
            </Button>
          </Link>
        </div>

        <Card className="p-6 space-y-4">
          <h2 className="text-sm font-semibold text-[#172033]">Organization Profile</h2>
          {isLoading ? (
            <Skeleton className="h-32 w-full" />
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="font-semibold block mb-1">Organization Name</label>
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Industry</label>
                <input
                  value={industry}
                  onChange={(e) => setIndustry(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Currency Code</label>
                <input
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
              <div>
                <label className="font-semibold block mb-1">Default PO Tax Rate (decimal, e.g. 0.08)</label>
                <input
                  type="number"
                  step="0.01"
                  value={taxRate}
                  onChange={(e) => setTaxRate(e.target.value)}
                  className="w-full rounded-xl border border-[#E2E8F0] px-3 py-2"
                />
              </div>
            </div>
          )}
          <div className="pt-2">
            <Button onClick={() => updateMutation.mutate()} loading={updateMutation.isPending}>
              Save Organization Settings
            </Button>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
