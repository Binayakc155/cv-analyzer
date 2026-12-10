import { cn } from "@/lib/utils";

export function Input({ className, ...props }: React.InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn("flex h-10 w-full rounded-md border bg-background px-3 py-2 text-sm shadow-sm transition-colors duration-150 placeholder:text-muted-foreground hover:border-primary/50 focus:border-primary disabled:cursor-not-allowed disabled:opacity-50", className)} {...props} />;
}
