"use client";
import { cn } from "@/lib/utils";

export function Tabs({ tabs, active, onChange }: { tabs: Array<{ id: string; label: string }>; active: string; onChange?: (id: string) => void }) {
  return <div className="flex gap-1 overflow-x-auto border-b" role="tablist" aria-label="Section tabs">{tabs.map((tab) => <button key={tab.id} id={`tab-${tab.id}`} type="button" role="tab" aria-selected={active === tab.id} tabIndex={active === tab.id ? 0 : -1} onClick={() => onChange?.(tab.id)} className={cn("shrink-0 border-b-2 px-3 py-2 text-sm text-muted-foreground transition-[color,border-color] duration-150 ease-[var(--ease-out)] motion-reduce:transition-none", active === tab.id ? "border-primary font-medium text-primary" : "border-transparent hover:text-foreground")}>{tab.label}</button>)}</div>;
}
