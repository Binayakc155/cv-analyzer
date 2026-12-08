"use client";
import { cn } from "@/lib/utils";

export function Tabs({ tabs, active, onChange }: { tabs: Array<{ id: string; label: string }>; active: string; onChange?: (id: string) => void }) {
  return <div className="flex gap-1 border-b" role="tablist">{tabs.map((tab) => <button key={tab.id} type="button" role="tab" aria-selected={active === tab.id} onClick={() => onChange?.(tab.id)} className={cn("border-b-2 px-3 py-2 text-sm text-muted-foreground", active === tab.id ? "border-primary font-medium text-primary" : "border-transparent hover:text-foreground")}>{tab.label}</button>)}</div>;
}
