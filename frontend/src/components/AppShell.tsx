"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  Bot,
  BrainCircuit,
  ClipboardCheck,
  Database,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Settings,
  Sparkles,
  Truck,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth";
import { Badge } from "@/components/ui/Primitives";

const NAV_ITEMS = [
  { label: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { label: "AI Analyst", href: "/analyst", icon: Sparkles },
  { label: "Inventory Intelligence", href: "/inventory", icon: Package },
  { label: "Logistics", href: "/logistics", icon: Truck },
  { label: "Purchase Orders", href: "/orders", icon: ClipboardCheck },
  { label: "Agent Memory", href: "/memory", icon: BrainCircuit },
  { label: "Agent Activity", href: "/agents", icon: Activity },
  { label: "Data Sources", href: "/data-sources", icon: Database },
  { label: "Settings", href: "/settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  if (loading || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F8FAFC]">
        <div className="flex flex-col items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-[#4F46E5] flex items-center justify-center text-white">
            <Bot className="h-5 w-5 animate-pulse" />
          </div>
          <p className="text-sm font-medium text-[#64748B]">Loading DecisionOS workspace...</p>
        </div>
      </div>
    );
  }

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between bg-white border-r border-[#E2E8F0]">
      <div>
        <div className="flex items-center gap-2.5 px-5 py-5 border-b border-[#E2E8F0]">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#4F46E5] text-white shadow-xs">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-[#172033]">DecisionOS</div>
            <div className="text-[11px] font-medium text-[#64748B]">Ask. Analyse. Predict. Act.</div>
          </div>
        </div>

        <nav className="p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-[#EEF2FF] text-[#4F46E5]"
                    : "text-[#64748B] hover:bg-[#F8FAFC] hover:text-[#172033]"
                }`}
              >
                <Icon className={`h-4 w-4 ${active ? "text-[#4F46E5]" : "text-[#64748B]"}`} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="p-4 border-t border-[#E2E8F0] space-y-3">
        <div className="rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] p-3">
          <div className="text-xs font-semibold text-[#172033] truncate">{user.full_name}</div>
          <div className="text-[11px] text-[#64748B] truncate">{user.organization_name}</div>
          <div className="mt-2 flex items-center gap-1.5 flex-wrap">
            <Badge variant="indigo">{user.role}</Badge>
            {user.has_demo_data && <Badge variant="teal">Demo Data Active</Badge>}
          </div>
        </div>
        <button
          onClick={logout}
          className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-[#64748B] hover:bg-[#FEF2F2] hover:text-[#DC2626] transition-colors"
        >
          <LogOut className="h-4 w-4" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F8FAFC] text-[#172033]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {SidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 h-full">{SidebarContent}</div>
          <div
            className="flex-1 bg-[#172033]/30"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-[#E2E8F0] bg-white/95 backdrop-blur-xs px-4 sm:px-6 py-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              className="lg:hidden rounded-lg border border-[#E2E8F0] p-1.5 text-[#64748B]"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-[#64748B]">
              <span className="font-semibold text-[#172033]">{user.organization_name}</span>
              <span>•</span>
              <span>Data → Insight → Prediction → Approval → Action → Memory</span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {user.has_demo_data && (
              <Badge variant="warning">
                Demo Retail Dataset Labelled
              </Badge>
            )}
            <Link
              href="/analyst"
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#4F46E5] px-3 py-1.5 text-xs font-medium text-white hover:bg-[#4338CA] transition-colors"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Ask AI Analyst
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
