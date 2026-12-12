"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  Boxes,
  BrainCircuit,
  Check,
  ChevronRight,
  Database,
  GitBranch,
  LockKeyhole,
  MapPin,
  Menu,
  MessageSquareText,
  Package,
  Route,
  ShieldCheck,
  TrendingUp,
  Users,
  Warehouse,
  X,
} from "lucide-react";

const navItems = [
  { label: "Platform", href: "#platform" },
  { label: "How It Works", href: "#how-it-works" },
  { label: "AI Agents", href: "#agents" },
  { label: "Solutions", href: "#solutions" },
  { label: "About", href: "#about" },
];

const tabs = [
  { id: "analytics", label: "Business Analytics" },
  { id: "inventory", label: "Inventory Intelligence" },
  { id: "logistics", label: "Logistics" },
  { id: "memory", label: "Decision Memory" },
] as const;

type TabId = (typeof tabs)[number]["id"];

function Brand({ light = false }: { light?: boolean }) {
  return (
    <Link href="/" className="inline-flex items-center gap-2.5" aria-label="DecisionOS home">
      <span className="grid h-9 w-9 grid-cols-2 gap-1 rounded-xl bg-[#4F46E5] p-2 shadow-sm">
        <span className="rounded-[3px] bg-white" />
        <span className="rounded-[3px] bg-[#A5B4FC]" />
        <span className="rounded-[3px] bg-[#A5B4FC]" />
        <span className="rounded-[3px] bg-white" />
      </span>
      <span className={`text-lg font-bold tracking-tight ${light ? "text-white" : "text-[#172033]"}`}>
        DecisionOS
      </span>
    </Link>
  );
}

function SectionHeading({
  eyebrow,
  title,
  description,
  centered = false,
  dark = false,
}: {
  eyebrow: string;
  title: string;
  description?: string;
  centered?: boolean;
  dark?: boolean;
}) {
  return (
    <div className={centered ? "mx-auto max-w-3xl text-center" : "max-w-3xl"}>
      <p className={`text-xs font-bold uppercase tracking-[0.18em] ${dark ? "text-[#A5B4FC]" : "text-[#4F46E5]"}`}>{eyebrow}</p>
      <h2 className={`mt-4 text-3xl font-bold tracking-tight sm:text-4xl lg:text-[44px] lg:leading-[1.1] ${dark ? "text-white" : "text-[#172033]"}`}>
        {title}
      </h2>
      {description && (
        <p className={`mt-5 text-base leading-7 sm:text-lg ${dark ? "text-[#CBD5E1]" : "text-[#64748B]"}`}>{description}</p>
      )}
    </div>
  );
}

