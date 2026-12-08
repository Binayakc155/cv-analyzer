import { ArrowDownRight, ArrowUpRight } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

export function MetricCard({ label, value, detail, trend }: { label: string; value: string; detail: string; trend?: "up" | "down" }) {
  return <Card><CardContent className="p-5"><p className="text-sm text-muted-foreground">{label}</p><div className="mt-3 flex items-end justify-between gap-3"><p className="text-2xl font-semibold tracking-tight">{value}</p>{trend && <span className={trend === "up" ? "text-success" : "text-danger"}>{trend === "up" ? <ArrowUpRight className="h-5 w-5" /> : <ArrowDownRight className="h-5 w-5" />}<span className="sr-only">{trend} trend</span></span>}</div><p className="mt-2 text-xs text-muted-foreground">{detail}</p></CardContent></Card>;
}
