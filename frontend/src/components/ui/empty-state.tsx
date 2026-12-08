import { Inbox } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

export function EmptyState({ title, description }: { title: string; description: string }) {
  return <Card><CardContent className="flex flex-col items-center justify-center py-12 text-center"><Inbox className="mb-3 h-8 w-8 text-muted-foreground" aria-hidden="true" /><h3 className="font-semibold">{title}</h3><p className="mt-1 max-w-sm text-sm text-muted-foreground">{description}</p></CardContent></Card>;
}