function HeroDashboard() {
  const bars = [42, 58, 51, 68, 63, 82, 76];
  return (
    <div className="relative mx-auto max-w-[660px] lg:mx-0">
      <div className="absolute -right-3 -top-5 hidden items-center gap-2 rounded-xl border border-[#E2E8F0] bg-white px-3 py-2 shadow-lg float-soft sm:flex">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#EEF2FF] text-[#4F46E5]">
          <BrainCircuit className="h-4 w-4" />
        </span>
        <div>
          <p className="text-[10px] font-semibold text-[#64748B]">AI insight</p>
          <p className="text-xs font-bold text-[#172033]">3 actions ready</p>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-[#DDE3EC] bg-white shadow-[0_24px_70px_rgba(23,32,51,0.12)]">
        <div className="flex h-12 items-center justify-between border-b border-[#E2E8F0] px-4">
          <div className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full bg-[#FCA5A5]" />
            <span className="h-2.5 w-2.5 rounded-full bg-[#FDE68A]" />
            <span className="h-2.5 w-2.5 rounded-full bg-[#86EFAC]" />
          </div>
          <span className="rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1 text-[10px] font-semibold text-[#64748B]">
            Illustrative demo workspace
          </span>
        </div>
        <div className="grid min-h-[390px] grid-cols-[76px_1fr] sm:grid-cols-[150px_1fr]">
          <aside className="border-r border-[#E2E8F0] bg-[#FBFCFE] p-3 sm:p-4">
            <div className="flex items-center gap-2 rounded-lg bg-[#EEF2FF] px-2 py-2 text-xs font-bold text-[#4F46E5]">
              <BarChart3 className="h-4 w-4" />
              <span className="hidden sm:inline">Overview</span>
            </div>
            {[
              [MessageSquareText, "Analyst"],
              [Boxes, "Inventory"],
              [Route, "Logistics"],
              [Database, "Memory"],
            ].map(([Icon, label]) => (
              <div key={String(label)} className="mt-2 flex items-center gap-2 px-2 py-2 text-xs text-[#64748B]">
                <Icon className="h-4 w-4" />
                <span className="hidden sm:inline">{String(label)}</span>
              </div>
            ))}
          </aside>
          <div className="p-4 sm:p-5">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8]">Business overview</p>
                <p className="mt-1 text-sm font-bold text-[#172033] sm:text-base">Operations snapshot</p>
              </div>
              <span className="rounded-lg border border-[#E2E8F0] px-2 py-1 text-[10px] text-[#64748B]">Last 30 days</span>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3">
              {[
                ["Revenue", "Demo", "↑ 12.4%"],
                ["Inventory", "Healthy", "84%"],
                ["Open alerts", "3", "Review"],
              ].map(([label, value, meta], index) => (
                <div key={label} className={`${index === 2 ? "hidden sm:block" : ""} rounded-xl border border-[#E2E8F0] p-3`}>
                  <p className="text-[10px] font-medium text-[#94A3B8]">{label}</p>
                  <p className="mt-1 text-sm font-bold text-[#172033]">{value}</p>
                  <p className="mt-1 text-[10px] font-semibold text-[#16A34A]">{meta}</p>
                </div>
              ))}
            </div>

            <div className="mt-3 grid gap-3 sm:grid-cols-[1.35fr_0.65fr]">
              <div className="rounded-xl border border-[#E2E8F0] p-3">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-bold text-[#172033]">Revenue trend</p>
                  <TrendingUp className="h-4 w-4 text-[#16A34A]" />
                </div>
                <div className="mt-5 flex h-[118px] items-end gap-2 sm:gap-3">
                  {bars.map((height, index) => (
                    <div key={index} className="flex-1 rounded-t-md bg-[#C7D2FE]" style={{ height: `${height}%` }}>
                      {index === bars.length - 1 && <div className="h-full rounded-t-md bg-[#4F46E5]" />}
                    </div>
                  ))}
                </div>
              </div>
              <div className="rounded-xl border border-[#E2E8F0] p-3">
                <p className="text-xs font-bold text-[#172033]">Agent activity</p>
                <div className="mt-3 space-y-2.5">
                  {[
                    ["Inventory", "Stock check", "Done"],
                    ["Analyst", "Report", "Done"],
                    ["Logistics", "Route", "Review"],
                  ].map(([agent, action, state]) => (
                    <div key={agent} className="flex items-center gap-2">
                      <span className="h-7 w-7 rounded-lg bg-[#F1F5F9] p-1.5 text-[#64748B]">
                        <span className="block h-full w-full rounded-md border border-[#CBD5E1]" />
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-[10px] font-bold text-[#172033]">{agent}</p>
                        <p className="truncate text-[9px] text-[#94A3B8]">{action}</p>
                      </div>
                      <span className={`text-[9px] font-bold ${state === "Review" ? "text-[#D97706]" : "text-[#16A34A]"}`}>
                        {state}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="absolute -bottom-5 left-4 hidden rounded-xl border border-[#FDE68A] bg-[#FFFBEB] px-3 py-2 shadow-lg float-soft sm:flex">
        <AlertTriangle className="mr-2 h-4 w-4 text-[#D97706]" />
        <div>
          <p className="text-[10px] font-semibold text-[#92400E]">Stockout alert</p>
          <p className="text-xs font-bold text-[#78350F]">2 products need review</p>
        </div>
      </div>
    </div>
  );
}

function AnalyticsPreview() {
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_240px]">
      <div className="rounded-xl border border-[#E2E8F0] p-4">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8]">Revenue analytics</p>
            <p className="mt-1 text-sm font-bold text-[#172033]">Top products by revenue</p>
          </div>
          <span className="rounded-lg bg-[#F1F5F9] px-2 py-1 text-[10px] font-semibold text-[#64748B]">Demo data</span>
        </div>
        <div className="mt-5 flex h-52 items-end gap-3 border-b border-[#E2E8F0] pb-2">
          {[72, 58, 49, 41, 33].map((height, index) => (
            <div key={index} className="flex h-full flex-1 items-end">
              <div className="w-full rounded-t-lg bg-[#4F46E5]" style={{ height: `${height}%`, opacity: 1 - index * 0.12 }} />
            </div>
          ))}
        </div>
      </div>
      <div className="space-y-3">
        <div className="rounded-xl border border-[#C7D2FE] bg-[#EEF2FF] p-4">
          <p className="text-xs font-bold text-[#3730A3]">Natural-language query</p>
          <p className="mt-2 rounded-lg bg-white p-2.5 text-xs text-[#475569]">Which products generated the highest revenue?</p>
        </div>
        <div className="rounded-xl border border-[#E2E8F0] p-4">
          <p className="text-xs font-bold text-[#172033]">Analyst insight</p>
          <p className="mt-2 text-xs leading-5 text-[#64748B]">Rank products using actual database records, then explain the result.</p>
        </div>
      </div>
    </div>
  );
}

function InventoryPreview() {
  const rows = [
    ["Northline Camera", "18 units", "High", "Reorder 24"],
    ["Pro Travel Pack", "46 units", "Low", "Review 12"],
    ["Compact Scanner", "112 units", "Low", "No action"],
  ];
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_220px]">
      <div className="overflow-hidden rounded-xl border border-[#E2E8F0]">
        <div className="grid grid-cols-4 border-b border-[#E2E8F0] bg-[#F8FAFC] px-4 py-3 text-[10px] font-bold uppercase tracking-wider text-[#94A3B8]">
          <span>Product</span><span>Stock</span><span>Risk</span><span>Action</span>
        </div>
        {rows.map(([product, stock, risk, action]) => (
          <div key={product} className="grid grid-cols-4 items-center border-b border-[#E2E8F0] px-4 py-4 text-xs last:border-0">
            <span className="font-semibold text-[#172033]">{product}</span>
            <span className="text-[#64748B]">{stock}</span>
            <span className={risk === "High" ? "font-bold text-[#DC2626]" : "font-bold text-[#16A34A]"}>{risk}</span>
            <span className="font-bold text-[#4F46E5]">{action}</span>
          </div>
        ))}
      </div>
      <div className="rounded-xl border border-[#E2E8F0] p-4">
        <p className="text-xs font-bold text-[#172033]">Demand forecast</p>
        <div className="mt-4 h-28 rounded-lg bg-[linear-gradient(to_top,#EEF2FF_1px,transparent_1px)] bg-[length:100%_28px]">
          <div className="flex h-full items-end justify-around px-2">
            {[35, 48, 42, 65, 78].map((height, index) => (
              <span key={index} className="w-5 rounded-t-md bg-[#0D9488]" style={{ height: `${height}%` }} />
            ))}
          </div>
        </div>
        <p className="mt-3 text-[10px] text-[#64748B]">Illustrative forecast view</p>
      </div>
    </div>
  );
}

function LogisticsPreview() {
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_260px]">
      <div className="relative min-h-[280px] overflow-hidden rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-5">
        <div className="landing-grid absolute inset-0 opacity-50" />
        {[
          ["Warehouse", "left-[12%] top-[66%]"],
          ["Stop 1", "left-[36%] top-[34%]"],
          ["Stop 2", "left-[62%] top-[18%]"],
          ["Stop 3", "right-[8%] top-[55%]"],
        ].map(([label, position]) => (
          <div key={label} className={`absolute z-10 ${position}`}>
            <div className="flex h-9 w-9 items-center justify-center rounded-full border-4 border-white bg-[#4F46E5] text-white shadow-md">
              {label === "Warehouse" ? <Warehouse className="h-4 w-4" /> : <MapPin className="h-4 w-4" />}
            </div>
            <span className="mt-1 block text-[9px] font-bold text-[#475569]">{label}</span>
          </div>
        ))}
        <svg className="absolute inset-0 h-full w-full" viewBox="0 0 600 280" fill="none" aria-hidden="true">
          <path d="M95 210 C165 170, 175 120, 235 105 S330 38, 380 68 S470 165, 505 165" stroke="#4F46E5" strokeWidth="3" strokeDasharray="7 7" />
        </svg>
      </div>
      <div className="rounded-xl border border-[#E2E8F0] p-4">
        <p className="text-xs font-bold text-[#172033]">Optimized sequence</p>
        {["Central Warehouse", "West Avenue", "Market District", "North Hub"].map((stop, index) => (
          <div key={stop} className="mt-3 flex items-center gap-3">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[#EEF2FF] text-[10px] font-bold text-[#4F46E5]">{index + 1}</span>
            <div>
              <p className="text-xs font-semibold text-[#172033]">{stop}</p>
              {index > 0 && <p className="text-[9px] text-[#94A3B8]">Delivery constraint</p>}
            </div>
          </div>
        ))}
        <div className="mt-4 rounded-lg bg-[#F0FDFA] p-3 text-[10px] font-semibold text-[#0F766E]">Illustrative optimized route</div>
      </div>
    </div>
  );
}

