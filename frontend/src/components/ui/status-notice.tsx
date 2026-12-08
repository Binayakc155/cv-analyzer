import { Info, ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";

export function StatusNotice({ title, children, review = false }: { title: string; children: React.ReactNode; review?: boolean }) {
  return <div className={cn("flex gap-3 rounded-lg border p-4 text-sm", review ? "border-warning/30 bg-warning/5" : "border-primary/20 bg-primary/5")} role="note">{review ? <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden="true" /> : <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden="true" />}<div><p className="font-medium">{title}</p><div className="mt-1 text-muted-foreground">{children}</div></div></div>;
}
