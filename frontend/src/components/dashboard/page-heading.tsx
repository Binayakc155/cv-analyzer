import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export function PageHeading({ eyebrow, title, description, status, className }: { eyebrow?: string; title: string; description: string; status?: string; className?: string }) {
  return <div className={cn("mb-8 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between", className)}><div>{eyebrow && <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-primary">{eyebrow}</p>}<h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{title}</h1><p className="mt-2 max-w-2xl text-sm text-muted-foreground">{description}</p></div>{status && <Badge tone="info">{status}</Badge>}</div>;
}
