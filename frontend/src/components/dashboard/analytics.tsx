"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export type AnalyticsDatum = { label: string; value: number };

const COLORS = ["#4f46e5", "#0ea5e9", "#14b8a6", "#f59e0b", "#e11d48", "#64748b"];

function useReducedMotion() {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReduced(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  return reduced;
}

export function toAnalyticsData(values: Record<string, number | null> | undefined): AnalyticsDatum[] {
  if (!values) return [];
  return Object.entries(values)
    .flatMap(([label, value]) => typeof value === "number" && Number.isFinite(value) ? [{ label: label.replaceAll("_", " "), value }] : []);
}

export function AnalyticsEmptyState({ title = "No chart data", description = "No persisted measurement is available for this view." }: { title?: string; description?: string }) {
  return <EmptyState title={title} description={description} />;
}

export function AnalyticsBarChart({ title, description, data }: { title: string; description?: string; data: AnalyticsDatum[] }) {
  const reducedMotion = useReducedMotion();
  return <Card><CardHeader><CardTitle>{title}</CardTitle>{description && <p className="text-sm text-muted-foreground">{description}</p>}</CardHeader><CardContent>{data.length === 0 ? <AnalyticsEmptyState /> : <><div className="h-64 w-full" role="img" aria-label={`${title} bar chart`}><ResponsiveContainer width="100%" height="100%"><BarChart data={data} margin={{ top: 8, right: 8, left: -20, bottom: 8 }}><CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" /><XAxis dataKey="label" tick={{ fontSize: 11 }} interval={0} angle={-20} textAnchor="end" height={50} /><YAxis allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip /><Bar dataKey="value" name="Count" fill="#4f46e5" radius={[4, 4, 0, 0]} isAnimationActive={!reducedMotion} animationDuration={200} animationEasing="ease-out" /></BarChart></ResponsiveContainer></div><AnalyticsTable title={title} data={data} /></>}</CardContent></Card>;
}

export function AnalyticsDonutChart({ title, description, data }: { title: string; description?: string; data: AnalyticsDatum[] }) {
  const reducedMotion = useReducedMotion();
  const allZero = data.length > 0 && data.every((item) => item.value === 0);
  return <Card><CardHeader><CardTitle>{title}</CardTitle>{description && <p className="text-sm text-muted-foreground">{description}</p>}</CardHeader><CardContent>{data.length === 0 ? <AnalyticsEmptyState /> : <>{allZero ? <p className="mb-3 text-sm text-muted-foreground">All persisted categories currently have a value of zero.</p> : <div className="h-64 w-full" role="img" aria-label={`${title} donut chart`}><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={data} dataKey="value" nameKey="label" cx="50%" cy="50%" innerRadius={55} outerRadius={88} paddingAngle={2} labelLine={false} isAnimationActive={!reducedMotion} animationDuration={200} animationEasing="ease-out">{data.map((item, index) => <Cell key={`${item.label}-${index}`} fill={COLORS[index % COLORS.length]} />)}</Pie><Tooltip /><Legend /></PieChart></ResponsiveContainer></div>}<AnalyticsTable title={title} data={data} /></>}</CardContent></Card>;
}

export function AnalyticsTable({ title, data }: { title: string; data: AnalyticsDatum[] }) {
  return <div className="mt-3 overflow-auto"><table className="w-full text-xs" aria-label={`${title} data table`}><caption className="sr-only">{title} data table</caption><thead className="border-b text-left uppercase tracking-wide text-muted-foreground"><tr><th className="px-2 py-1">Category</th><th className="px-2 py-1 text-right">Count</th></tr></thead><tbody>{data.map((item) => <tr className="border-b last:border-0" key={item.label}><th scope="row" className="px-2 py-1 text-left font-normal capitalize">{item.label}</th><td className="px-2 py-1 text-right">{item.value}</td></tr>)}</tbody></table></div>;
}

export function ProgressSummary({ title, data, total, note }: { title: string; data: Record<string, number | null>; total?: number | null; note?: string }) {
  const rows = toAnalyticsData(data);
  const calculatedTotal = total ?? rows.reduce((sum, item) => sum + item.value, 0);
  return <Card><CardHeader><CardTitle>{title}</CardTitle>{note && <p className="text-sm text-muted-foreground">{note}</p>}</CardHeader><CardContent>{rows.length === 0 || calculatedTotal === 0 ? <AnalyticsEmptyState /> : <div className="space-y-3">{rows.map((item) => { const percent = calculatedTotal > 0 ? (item.value / calculatedTotal) * 100 : 0; return <div key={item.label}><div className="mb-1 flex justify-between gap-3 text-sm"><span className="capitalize">{item.label}</span><span className="text-muted-foreground">{item.value}</span></div><div className="h-2 rounded-full bg-muted" aria-hidden="true"><div className="progress-fill h-2 rounded-full bg-primary" style={{ width: `${Math.min(100, Math.max(0, percent))}%` }} /></div><span className="sr-only">{item.label}: {item.value} of {calculatedTotal}</span></div>; })}</div>}</CardContent></Card>;
}
