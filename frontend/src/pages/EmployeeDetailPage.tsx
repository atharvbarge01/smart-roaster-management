import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { STATUS_COLORS } from "@/lib/utils";
import { Assignment, AvailabilityRecord, Employee, Pod, RosterEntry } from "@/types";

export function EmployeeDetailPage({ month, year }: { month: number; year: number }) {
  const { id } = useParams();
  const empId = Number(id);
  const navigate = useNavigate();

  const [employee, setEmployee] = useState<Employee | null>(null);
  const [pod, setPod] = useState<Pod | null>(null);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [availabilities, setAvailabilities] = useState<AvailabilityRecord[]>([]);
  const [entries, setEntries] = useState<RosterEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.getEmployee(empId),
      api.listPods(),
      api.listAssignments({ employee_id: empId }),
      api.listAvailability({ employee_id: empId }),
      api.listRosters(),
    ])
      .then(async ([emp, pods, assigns, avails, rosters]) => {
        setEmployee(emp);
        setPod(pods.find((p: Pod) => p.id === emp.pod_id) || null);
        setAssignments(assigns);
        setAvailabilities(avails);
        const match = rosters.find((r: any) => r.month === month && r.year === year) || rosters[0];
        if (match) {
          const detail = await api.getRoster(match.id);
          setEntries(detail.entries.filter((e: RosterEntry) => e.employee_id === empId));
        }
      })
      .finally(() => setLoading(false));
  }, [empId, month, year]);

  if (loading) return <div className="py-12 text-center text-sm text-slate-500">Loading employee profile...</div>;
  if (!employee) return <div className="text-sm text-red-600">Employee not found.</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Button variant="outline" size="sm" onClick={() => navigate("/employees")}>
          <ArrowLeft className="h-4 w-4" /> Back
        </Button>
        <div>
          <h1 className="text-xl font-bold text-slate-900">{employee.full_name}</h1>
          <p className="text-sm text-slate-500">{employee.employee_code} · {employee.designation}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader><CardTitle>Profile & Pod Info</CardTitle></CardHeader>
          <CardContent className="space-y-2 text-sm">
            <div><span className="text-slate-500">Email:</span> {employee.email}</div>
            <div><span className="text-slate-500">Phone:</span> {employee.phone || "-"}</div>
            <div><span className="text-slate-500">Pod:</span> {pod?.name || "Unassigned"}</div>
            <div><span className="text-slate-500">Pod Lead:</span> {pod?.pod_lead_name || "-"}</div>
            <div><span className="text-slate-500">Max Working Days/Wk:</span> {employee.max_working_days_per_week}</div>
            <div><span className="text-slate-500">Preferred Weekly Off:</span> {employee.preferred_weekly_off}</div>
            <div><span className="text-slate-500">Skills:</span> {employee.skills || "-"}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Brand & Process Assignments</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {assignments.length === 0 ? (
              <p className="text-xs text-slate-400">No assignments.</p>
            ) : (
              assignments.map((a) => (
                <div key={a.id} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-xs">
                  <div>
                    <div className="font-semibold text-slate-900">{a.brand_name}</div>
                    <div className="text-slate-500">{a.process_name}</div>
                  </div>
                  <Badge className={a.assignment_type === "PRIMARY" ? "bg-indigo-50 text-indigo-700 border-indigo-200" : "bg-slate-100 text-slate-700 border-slate-200"}>
                    {a.assignment_type}
                  </Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Planned Leaves & Availability</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {availabilities.length === 0 ? (
              <p className="text-xs text-slate-400">No leave or availability records.</p>
            ) : (
              availabilities.map((av) => (
                <div key={av.id} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-xs">
                  <div>
                    <div className="font-semibold text-slate-900">{av.date}</div>
                    <div className="text-slate-500">{av.reason || av.availability_type}</div>
                  </div>
                  <Badge className="bg-blue-50 text-blue-700 border-blue-200">{av.availability_type}</Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Monthly Working Schedule</CardTitle></CardHeader>
        <CardContent>
          {entries.length === 0 ? (
            <p className="text-xs text-slate-400">No roster entries found for this period. Generate a roster first.</p>
          ) : (
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 md:grid-cols-7">
              {entries.map((e) => (
                <div key={e.id} className={`rounded-lg border p-2.5 text-xs ${STATUS_COLORS[e.assignment_status] || "bg-slate-50 border-slate-200"}`}>
                  <div className="font-semibold">{e.date}</div>
                  <div className="mt-1 font-medium">{e.assignment_status}</div>
                  {e.brand_name && <div className="mt-0.5 truncate">{e.brand_name} ({e.process_code})</div>}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

