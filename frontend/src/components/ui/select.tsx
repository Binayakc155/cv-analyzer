import { cn } from "@/lib/utils";
export function Select({ className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) { return <select className={cn("h-10 w-full rounded-md border bg-background px-3 text-sm shadow-sm transition-colors duration-150 hover:border-primary/50 focus:border-primary disabled:cursor-not-allowed disabled:opacity-50", className)} {...props} />; }
