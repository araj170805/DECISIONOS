"use client";

import React from "react";
import { AlertTriangle, Inbox, Loader2 } from "lucide-react";

export function Card({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`rounded-2xl border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(23,32,51,0.04)] ${className}`}
    >
      {children}
    </div>
  );
}

export function Badge({
  children,
  variant = "neutral",
  className = "",
}: {
  children: React.ReactNode;
  variant?: "neutral" | "indigo" | "teal" | "success" | "warning" | "danger";
  className?: string;
}) {
  const styles: Record<string, string> = {
    neutral: "bg-[#F1F5F9] text-[#475569] border-[#E2E8F0]",
    indigo: "bg-[#EEF2FF] text-[#4F46E5] border-[#C7D2FE]",
    teal: "bg-[#F0FDFA] text-[#0D9488] border-[#99F6E4]",
    success: "bg-[#F0FDF4] text-[#16A34A] border-[#BBF7D0]",
    warning: "bg-[#FFFBEB] text-[#D97706] border-[#FDE68A]",
    danger: "bg-[#FEF2F2] text-[#DC2626] border-[#FECACA]",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${styles[variant]} ${className}`}
    >
      {children}
    </span>
  );
}

export function Button({
  children,
  variant = "primary",
  size = "md",
  loading = false,
  className = "",
  disabled,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "outline" | "danger" | "ghost";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
}) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-xl font-medium transition-all focus:outline-none focus:ring-2 focus:ring-[#4F46E5]/30 disabled:opacity-50 disabled:cursor-not-allowed";
  const variants: Record<string, string> = {
    primary: "bg-[#4F46E5] text-white hover:bg-[#4338CA] shadow-xs",
    secondary: "bg-[#0D9488] text-white hover:bg-[#0F766E] shadow-xs",
    outline: "border border-[#E2E8F0] bg-white text-[#172033] hover:bg-[#F8FAFC]",
    danger: "bg-[#DC2626] text-white hover:bg-[#B91C1C]",
    ghost: "text-[#64748B] hover:text-[#172033] hover:bg-[#F1F5F9]",
  };
  const sizes: Record<string, string> = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-4 py-2 text-sm",
    lg: "px-5 py-2.5 text-sm",
  };
  return (
    <button
      disabled={disabled || loading}
      className={`${base} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
}

export function Skeleton({ className = "h-6 w-full" }: { className?: string }) {
  return <div className={`animate-pulse rounded-lg bg-[#E2E8F0]/70 ${className}`} />;
}

export function EmptyState({
  title,
  description,
  action,
  icon,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
  icon?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#E2E8F0] bg-white p-10 text-center">
      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#F1F5F9] text-[#64748B] mb-3">
        {icon || <Inbox className="h-5 w-5" />}
      </div>
      <h3 className="text-sm font-semibold text-[#172033]">{title}</h3>
      <p className="mt-1 max-w-md text-xs text-[#64748B] leading-relaxed">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="rounded-2xl border border-[#FECACA] bg-[#FEF2F2] p-5 flex items-start gap-3">
      <AlertTriangle className="h-5 w-5 text-[#DC2626] shrink-0 mt-0.5" />
      <div className="flex-1">
        <h4 className="text-sm font-semibold text-[#991B1B]">{title}</h4>
        <p className="text-xs text-[#B91C1C] mt-1">{message}</p>
        {onRetry && (
          <Button variant="outline" size="sm" onClick={onRetry} className="mt-3">
            Try Again
          </Button>
        )}
      </div>
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  variant = "danger",
  loading = false,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  variant?: "danger" | "primary";
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#172033]/30 backdrop-blur-[1px] p-4">
      <div className="w-full max-w-md rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-xl">
        <h3 className="text-base font-semibold text-[#172033]">{title}</h3>
        <p className="mt-2 text-sm text-[#64748B] leading-relaxed">{description}</p>
        <div className="mt-6 flex items-center justify-end gap-2">
          <Button variant="outline" onClick={onCancel} disabled={loading}>
            Cancel
          </Button>
          <Button variant={variant} onClick={onConfirm} loading={loading}>
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
}
