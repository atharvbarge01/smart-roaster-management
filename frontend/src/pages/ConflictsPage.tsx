import React, { useEffect, useState } from "react";
import { ArrowRightLeft, CheckCircle2, RefreshCw, Sparkles, UserCheck } from "lucide-react";
import { Badge, Button, Card, CardContent, Input, Modal, PageHeader, Select } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { SEVERITY_COLORS } from "@/lib/utils";
import { ConflictItem, Employee } from "@/types";

export function ConflictsPage({ month, year, onRosterUpdated }: { month: number; year: number; onRosterUpdated: () => void }) {
  const [rosterId, setRosterId] = useState<number | null>(null);
  const [conflicts, setConflicts] = useState<ConflictItem[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("OPEN");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const [resolving, setResolving] = useState<ConflictItem | null>(null);
  const [replacementId, setReplacementId] = useState("");

  const [impactModal, setImpactModal] = useState(false);
  const [impactForm, setImpactForm] = useState({
    employee_id: "",
    date: `${year}-${String(month).padStart(2, "0")}-15`,
    availability_type: "UNAVAILABLE",
    reason: "Unexpected emergency leave",
  });
  const [impactResult, setImpactResult] = useState<any>(null);

  const load = async () => {
    const [rosters, emps] = await Promise.all([api.listRosters(), api.listEmployees({ employment_status: "ACTIVE" })]);
    setEmployees(emps);
    const match = rosters.find((r: any) => r.month === month && r.year === year) || rosters[0];
    if (match) {
      setRosterId(match.id);
      const list = await api.listConflicts({
        roster_id: match.id,
        severity: severityFilter !== "ALL" ? severityFilter : undefined,
        resolution_status: statusFilter !== "ALL" ? statusFilter : undefined,
      });
      setConflicts(list);
    } else {
      setRosterId(null);
      setConflicts([]);
    }
  };

  useEffect(() => {
    load();
  }, [month, year, severityFilter, statusFilter]);

  const handleResolveAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resolving || !replacementId) return;
    setErr(null);
    try {
      const res = await api.resolveConflict(resolving.id, {
        resolution_action: "REASSIGN_EMPLOYEE",
        replacement_employee_id: Number(replacementId),
      });
      setMsg(res.message);
      setResolving(null);
      await load();
      onRosterUpdated();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const runAvailabilityChange = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rosterId) return;
    setErr(null);
    const res = await api.submitAvailabilityChange(rosterId, {
      employee_id: Number(impactForm.employee_id),
      date: impactForm.date,
      availability_type: impactForm.availability_type,
      reason: impactForm.reason,
      apply_replacement: false,
    });
    setImpactResult(res);
    await load();
    onRosterUpdated();
  };

  const applyBackupSuggestion = async (backupEmpId: number) => {
    if (!rosterId || !impactResult) return;
    const res = await api.submitAvailabilityChange(rosterId, {
      employee_id: Number(impactForm.employee_id),
      date: impactForm.date,
      availability_type: impactForm.availability_type,
      reason: impactForm.reason,
      replacement_employee_id: backupEmpId,
      apply_replacement: true,
    });
    setImpactResult(res);
    setMsg("Backup replacement applied and affected dates revalidated.");
    await load();
    onRosterUpdated();
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Conflicts, Validation & Change Impact"
        subtitle="Inspect scheduling violations, natural-language explanations, and handle mid-month availability changes."
        actions={
          rosterId && (
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={async () => {
                  await api.validateRoster(rosterId);
                  await load();
                  onRosterUpdated();
                }}
              >
                <RefreshCw className="h-3.5 w-3.5" /> Revalidate Roster
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  setImpactForm({
                    employee_id: employees[0]?.id ? String(employees[0].id) : "",
                    date: `${year}-${String(month).padStart(2, "0")}-15`,
                    availability_type: "UNAVAILABLE",
                    reason: "Unexpected emergency leave",
                  });
                  setImpactResult(null);
                  setImpactModal(true);
                }}
              >
                <ArrowRightLeft className="h-3.5 w-3.5" /> Handle Availability Change
              </Button>
            </>
          )
        }
      />

      {msg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" /> {msg}
        </div>
      )}
      {err && <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-medium text-red-700">{err}</div>}

      <Card>
        <CardContent className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
          <Select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}>
            <option value="ALL">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </Select>
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="OPEN">OPEN</option>
            <option value="RESOLVED">RESOLVED</option>
            <option value="ALL">ALL</option>
          </Select>
        </CardContent>
      </Card>

      <div className="space-y-3">
        {conflicts.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center text-sm text-emerald-700">
              <CheckCircle2 className="mx-auto mb-2 h-6 w-6" />
              No conflicts matching the selected filters.
            </CardContent>
          </Card>
        ) : (
          conflicts.map((c) => (
            <Card key={c.id} className="transition-shadow hover:shadow-md">
              <CardContent className="flex flex-wrap items-start justify-between gap-4 p-4">
                <div className="max-w-3xl space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge className={SEVERITY_COLORS[c.severity] || SEVERITY_COLORS.LOW}>{c.severity}</Badge>
                    <span className="text-xs font-semibold tracking-tight text-slate-900">{c.conflict_type.replace(/_/g, " ")}</span>
                    <span className="tabular-nums text-xs text-slate-400">· {c.date}</span>
                    {c.brand_name && <Badge className="bg-slate-100 text-slate-700 border-slate-200">{c.brand_name}</Badge>}
                    {c.process_name && <Badge className="bg-indigo-50 text-indigo-700 border-indigo-200">{c.process_name}</Badge>}
                  </div>
                  <p className="text-sm font-medium text-slate-800">{c.description}</p>
                  {c.ai_explanation && (
                    <div className="flex items-start gap-2 rounded-xl border border-indigo-100 bg-indigo-50/50 p-3 text-xs text-slate-700">
                      <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-600" />
                      <div>
                        <span className="font-semibold text-indigo-700">Explanation: </span>
                        {c.ai_explanation}
                      </div>
                    </div>
                  )}
                  <p className="text-xs text-slate-500">
                    <span className="font-semibold text-slate-700">Recommended Action:</span> {c.suggested_resolution}
                  </p>
                </div>

                {c.resolution_status === "OPEN" && c.brand_id && c.process_id && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setResolving(c);
                      setReplacementId(employees[0]?.id ? String(employees[0].id) : "");
                    }}
                  >
                    <UserCheck className="h-3.5 w-3.5" /> Assign Backup
                  </Button>
                )}
              </CardContent>
            </Card>
          ))
        )}
      </div>

      <Modal open={!!resolving} onClose={() => setResolving(null)} title="Assign Backup Employee to Resolve Conflict">
        <form onSubmit={handleResolveAssign} className="space-y-3">
          <p className="text-xs text-slate-600">{resolving?.description}</p>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Select Replacement Employee</label>
            <Select required value={replacementId} onChange={(e) => setReplacementId(e.target.value)}>
              {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name} ({e.designation})</option>)}
            </Select>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setResolving(null)}>Cancel</Button>
            <Button type="submit" variant="secondary">Assign & Revalidate</Button>
          </div>
        </form>
      </Modal>

      <Modal open={impactModal} onClose={() => setImpactModal(false)} title="Post-Generation Availability Change & Impact Analysis" maxWidth="max-w-2xl">
        <form onSubmit={runAvailabilityChange} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Affected Employee</label>
              <Select required value={impactForm.employee_id} onChange={(e) => setImpactForm({ ...impactForm, employee_id: e.target.value })}>
                {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Date</label>
              <Input type="date" required value={impactForm.date} onChange={(e) => setImpactForm({ ...impactForm, date: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">New Status</label>
              <Select value={impactForm.availability_type} onChange={(e) => setImpactForm({ ...impactForm, availability_type: e.target.value })}>
                <option value="UNAVAILABLE">UNAVAILABLE</option>
                <option value="PLANNED_LEAVE">PLANNED_LEAVE</option>
                <option value="COMP_OFF">COMP_OFF</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Reason</label>
              <Input value={impactForm.reason} onChange={(e) => setImpactForm({ ...impactForm, reason: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end">
            <Button type="submit" variant="secondary">Mark Unavailable & Analyze Impact</Button>
          </div>
        </form>

        {impactResult && (
          <div className="mt-5 space-y-4 border-t border-slate-200 pt-4 text-xs">
            <div className="font-semibold text-slate-900">Change-Impact Summary ({impactResult.affected_date})</div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <div className="font-semibold text-slate-700">Previous Schedule</div>
                {impactResult.previous_schedule ? (
                  <div className="mt-1 text-slate-800">
                    {impactResult.previous_schedule.employee_name}: {impactResult.previous_schedule.status}{" "}
                    {impactResult.previous_schedule.brand_name && `(${impactResult.previous_schedule.brand_name} - ${impactResult.previous_schedule.process_name})`}
                  </div>
                ) : (
                  <div className="mt-1 text-slate-400">No entry found.</div>
                )}
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <div className="font-semibold text-slate-700">New / Replacement Schedule</div>
                {impactResult.new_schedule ? (
                  <div className="mt-1 font-medium text-emerald-700">
                    Replaced by {impactResult.new_schedule.employee_name} ({impactResult.new_schedule.status})
                  </div>
                ) : (
                  <div className="mt-1 text-amber-700">Awaiting backup assignment ({impactResult.date_conflicts.length} conflict(s) on date)</div>
                )}
              </div>
            </div>

            {impactResult.backup_suggestions.length > 0 && (
              <div>
                <div className="mb-2 font-semibold text-slate-800">Recommended Available Backup Employees:</div>
                <div className="space-y-1.5">
                  {impactResult.backup_suggestions.map((b: any) => (
                    <div key={b.employee_id} className="flex items-center justify-between rounded-xl border border-slate-200 px-3 py-2">
                      <div>
                        <span className="font-semibold text-slate-900">{b.full_name}</span> ·{" "}
                        <span className="text-slate-500">{b.match_type} ({b.weekly_days_worked}/{b.max_working_days_per_week} days this week)</span>
                      </div>
                      <Button size="sm" variant="secondary" onClick={() => applyBackupSuggestion(b.employee_id)}>
                        Approve Replacement
                      </Button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
