"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building, Plug, UserPlus, Users } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, Skeleton } from "@/components/ui/Primitives";
import { useToast } from "@/components/ui/ToastProvider";
import { apiFetch } from "@/lib/api";

const ROLES = [
  "BUSINESS_ADMIN",
  "ANALYST",
  "INVENTORY_MANAGER",
  "LOGISTICS_MANAGER",
  "APPROVER",
  "SUPER_ADMIN",
];

export default function TeamSettingsPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [roleName, setRoleName] = useState("ANALYST");

  const { data: members = [], isLoading } = useQuery<
    { user_id: string; email: string; full_name: string; role: string; is_active: boolean }[]
  >({
    queryKey: ["team-members"],
    queryFn: () => apiFetch("/api/settings/team"),
  });

  const inviteMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/settings/team", {
        method: "POST",
        body: JSON.stringify({
          email,
          full_name: fullName,
          password,
          role_name: roleName,
        }),
      }),
    onSuccess: () => {
      setEmail("");
      setFullName("");
      setPassword("");
      queryClient.invalidateQueries({ queryKey: ["team-members"] });
      toast({ title: "Team member added", type: "success" });
    },
    onError: (err: Error) => {
      toast({ title: "Failed to add member", description: err.message, type: "error" });
    },
  });

  return (
    <AppShell>
      <div className="space-y-6 max-w-4xl">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#172033]">Team & Role Permissions</h1>
          <p className="text-xs text-[#64748B] mt-1">
            Role-based access control enforced on every backend endpoint
          </p>
        </div>

        <div className="flex gap-2">
          <Link href="/settings">
            <Button size="sm" variant="outline">
              <Building className="h-3.5 w-3.5" /> Organization
            </Button>
          </Link>
          <Link href="/settings/team">
            <Button size="sm" variant="primary">
              <Users className="h-3.5 w-3.5" /> Team & Roles
            </Button>
          </Link>
          <Link href="/settings/integrations">
            <Button size="sm" variant="outline">
              <Plug className="h-3.5 w-3.5" /> Integrations
            </Button>
          </Link>
        </div>

        <Card className="p-5 space-y-4">
          <h2 className="text-sm font-semibold text-[#172033] flex items-center gap-2">
            <UserPlus className="h-4 w-4 text-[#4F46E5]" /> Add Organization Member
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            <input
              placeholder="Full Name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="rounded-xl border border-[#E2E8F0] px-3 py-2"
            />
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="rounded-xl border border-[#E2E8F0] px-3 py-2"
            />
            <input
              type="password"
              placeholder="Temp Password (8+ chars)"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="rounded-xl border border-[#E2E8F0] px-3 py-2"
            />
            <select
              value={roleName}
              onChange={(e) => setRoleName(e.target.value)}
              className="rounded-xl border border-[#E2E8F0] px-3 py-2"
            >
              {ROLES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <Button onClick={() => inviteMutation.mutate()} loading={inviteMutation.isPending}>
            Add Team Member
          </Button>
        </Card>

        <Card className="p-5">
          <h2 className="text-sm font-semibold text-[#172033] mb-3">Members ({members.length})</h2>
          {isLoading ? (
            <Skeleton className="h-24 w-full" />
          ) : (
            <div className="divide-y divide-[#E2E8F0] text-xs">
              {members.map((m) => (
                <div key={m.user_id} className="py-3 flex items-center justify-between">
                  <div>
                    <div className="font-semibold text-[#172033]">{m.full_name}</div>
                    <div className="text-[#64748B]">{m.email}</div>
                  </div>
                  <Badge variant="indigo">{m.role}</Badge>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
