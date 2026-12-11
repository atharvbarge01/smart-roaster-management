import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { MONTH_NAMES } from "@/lib/utils";

export function ReportsPage({ month, year }: { month: number; year: number }) {
  const [rosterId, setRosterId] = useState<number | null>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .listRosters()
      .then(async (rosters) => {
        const match = rosters.find((r: any) => r.month === month && r.year === year) || rosters[0];
        if (match) {
          setRosterId(match.id);
          const data = await api.getAnalytics(match.id);
          setAnalytics(data);
        } else {
          setRosterId(null);
          setAnalytics(null);
        }
      })
      .finally(() => setLoading(false));
  }, [month, year]);

  if (loading) return <div className="py-12 text-center text-sm text-slate-500">Loading analytics...</div>;
  if (!rosterId || !analytics) {
    return (
      <Card>
        <CardContent className="py-12 text-center text-sm text-slate-500">
          Generate a roster for {MONTH_NAMES[month - 1]} {year} to view analytics and export reports.
        </CardContent>
      </Card>
    );
  }

  const exports = [
    { type: "monthly", label: "Complete Monthly Roster" },
    { type: "employee", label: "Employee-wise Roster" },
    { type: "brand", label: "Brand-wise Roster" },
    { type: "coverage", label: "Process & Brand Coverage" },
    { type: "conflicts", label: "Conflict Report" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Reports & Analytics</h1>
        <p className="text-sm text-slate-500">
          {MONTH_NAMES[analytics.month - 1]} {analytics.year} · Utilization, pod workload, and CSV/Excel exports.
        </p>
      </div>

      {/* Export Bar */}
      <Card>
        <CardHeader><CardTitle>Export Reports (CSV & Excel)</CardTitle></CardHeader>
        <CardContent className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {exports.map((ex) => (
            <div key={ex.type} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs">
              <span className="font-semibold text-slate-800">{ex.label}</span>
              <div className="flex gap-1.5">
                <a href={api.exportUrl(rosterId, ex.type, "csv")} download>
                  <Button variant="outline" size="sm"><Download className="h-3 w-3" /> CSV</Button>
                </a>
                <a href={api.exportUrl(rosterId, ex.type, "xlsx")} download>
                  <Button variant="secondary" size="sm"><Download className="h-3 w-3" /> XLSX</Button>
                </a>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Pod Workload & Conflict Summary */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Pod-wise Workload (Working Days)</CardTitle></CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.pod_workload}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="working_days" fill="#4f46e5" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Conflict Breakdown</CardTitle></CardHeader>
          <CardContent className="grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-lg bg-slate-50 p-4 border border-slate-200">
              <div className="text-xs text-slate-500">Total Conflicts</div>
              <div className="text-2xl font-bold text-slate-900">{analytics.conflict_summary.total}</div>
            </div>
            <div className="rounded-lg bg-red-50 p-4 border border-red-200">
              <div className="text-xs text-red-600">Open Conflicts</div>
              <div className="text-2xl font-bold text-red-700">{analytics.conflict_summary.open}</div>
            </div>
            <div className="rounded-lg bg-emerald-50 p-4 border border-emerald-200">
              <div className="text-xs text-emerald-600">Resolved</div>
              <div className="text-2xl font-bold text-emerald-700">{analytics.conflict_summary.resolved}</div>
            </div>
            <div className="rounded-lg bg-amber-50 p-4 border border-amber-200">
              <div className="text-xs text-amber-700">Critical / High</div>
              <div className="text-2xl font-bold text-amber-800">
                {analytics.conflict_summary.by_severity.CRITICAL + analytics.conflict_summary.by_severity.HIGH}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Employee Utilization Table */}
      <Card>
        <CardHeader><CardTitle>Monthly Employee Utilization</CardTitle></CardHeader>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Employee</th>
                <th className="px-4 py-3">Pod</th>
                <th className="px-4 py-3">Working</th>
                <th className="px-4 py-3">Weekly Offs</th>
                <th className="px-4 py-3">Leaves</th>
                <th className="px-4 py-3">Comp-Offs</th>
                <th className="px-4 py-3">Utilization</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {analytics.employee_utilization.map((u: any) => (
                <tr key={u.employee_id}>
                  <td className="px-4 py-2.5 font-medium text-slate-900">{u.employee_name}</td>
                  <td className="px-4 py-2.5 text-slate-600">{u.pod_name}</td>
                  <td className="px-4 py-2.5 font-semibold text-emerald-700">{u.working_days}</td>
                  <td className="px-4 py-2.5 text-amber-700">{u.weekly_offs}</td>
                  <td className="px-4 py-2.5 text-blue-700">{u.leaves}</td>
                  <td className="px-4 py-2.5 text-purple-700">{u.comp_offs}</td>
                  <td className="px-4 py-2.5">
                    <Badge className="bg-slate-100 text-slate-800 border-slate-200">{u.utilization_pct}%</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

