import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Briefcase,
  CalendarCheck,
  CalendarOff,
  CheckCircle2,
  GitBranch,
  Layers,
  ShieldAlert,
  Users,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, LoadingState, PageHeader } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { MONTH_NAMES, SEVERITY_COLORS } from "@/lib/utils";

const PIE_COLORS = ["#4f46e5", "#10b981", "#f59e0b", "#0ea5e9", "#8b5cf6"];

export function DashboardPage({ month, year, refreshKey }: { month: number; year: number; refreshKey: number }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    setError(null);
    api
      .getDashboard(month, year)
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [month, year, refreshKey]);

  if (loading) return <LoadingState label="Loading operations overview..." />;
  if (error) return <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>;
  if (!data) return null;

  const s = data.summary;
  const kpis = [
    { label: "Total Employees", value: s.total_employees, icon: Users, color: "text-indigo-600 bg-indigo-50 ring-indigo-100" },
    { label: "Active Brands", value: s.active_brands, icon: Briefcase, color: "text-emerald-600 bg-emerald-50 ring-emerald-100" },
    { label: "Operational Pods", value: s.operational_pods, icon: GitBranch, color: "text-sky-600 bg-sky-50 ring-sky-100" },
    { label: "Total Processes", value: s.total_processes, icon: Layers, color: "text-violet-600 bg-violet-50 ring-violet-100" },
    { label: "Working Today", value: s.employees_working_today, icon: CalendarCheck, color: "text-emerald-600 bg-emerald-50 ring-emerald-100" },
    { label: "On Leave / Off", value: s.employees_on_leave, icon: CalendarOff, color: "text-blue-600 bg-blue-50 ring-blue-100" },
    { label: "Coverage Gaps", value: s.coverage_gaps, icon: ShieldAlert, color: s.coverage_gaps > 0 ? "text-red-600 bg-red-50 ring-red-100" : "text-slate-600 bg-slate-100 ring-slate-200" },
    { label: "Open Conflicts", value: s.scheduling_conflicts, icon: AlertTriangle, color: s.scheduling_conflicts > 0 ? "text-amber-600 bg-amber-50 ring-amber-100" : "text-emerald-600 bg-emerald-50 ring-emerald-100" },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operations Overview"
        subtitle={
          <span className="flex flex-wrap items-center gap-2">
            <span>{MONTH_NAMES[month - 1]} {year}</span>
            <span className="text-slate-300">·</span>
            <span>Coverage Compliance: <strong className="tabular-nums text-slate-900">{s.coverage_compliance}%</strong></span>
            {s.active_roster_status && (
              <Badge className="bg-slate-100 text-slate-700 border-slate-200">{s.active_roster_status}</Badge>
            )}
          </span>
        }
        actions={
          <>
            <Button variant="outline" size="sm" onClick={() => navigate("/roster")}>
              Roster Calendar <ArrowRight className="h-3.5 w-3.5" />
            </Button>
            <Button variant="outline" size="sm" onClick={() => navigate("/conflicts")}>
              Conflicts ({s.scheduling_conflicts})
            </Button>
          </>
        }
      />

      {/* Coverage Compliance Bar */}
      <Card>
        <CardContent className="flex flex-col gap-2 py-3.5 px-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="text-xs font-medium text-slate-600">
            Monthly Brand-Process Coverage Compliance ({MONTH_NAMES[month - 1]} {year})
          </div>
          <div className="flex items-center gap-3 sm:w-80">
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
              <div
                className={`h-full rounded-full transition-all ${
                  s.coverage_compliance >= 95 ? "bg-emerald-500" : s.coverage_compliance >= 80 ? "bg-amber-500" : "bg-red-500"
                }`}
                style={{ width: `${Math.min(100, s.coverage_compliance)}%` }}
              />
            </div>
            <span className="tabular-nums text-xs font-semibold text-slate-900">{s.coverage_compliance}%</span>
          </div>
        </CardContent>
      </Card>

      {/* 8 KPI Cards */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <Card key={k.label} className="transition-shadow hover:shadow-md">
              <CardContent className="flex items-center justify-between p-4">
                <div>
                  <p className="text-xs font-medium text-slate-500">{k.label}</p>
                  <p className="tabular-nums mt-1.5 text-2xl font-bold tracking-tight text-slate-900">{k.value}</p>
                </div>
                <div className={`flex h-10 w-10 items-center justify-center rounded-xl ring-1 ${k.color}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Employee Distribution by Pod</CardTitle>
            <span className="text-xs text-slate-400">Active headcount</span>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.pod_distribution}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#64748b" }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748b" }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: "0.75rem", borderColor: "#e2e8f0", fontSize: "12px" }} />
                <Bar dataKey="employees" fill="#4f46e5" radius={[6, 6, 0, 0]} barSize={36} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Employee Allocation by Brand</CardTitle>
            <span className="text-xs text-slate-400">Assigned resources</span>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.brand_allocation}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#64748b" }} interval={0} angle={-20} textAnchor="end" height={52} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748b" }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: "0.75rem", borderColor: "#e2e8f0", fontSize: "12px" }} />
                <Bar dataKey="employees" fill="#10b981" radius={[6, 6, 0, 0]} barSize={26} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Process Staffing Share</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            {data.charts.process_staffing.length === 0 ? (
              <div className="flex h-full items-center justify-center text-xs text-slate-400">
                Generate a roster to view process shift distribution.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={data.charts.process_staffing} dataKey="shifts" nameKey="name" cx="50%" cy="50%" innerRadius={45} outerRadius={80} paddingAngle={2}>
                    {data.charts.process_staffing.map((_: any, i: number) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ borderRadius: "0.75rem", borderColor: "#e2e8f0", fontSize: "12px" }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Weekly Workforce Availability</CardTitle>
            <span className="text-xs text-slate-400">Daily headcount breakdown</span>
          </CardHeader>
          <CardContent className="h-64">
            {data.charts.weekly_availability.length === 0 ? (
              <div className="flex h-full items-center justify-center text-xs text-slate-400">
                Generate a roster to view daily workforce availability.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.charts.weekly_availability}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748b" }} axisLine={false} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748b" }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ borderRadius: "0.75rem", borderColor: "#e2e8f0", fontSize: "12px" }} />
                  <Bar dataKey="working" stackId="a" fill="#10b981" name="Working" radius={[0, 0, 0, 0]} />
                  <Bar dataKey="off" stackId="a" fill="#f59e0b" name="Weekly Off / Holiday" />
                  <Bar dataKey="leave" stackId="a" fill="#3b82f6" name="Leave / Comp-Off" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Alerts & Upcoming Leaves */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Operational Alerts</CardTitle>
            <Badge className="bg-slate-100 text-slate-700 border-slate-200">{data.alerts.length} active</Badge>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {data.alerts.length === 0 ? (
              <div className="flex items-center gap-2 py-4 text-sm text-emerald-700">
                <CheckCircle2 className="h-4 w-4" /> All operations healthy. Zero open alerts.
              </div>
            ) : (
              data.alerts.map((a: any, idx: number) => (
                <div key={idx} className="flex items-start justify-between gap-3 rounded-xl border border-slate-200/70 bg-slate-50/70 p-3">
                  <div className="text-xs text-slate-600">
                    <div className="font-semibold text-slate-900">{a.type.replace(/_/g, " ")}</div>
                    <div className="mt-0.5 leading-relaxed">{a.message}</div>
                  </div>
                  <Badge className={SEVERITY_COLORS[a.severity] || SEVERITY_COLORS.LOW}>{a.severity}</Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Upcoming Leaves & Comp-Offs</CardTitle>
            <Button variant="ghost" size="sm" onClick={() => navigate("/availability")}>
              Manage
            </Button>
          </CardHeader>
          <CardContent>
            {data.upcoming_leaves.length === 0 ? (
              <p className="py-4 text-xs text-slate-400">No upcoming leaves recorded.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {data.upcoming_leaves.map((l: any) => (
                  <div key={l.id} className="flex items-center justify-between py-2.5 text-xs">
                    <div>
                      <div className="font-medium text-slate-900">{l.employee_name}</div>
                      <div className="tabular-nums text-slate-500">{l.date} · {l.reason || "No reason"}</div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Badge className="bg-blue-50 text-blue-700 border-blue-200">{l.type}</Badge>
                      <Badge className={l.approval_status === "APPROVED" ? "bg-emerald-50 text-emerald-700 border-emerald-200" : "bg-amber-50 text-amber-700 border-amber-200"}>
                        {l.approval_status}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
