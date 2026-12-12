"use client";

import React from "react";
import { AlertTriangle } from "lucide-react";
import { Button, Card } from "@/components/ui/Primitives";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F8FAFC] p-4">
      <Card className="max-w-md w-full p-6 space-y-4 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FEF2F2] text-[#DC2626]">
          <AlertTriangle className="h-6 w-6" />
        </div>
        <h2 className="text-lg font-bold text-[#172033]">Something went wrong</h2>
        <p className="text-xs text-[#64748B] leading-relaxed">
          {error.message || "An unexpected client error occurred while rendering this view."}
        </p>
        <div className="flex justify-center gap-2">
          <Button onClick={reset}>Retry View</Button>
          <Button variant="outline" onClick={() => (window.location.href = "/dashboard")}>
            Return to Dashboard
          </Button>
        </div>
      </Card>
    </div>
  );
}