function MemoryPreview() {
  return (
    <div className="grid gap-3 lg:grid-cols-3">
      {[
        ["Previous recommendation", "Prioritize restocking for the North warehouse.", "Recommendation"],
        ["Stored feedback", "Prefer delivery before 16:00 on weekdays.", "Business preference"],
        ["Context-aware result", "The new plan accounts for your preferred delivery window.", "Future request"],
      ].map(([title, body, label], index) => (
        <div key={title} className="relative rounded-xl border border-[#E2E8F0] p-4">
          {index < 2 && <ChevronRight className="absolute -right-[17px] top-1/2 hidden h-5 w-5 -translate-y-1/2 text-[#C7D2FE] lg:block" />}
          <span className="text-[9px] font-bold uppercase tracking-wider text-[#4F46E5]">{label}</span>
          <p className="mt-3 text-xs font-bold text-[#172033]">{title}</p>
          <p className="mt-2 text-xs leading-5 text-[#64748B]">{body}</p>
        </div>
      ))}
    </div>
  );
}

export function LandingPage() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [activeTab, setActiveTab] = useState<TabId>("analytics");

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 12);
    handleScroll();
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  useEffect(() => {
    const nodes = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window)) {
      nodes.forEach((node) => node.classList.add("is-visible"));
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => entries.forEach((entry) => entry.isIntersecting && entry.target.classList.add("is-visible")),
      { threshold: 0.12 }
    );
    nodes.forEach((node) => observer.observe(node));
    return () => observer.disconnect();
  }, []);

  return (
    <main className="overflow-hidden bg-white">
      <header className={`fixed inset-x-0 top-0 z-50 border-b transition-all ${scrolled ? "border-[#E2E8F0] bg-white/95 shadow-sm backdrop-blur" : "border-transparent bg-white"}`}>
        <nav className="mx-auto flex h-[72px] max-w-7xl items-center justify-between px-5 sm:px-8" aria-label="Primary navigation">
          <Brand />
          <div className="hidden items-center gap-7 lg:flex">
            {navItems.map((item) => (
              <a key={item.href} href={item.href} className="text-sm font-medium text-[#64748B] transition-colors hover:text-[#172033]">
                {item.label}
              </a>
            ))}
          </div>
          <div className="hidden items-center gap-2 sm:flex">
            <Link href="/login" className="rounded-lg px-3 py-2 text-sm font-semibold text-[#172033] transition-colors hover:bg-[#F1F5F9]">Sign In</Link>
            <Link href="/register" className="inline-flex items-center gap-2 rounded-xl bg-[#4F46E5] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-[#4338CA]">
              Get Started <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <button type="button" onClick={() => setMenuOpen((open) => !open)} className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#E2E8F0] sm:hidden" aria-expanded={menuOpen} aria-label="Toggle navigation">
            {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </nav>
        {menuOpen && (
          <div className="border-t border-[#E2E8F0] bg-white px-5 py-4 sm:hidden">
            {navItems.map((item) => (
              <a key={item.href} href={item.href} onClick={() => setMenuOpen(false)} className="block rounded-lg px-3 py-3 text-sm font-semibold text-[#475569] hover:bg-[#F8FAFC]">{item.label}</a>
            ))}
            <div className="mt-3 grid grid-cols-2 gap-2">
              <Link href="/login" className="rounded-xl border border-[#E2E8F0] px-4 py-2.5 text-center text-sm font-semibold">Sign In</Link>
              <Link href="/register" className="rounded-xl bg-[#4F46E5] px-4 py-2.5 text-center text-sm font-semibold text-white">Get Started</Link>
            </div>
          </div>
        )}
      </header>

      <section className="relative pt-[72px]">
        <div className="landing-grid absolute inset-x-0 top-0 h-[620px] opacity-50" />
        <div className="relative mx-auto grid min-h-[680px] max-w-7xl items-center gap-12 px-5 py-16 sm:px-8 lg:grid-cols-[0.82fr_1.18fr] lg:py-20">
          <div className="reveal">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#C7D2FE] bg-[#EEF2FF] px-3 py-1.5 text-xs font-bold text-[#4338CA]">
              <SparkleIcon />
              Specialized intelligence for every decision
            </div>
            <h1 className="mt-6 max-w-xl text-[44px] font-bold leading-[1.04] tracking-[-0.04em] text-[#172033] sm:text-[58px] lg:text-[64px]">
              Turn Business Data Into Better Decisions.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-[#64748B]">
              One intelligent platform to analyse business performance, predict operational risks, optimize decisions, and take action — powered by specialized AI agents.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link href="/register" className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#4F46E5] px-5 py-3 text-sm font-bold text-white shadow-[0_8px_24px_rgba(79,70,229,0.22)] transition-all hover:-translate-y-0.5 hover:bg-[#4338CA]">
                Get Started <ArrowRight className="h-4 w-4" />
              </Link>
              <a href="#platform" className="inline-flex items-center justify-center gap-2 rounded-xl border border-[#E2E8F0] bg-white px-5 py-3 text-sm font-bold text-[#172033] transition-all hover:-translate-y-0.5 hover:border-[#CBD5E1]">
                Explore the Platform
              </a>
            </div>
            <p className="mt-5 flex items-center gap-2 text-xs font-semibold text-[#94A3B8]">
              <ShieldCheck className="h-4 w-4 text-[#0D9488]" />
              Your business data. Connected intelligence. Better decisions.
            </p>
          </div>
          <div className="reveal lg:pl-2"><HeroDashboard /></div>
        </div>
      </section>

      <section id="problem" className="border-y border-[#E2E8F0] bg-[#F8FAFC] py-24">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="reveal">
            <SectionHeading
              eyebrow="The operational challenge"
              title="Your business has the data. But does it have the answers?"
              description="Most teams do not lack information. They lack a connected way to turn that information into timely, accountable decisions."
              centered
            />
          </div>
          <div className="mt-12 grid gap-5 md:grid-cols-3">
            {[
              [GitBranch, "Disconnected Data", "Business information is scattered across sales, inventory, suppliers, and warehouses."],
              [MessageSquareText, "Delayed Decisions", "Teams spend hours analysing reports and identifying operational problems."],
              [AlertTriangle, "Reactive Operations", "Businesses discover stockouts, excess inventory, and delivery inefficiencies too late."],
            ].map(([Icon, title, text], index) => (
              <article key={String(title)} className="reveal rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-[0_8px_30px_rgba(23,32,51,0.04)]" style={{ transitionDelay: `${index * 80}ms` }}>
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#F1F5F9] text-[#4F46E5]"><Icon className="h-5 w-5" /></div>
                <h3 className="mt-5 text-lg font-bold text-[#172033]">{String(title)}</h3>
                <p className="mt-2 text-sm leading-6 text-[#64748B]">{String(text)}</p>
              </article>
            ))}
          </div>
          <p className="reveal mt-10 text-center text-base font-bold text-[#172033]">DecisionOS connects the dots between data, intelligence, and action.</p>
        </div>
      </section>

      <section id="platform" className="py-24 sm:py-28">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="reveal"><SectionHeading eyebrow="Platform" title="One platform. Four specialized intelligence agents." description="Each agent is built for a distinct decision type — and connected through the same trusted business data." /></div>
          <div id="agents" className="mt-12 grid gap-5 lg:grid-cols-2">
            {[
              {
                icon: BarChart3,
                title: "AI Business Analyst",
                text: "Ask questions in natural language. Get insights, analytics, and visualizations backed by your business data.",
                accent: "bg-[#EEF2FF] text-[#4F46E5]",
                visual: (
                  <div className="mt-6 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                    <p className="text-[10px] font-semibold text-[#94A3B8]">USER QUESTION</p>
                    <p className="mt-1 text-xs font-bold text-[#172033]">“Which products generated the highest revenue this month?”</p>
                    <div className="mt-4 space-y-2">
                      {[["Product A", "72%"], ["Product B", "58%"], ["Product C", "43%"]].map(([name, width]) => (
                        <div key={name} className="grid grid-cols-[90px_1fr] items-center gap-2 text-[10px]"><span className="font-semibold text-[#64748B]">{name}</span><div className="h-2 rounded-full bg-[#E2E8F0]"><div className="h-full rounded-full bg-[#4F46E5]" style={{ width }} /></div></div>
                      ))}
                    </div>
                  </div>
                ),
              },
              {
                icon: Boxes,
                title: "Inventory Intelligence",
                text: "Anticipate inventory shortages, understand demand patterns, and receive intelligent reorder recommendations.",
                accent: "bg-[#F0FDFA] text-[#0D9488]",
                visual: (
                  <div className="mt-6 grid grid-cols-2 gap-2">
                    {[["Current stock", "18 units"], ["Demand forecast", "Rising"], ["Stockout risk", "High"], ["Recommended reorder", "24 units"]].map(([label, value], index) => (
                      <div key={label} className={`rounded-xl border p-3 ${index === 2 ? "border-[#FDE68A] bg-[#FFFBEB]" : "border-[#E2E8F0] bg-[#F8FAFC]"}`}><p className="text-[9px] font-semibold text-[#94A3B8]">{label}</p><p className={`mt-1 text-xs font-bold ${index === 2 ? "text-[#B45309]" : "text-[#172033]"}`}>{value}</p></div>
                    ))}
                  </div>
                ),
              },
              {
                icon: Route,
                title: "Logistics Optimization",
                text: "Generate optimized delivery plans and improve warehouse-to-customer operations.",
                accent: "bg-[#EFF6FF] text-[#2563EB]",
                visual: (
                  <div className="mt-6 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                    <div className="flex items-center justify-between"><span className="text-[10px] font-bold text-[#172033]">Route sequence</span><span className="text-[9px] font-semibold text-[#16A34A]">Constraints validated</span></div>
                    <div className="mt-4 flex items-center">
                      {[["W", "Warehouse"], ["1", "West"], ["2", "Market"], ["3", "North"]].map(([number, label], index) => (
                        <div key={label} className="flex flex-1 items-center last:flex-none"><div className="text-center"><span className="flex h-8 w-8 items-center justify-center rounded-full bg-white border border-[#CBD5E1] text-[10px] font-bold text-[#4F46E5]">{number}</span><span className="mt-1 block text-[8px] text-[#94A3B8]">{label}</span></div>{index < 3 && <div className="mx-1 h-px flex-1 bg-[#C7D2FE]" />}</div>
                      ))}
                    </div>
                  </div>
                ),
              },
              {
                icon: BrainCircuit,
                title: "Decision Memory",
                text: "Learn from previous business decisions, preferences, and feedback to provide more relevant future recommendations.",
                accent: "bg-[#FAF5FF] text-[#7C3AED]",
                visual: (
                  <div className="mt-6 flex items-center rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                    {["Recommendation", "Feedback", "Memory", "Context"].map((label, index) => (
                      <div key={label} className="flex flex-1 items-center"><div className="mx-auto text-center"><span className="mx-auto flex h-8 w-8 items-center justify-center rounded-lg border border-[#E2E8F0] bg-white text-[#4F46E5]">{index === 0 ? <Package className="h-4 w-4" /> : index === 1 ? <Users className="h-4 w-4" /> : index === 2 ? <Database className="h-4 w-4" /> : <Check className="h-4 w-4" />}</span><span className="mt-1 block text-[9px] font-semibold text-[#64748B]">{label}</span></div>{index < 3 && <ArrowRight className="h-3 w-3 text-[#C7D2FE]" />}</div>
                    ))}
                  </div>
                ),
              },
            ].map(({ icon: Icon, title, text, accent, visual }, index) => (
              <article className="reveal rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-[0_12px_35px_rgba(23,32,51,0.05)] sm:p-8" key={title} style={{ transitionDelay: `${index * 70}ms` }}>
                <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${accent}`}><Icon className="h-5 w-5" /></div>
                <h3 className="mt-5 text-xl font-bold text-[#172033]">{title}</h3>
                <p className="mt-2 max-w-xl text-sm leading-6 text-[#64748B]">{text}</p>
                {visual}
              </article>
            ))}
          </div>
        </div>
      </section>

      <section id="how-it-works" className="bg-[#172033] py-24 text-white">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="reveal"><SectionHeading eyebrow="How it works" title="From a simple question to an intelligent action." description="A connected workflow that keeps people in control of sensitive decisions." dark /></div>
          <div className="mt-14 grid gap-3 md:grid-cols-5">
            {[
              ["01", "Connect Your Data", "Import sales, inventory, products, warehouses, and suppliers."],
              ["02", "Ask Anything", "Use natural language to ask a business question."],
              ["03", "AI Analyses", "Agents analyse records and retrieve relevant context."],
              ["04", "Get Recommendations", "Receive insights, forecasts, charts, and actions."],
              ["05", "Review, Act & Improve", "Authorized users approve, act, and provide feedback."],
            ].map(([number, title, text], index) => (
              <article key={number} className="reveal relative rounded-2xl border border-white/10 bg-white/[0.04] p-5" style={{ transitionDelay: `${index * 70}ms` }}>
                {index < 4 && <ArrowRight className="absolute -right-3 top-1/2 z-10 hidden h-5 w-5 -translate-y-1/2 text-[#818CF8] md:block" />}
                <span className="text-xs font-bold text-[#A5B4FC]">{number}</span>
                <h3 className="mt-5 text-sm font-bold">{title}</h3>
                <p className="mt-2 text-xs leading-5 text-[#CBD5E1]">{text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section id="experience" className="py-24 sm:py-28">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="reveal"><SectionHeading eyebrow="Product experience" title="See your business from a completely new perspective." description="Move from performance monitoring to context-aware action in one workspace." centered /></div>
          <div className="reveal mt-10 rounded-2xl border border-[#E2E8F0] bg-white p-3 shadow-[0_18px_60px_rgba(23,32,51,0.08)] sm:p-5">
            <div role="tablist" aria-label="Product previews" className="flex gap-1 overflow-x-auto rounded-xl bg-[#F1F5F9] p-1">
              {tabs.map((tab) => (
                <button key={tab.id} type="button" role="tab" aria-selected={activeTab === tab.id} onClick={() => setActiveTab(tab.id)} className={`whitespace-nowrap rounded-lg px-4 py-2.5 text-xs font-bold transition-all ${activeTab === tab.id ? "bg-white text-[#4F46E5] shadow-sm" : "text-[#64748B] hover:text-[#172033]"}`}>
                  {tab.label}
                </button>
              ))}
            </div>
            <div className="mt-4 min-h-[330px] rounded-xl bg-[#FCFDFE] p-4 sm:p-5" role="tabpanel">
              {activeTab === "analytics" && <AnalyticsPreview />}
              {activeTab === "inventory" && <InventoryPreview />}
              {activeTab === "logistics" && <LogisticsPreview />}
              {activeTab === "memory" && <MemoryPreview />}
            </div>
          </div>
        </div>
      </section>

      <section className="border-y border-[#E2E8F0] bg-[#F8FAFC] py-24" id="memory">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-5 sm:px-8 lg:grid-cols-[0.85fr_1.15fr]">
          <div className="reveal">
            <SectionHeading eyebrow="Decision memory" title="Intelligence that remembers your business." description="Business decisions should not start from zero every time. DecisionOS retains relevant context from recommendations, preferences, and feedback to make future decisions more informed." />
            <p className="mt-5 max-w-xl text-xs font-semibold leading-5 text-[#94A3B8]">Memory uses stored information and retrieval — not automatic retraining of the underlying AI model.</p>
          </div>
          <div className="reveal rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-[0_18px_50px_rgba(23,32,51,0.07)] sm:p-7">
            {[
              ["First Recommendation", "Recommend a replenishment action", "Package"],
              ["Business Owner Feedback", "Prefer smaller, more frequent deliveries", "Users"],
              ["Decision Memory Updated", "Preference stored for future retrieval", "Database"],
              ["Similar Future Request", "Create a replenishment plan", "Message"],
              ["Context-Aware Recommendation", "Recommendation reflects prior preference", "Check"],
            ].map(([title, text, icon], index) => (
              <div key={title} className="relative flex gap-4 pb-5 last:pb-0">
                {index < 4 && <div className="absolute bottom-0 left-[19px] top-10 w-px bg-[#C7D2FE]" />}
                <span className="relative z-10 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] text-[#4F46E5]">
                  {icon === "Package" ? <Package className="h-4 w-4" /> : icon === "Users" ? <Users className="h-4 w-4" /> : icon === "Database" ? <Database className="h-4 w-4" /> : icon === "Message" ? <MessageSquareText className="h-4 w-4" /> : <Check className="h-4 w-4" />}
                </span>
                <div>
                  <p className="text-xs font-bold text-[#172033]">{title}</p>
                  <p className="mt-1 text-xs text-[#64748B]">{text}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="solutions" className="py-24 sm:py-28">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="reveal"><SectionHeading eyebrow="Use cases" title="Built for the decisions businesses make every day." centered /></div>
          <div className="mt-12 grid gap-5 md:grid-cols-3">
            {[
              { Icon: Package, title: "Retail Operations", items: ["Monitor product performance", "Predict inventory shortages", "Improve replenishment"] },
              { Icon: Warehouse, title: "Multi-Warehouse Businesses", items: ["Compare warehouse performance", "Plan stock transfers", "Optimize distribution"] },
              { Icon: Route, title: "Supply Chain Operations", items: ["Analyse supplier performance", "Plan purchasing", "Optimize delivery routes"] },
            ].map(({ Icon, title, items }, index) => (
              <article key={title} className="reveal rounded-2xl border border-[#E2E8F0] p-6 transition-all hover:-translate-y-1 hover:shadow-[0_16px_40px_rgba(23,32,51,0.08)]" style={{ transitionDelay: `${index * 70}ms` }}>
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#EEF2FF] text-[#4F46E5]"><Icon className="h-5 w-5" /></div>
                <h3 className="mt-5 text-lg font-bold text-[#172033]">{title}</h3>
                <ul className="mt-4 space-y-3">
                  {items.map((item) => <li key={item} className="flex items-start gap-2 text-sm text-[#64748B]"><Check className="mt-0.5 h-4 w-4 shrink-0 text-[#16A34A]" />{item}</li>)}
                </ul>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section id="about" className="border-y border-[#E2E8F0] bg-[#F8FAFC] py-24">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-5 sm:px-8 lg:grid-cols-2">
          <div className="reveal"><SectionHeading eyebrow="Security & control" title="Intelligence with control. Automation with accountability." description="Sensitive decisions stay visible and authorized. DecisionOS is designed around organization boundaries and human review." /></div>
          <div className="reveal grid grid-cols-2 gap-3">
            {[
              [Users, "Role-based access"],
              [LockKeyhole, "Organization isolation"],
              [Database, "Secure database access"],
              [GitBranch, "Controlled AI tools"],
              [ShieldCheck, "Human approval"],
              [BrainCircuit, "Decision history"],
            ].map(([Icon, label]) => (
              <div key={String(label)} className="flex min-h-24 items-center gap-3 rounded-xl border border-[#E2E8F0] bg-white p-4">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#F1F5F9] text-[#4F46E5]"><Icon className="h-4 w-4" /></span>
                <span className="text-xs font-bold leading-5 text-[#172033]">{String(label)}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="px-5 py-20 sm:px-8">
        <div className="reveal relative mx-auto max-w-7xl overflow-hidden rounded-3xl bg-[#172033] px-6 py-16 text-center sm:px-12 sm:py-20">
          <div className="landing-grid absolute inset-0 opacity-20" />
          <div className="relative mx-auto max-w-3xl">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#A5B4FC]">DecisionOS</p>
            <h2 className="mt-4 text-3xl font-bold tracking-tight text-white sm:text-5xl">Make every business decision count.</h2>
            <p className="mx-auto mt-5 max-w-2xl text-base leading-7 text-[#CBD5E1]">Bring your business data, intelligence, and operations together with DecisionOS.</p>
            <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
              <Link href="/register" className="inline-flex items-center justify-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-[#172033] transition-transform hover:-translate-y-0.5">Get Started <ArrowRight className="h-4 w-4" /></Link>
              <a href="#platform" className="inline-flex items-center justify-center rounded-xl border border-white/20 px-5 py-3 text-sm font-bold text-white transition-colors hover:bg-white/10">Explore Platform</a>
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-[#E2E8F0] bg-white">
        <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8">
          <div className="grid gap-10 sm:grid-cols-2 lg:grid-cols-4">
            <div className="sm:col-span-2">
              <Brand />
              <p className="mt-4 max-w-sm text-sm leading-6 text-[#64748B]">AI-powered business decision intelligence for connected analytics, operational recommendations, and persistent decision context.</p>
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-[#94A3B8]">Platform</p>
              <div className="mt-4 space-y-3 text-sm">
                <a href="#platform" className="block text-[#64748B] hover:text-[#172033]">AI Agents</a>
                <a href="#how-it-works" className="block text-[#64748B] hover:text-[#172033]">How It Works</a>
                <a href="#solutions" className="block text-[#64748B] hover:text-[#172033]">Solutions</a>
                <a href="#about" className="block text-[#64748B] hover:text-[#172033]">Security & Control</a>
              </div>
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-[#94A3B8]">Workspace</p>
              <div className="mt-4 space-y-3 text-sm">
                <Link href="/login" className="block text-[#64748B] hover:text-[#172033]">Sign In</Link>
                <Link href="/register" className="block text-[#64748B] hover:text-[#172033]">Create Workspace</Link>
                <a href="mailto:hello@decisionos.app" className="block text-[#64748B] hover:text-[#172033]">Contact</a>
              </div>
            </div>
          </div>
          <div className="mt-10 border-t border-[#E2E8F0] pt-6 text-xs text-[#94A3B8]">© {new Date().getFullYear()} DecisionOS. All rights reserved.</div>
        </div>
      </footer>
    </main>
  );
}

function SparkleIcon() {
  return (
    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-[#4F46E5] text-white" aria-hidden="true">
      <span className="h-1.5 w-1.5 rotate-45 rounded-[1px] bg-white" />
    </span>
  );
}
