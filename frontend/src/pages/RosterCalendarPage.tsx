import React, { useEffect, useMemo, useState } from "react";
import { CalendarDays, CheckCircle2, ShieldCheck, Sparkles, UploadCloud } from "lucide-react";
import {
  AvatarInitials,
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  LoadingState,
  Modal,
  PageHeader,
  Select,
} from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { MONTH_NAMES, STATUS_COLORS, cn } from "@/lib/utils";
import { Brand, Employee, Pod, Process, RosterDetail, RosterEntry } from "@/types";

type ViewTab = "calendar" | "employee" | "brand" | "process" | "pod";
const WEEKDAY_HEADERS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function RosterCalendarPage({
  month,
  year,
  onGenerateRoster,
  onRosterUpdated,
}: {
  month: number;
  year: number;
  onGenerateRoster: () => Promise<void>;
  onRosterUpdated: () => void;
}) {
  const [roster, setRoster] = useState<RosterDetail | null>(null);
  const [coverage, setCoverage] = useState<any[]>([]);
  const [pods, setPods] = useState<Pod[]>([]);
  const [brands, setBrands] = useState<Brand[]>([]);
  const [processes, setProcesses] = useState<Process[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);

  const [view, setView] = useState<ViewTab>("calendar");
  const [podFilter, setPodFilter] = useState("");
  const [brandFilter, setBrandFilter] = useState("");
  const [processFilter, setProcessFilter] = useState("");
  const [empFilter, setEmpFilter] = useState("");

  // Day inspector modal (when clicking "+N more" on a calendar day)
  const [inspectDate, setInspectDate] = useState<string | null>(null);

  // Edit entry modal
  const [selectedEntry, setSelectedEntry] = useState<RosterEntry | null>(null);
  const [editForm, setEditForm] = useState({
    assignment_status: "WORKING",
    brand_id: "",
    process_id: "",
    notes: "",
  });

  const loadRoster = async () => {
    setLoading(true);
    setActionErr(null);
    try {
      const [rosters, p, b, pr, emps] = await Promise.all([
        api.listRosters(),
        api.listPods(),
        api.listBrands(),
        api.listProcesses(),
        api.listEmployees({ employment_status: "ACTIVE" }),
      ]);
      setPods(p);
      setBrands(b);
      setProcesses(pr);
      setEmployees(emps);

      const match = rosters.find((r: any) => r.month === month && r.year === year);
      if (match) {
        const [detail, cov] = await Promise.all([api.getRoster(match.id), api.getCoverage(match.id)]);
        setRoster(detail);
        setCoverage(cov);
      } else {
        setRoster(null);
        setCoverage([]);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRoster();
  }, [month, year]);

  const filteredEntries = useMemo(() => {
    if (!roster) return [];
    return roster.entries.filter((e) => {
      if (podFilter && String(e.pod_id) !== podFilter) return false;
      if (brandFilter && String(e.brand_id) !== brandFilter) return false;
      if (processFilter && String(e.process_id) !== processFilter) return false;
      if (empFilter && String(e.employee_id) !== empFilter) return false;
      return true;
    });
  }, [roster, podFilter, brandFilter, processFilter, empFilter]);

  const uniqueDates = useMemo(() => {
    if (!roster) return [];
    const set = new Set(roster.entries.map((e) => e.date));
    return Array.from(set).sort();
  }, [roster]);

  // Leading blank cells so Day 1 aligns with Monday..Sunday columns
  const leadingEmptyDays = useMemo(() => {
    if (uniqueDates.length === 0) return 0;
    const first = new Date(`${uniqueDates[0]}T00:00:00`);
    return (first.getDay() + 6) % 7; // Mon=0 .. Sun=6
  }, [uniqueDates]);

  const handleValidate = async () => {
    if (!roster) return;
    setActionErr(null);
    const res = await api.validateRoster(roster.id);
    setActionMsg(
      res.is_valid
        ? "Validation passed: Zero critical or high conflicts!"
        : `Validation found ${res.total_conflicts} conflict(s). Roster status: ${res.status}.`
    );
    await loadRoster();
    onRosterUpdated();
  };

  const handlePublish = async () => {
    if (!roster) return;
    setActionErr(null);
    try {
      const res = await api.publishRoster(roster.id);
      setActionMsg(res.message);
      await loadRoster();
      onRosterUpdated();
    } catch (err: any) {
      setActionErr(err.message);
    }
  };

  const openEntryModal = (entry: RosterEntry) => {
    setInspectDate(null);
    setSelectedEntry(entry);
    setEditForm({
      assignment_status: entry.assignment_status,
      brand_id: entry.brand_id ? String(entry.brand_id) : brands[0]?.id ? String(brands[0].id) : "",
      process_id: entry.process_id ? String(entry.process_id) : processes[0]?.id ? String(processes[0].id) : "",
      notes: entry.notes || "",
    });
    setActionErr(null);
  };

  const saveEntryEdit = async (ev: React.FormEvent) => {
    ev.preventDefault();
    if (!roster || !selectedEntry) return;
    setActionErr(null);
    try {
      await api.updateRosterEntry(roster.id, selectedEntry.id, {
        assignment_status: editForm.assignment_status,
        brand_id: editForm.assignment_status === "WORKING" && editForm.brand_id ? Number(editForm.brand_id) : null,
        process_id: editForm.assignment_status === "WORKING" && editForm.process_id ? Number(editForm.process_id) : null,
        notes: editForm.notes,
      });
      setSelectedEntry(null);
      setActionMsg("Roster entry updated and schedule revalidated.");
      await loadRoster();
      onRosterUpdated();
    } catch (err: any) {
      setActionErr(err.message);
    }
  };

  const hasFilters = Boolean(podFilter || brandFilter || processFilter || empFilter);

  return (
    <div className="space-y-5">
      <PageHeader
        title={`Roster Calendar — ${MONTH_NAMES[month - 1]} ${year}`}
        subtitle={
          roster ? (
            <span className="flex flex-wrap items-center gap-2">
              <Badge className="bg-slate-100 text-slate-800 border-slate-200">{roster.status}</Badge>
              <span>·</span>
              <span className="tabular-nums">{roster.open_conflicts} open conflict(s)</span>
            </span>
          ) : (
            "No roster generated for this month yet."
          )
        }
        actions={
          <>
            <Button
              variant="secondary"
              size="sm"
              onClick={async () => {
                await onGenerateRoster();
                await loadRoster();
              }}
            >
              <Sparkles className="h-3.5 w-3.5" /> {roster ? "Regenerate" : "Generate Roster"}
            </Button>
            {roster && (
              <>
                <Button variant="outline" size="sm" onClick={handleValidate}>
                  <ShieldCheck className="h-3.5 w-3.5" /> Validate
                </Button>
                <Button variant="primary" size="sm" onClick={handlePublish}>
                  <UploadCloud className="h-3.5 w-3.5" /> Publish
                </Button>
              </>
            )}
          </>
        }
      />

      {actionMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" /> {actionMsg}
        </div>
      )}
      {actionErr && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-medium text-red-700">{actionErr}</div>
      )}

      {/* Filters & Legend */}
      <Card>
        <CardContent className="space-y-3 p-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Select value={podFilter} onChange={(e) => setPodFilter(e.target.value)}>
              <option value="">All Pods</option>
              {pods.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </Select>
            <Select value={brandFilter} onChange={(e) => setBrandFilter(e.target.value)}>
              <option value="">All Brands</option>
              {brands.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
            </Select>
            <Select value={processFilter} onChange={(e) => setProcessFilter(e.target.value)}>
              <option value="">All Processes</option>
              {processes.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </Select>
            <Select value={empFilter} onChange={(e) => setEmpFilter(e.target.value)}>
              <option value="">All Employees</option>
              {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
            </Select>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium text-slate-500">Legend:</span>
              <Badge className={STATUS_COLORS.WORKING}>Working</Badge>
              <Badge className={STATUS_COLORS.WEEKLY_OFF}>Weekly Off</Badge>
              <Badge className={STATUS_COLORS.LEAVE}>Approved Leave</Badge>
              <Badge className={STATUS_COLORS.COMP_OFF}>Comp-Off</Badge>
              <Badge className={STATUS_COLORS.HOLIDAY}>Holiday</Badge>
              <Badge className={STATUS_COLORS.UNAVAILABLE}>Unavailable / Gap</Badge>
            </div>
            {hasFilters && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setPodFilter("");
                  setBrandFilter("");
                  setProcessFilter("");
                  setEmpFilter("");
                }}
              >
                Reset filters
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Segmented View Tabs */}
      <div className="inline-flex flex-wrap gap-1 rounded-xl border border-slate-200 bg-slate-100/80 p-1">
        {[
          { id: "calendar", label: "Monthly Calendar" },
          { id: "employee", label: "Employee-wise" },
          { id: "brand", label: "Brand-wise Coverage" },
          { id: "process", label: "Process-wise Coverage" },
          { id: "pod", label: "Pod-wise" },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setView(t.id as ViewTab)}
            className={cn(
              "rounded-lg px-3 py-1.5 text-xs font-medium transition-all",
              view === t.id
                ? "bg-white text-slate-900 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <LoadingState label="Loading monthly roster..." />
      ) : !roster ? (
        <EmptyState
          icon={CalendarDays}
          title={`No roster generated for ${MONTH_NAMES[month - 1]} ${year}`}
          description="Run the CP-SAT scheduling engine to generate a constraint-compliant monthly roster."
          action={
            <Button
              variant="secondary"
              onClick={async () => {
                await onGenerateRoster();
                await loadRoster();
              }}
            >
              <Sparkles className="h-4 w-4" /> Generate Monthly Roster
            </Button>
          }
        />
      ) : (
        <>
          {/* View 1: Mon-Sun Aligned Monthly Calendar */}
          {view === "calendar" && (
            <Card className="overflow-hidden">
              <div className="hidden lg:grid grid-cols-7 border-b border-slate-200 bg-slate-50 text-center text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                {WEEKDAY_HEADERS.map((wd) => (
                  <div key={wd} className="py-2.5">{wd}</div>
                ))}
              </div>
              <div className="grid grid-cols-1 gap-px bg-slate-200/70 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-7">
                {Array.from({ length: leadingEmptyDays }).map((_, i) => (
                  <div key={`empty-${i}`} className="hidden lg:block bg-slate-50/70 min-h-[140px]" />
                ))}
                {uniqueDates.map((dStr) => {
                  const dayEntries = filteredEntries.filter((e) => e.date === dStr);
                  const dayConflicts = roster.conflicts.filter((c) => c.date === dStr && c.resolution_status === "OPEN");
                  const workingCount = dayEntries.filter((e) => e.assignment_status === "WORKING").length;
                  const offCount = dayEntries.filter((e) => e.assignment_status === "WEEKLY_OFF").length;
                  const leaveCount = dayEntries.filter((e) => ["LEAVE", "COMP_OFF", "UNAVAILABLE"].includes(e.assignment_status)).length;
                  return (
                    <div
                      key={dStr}
                      className={cn(
                        "flex min-h-[145px] flex-col bg-white p-2.5 transition-colors hover:bg-slate-50/50",
                        dayConflicts.length > 0 && "bg-red-50/20"
                      )}
                    >
                      <div className="flex items-center justify-between">
                        <span className="tabular-nums text-xs font-semibold text-slate-900">
                          {Number(dStr.slice(8))} <span className="font-normal text-slate-400 lg:hidden">{MONTH_NAMES[month - 1].slice(0, 3)}</span>
                        </span>
                        {dayConflicts.length > 0 && (
                          <Badge className="bg-red-100 text-red-700 border-red-200">{dayConflicts.length} gap</Badge>
                        )}
                      </div>
                      <div className="mt-1.5 flex flex-wrap gap-1 text-[10px] tabular-nums">
                        <span className="rounded bg-emerald-50 px-1.5 py-0.5 font-medium text-emerald-700">{workingCount} W</span>
                        <span className="rounded bg-amber-50 px-1.5 py-0.5 font-medium text-amber-700">{offCount} Off</span>
                        {leaveCount > 0 && <span className="rounded bg-blue-50 px-1.5 py-0.5 font-medium text-blue-700">{leaveCount} L</span>}
                      </div>
                      <div className="mt-2 flex-1 space-y-1">
                        {dayEntries.slice(0, 3).map((e) => (
                          <button
                            key={e.id}
                            onClick={() => openEntryModal(e)}
                            className={`block w-full truncate rounded border px-1.5 py-0.5 text-left text-[10px] font-medium transition-opacity hover:opacity-80 ${STATUS_COLORS[e.assignment_status] || ""}`}
                            title={`${e.employee_name}: ${e.assignment_status}${e.brand_name ? ` - ${e.brand_name}` : ""}`}
                          >
                            {e.employee_name?.split(" ")[0]} · {e.brand_name ? `${e.brand_name} (${e.process_code})` : e.assignment_status}
                          </button>
                        ))}
                        {dayEntries.length > 3 && (
                          <button
                            onClick={() => setInspectDate(dStr)}
                            className="w-full rounded px-1 py-0.5 text-left text-[10px] font-medium text-indigo-600 hover:bg-indigo-50"
                          >
                            +{dayEntries.length - 3} more shifts →
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </Card>
          )}

          {/* View 2: Employee-wise Matrix */}
          {view === "employee" && (
            <Card className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 bg-slate-50 font-semibold uppercase text-slate-500">
                    <tr>
                      <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 border-r border-slate-200">Employee</th>
                      {uniqueDates.map((d) => (
                        <th key={d} className="tabular-nums px-1.5 py-3 text-center min-w-[36px]">{d.slice(8)}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {employees
                      .filter((emp) => !empFilter || String(emp.id) === empFilter)
                      .filter((emp) => !podFilter || String(emp.pod_id) === podFilter)
                      .map((emp) => {
                        const empEntries = filteredEntries.filter((e) => e.employee_id === emp.id);
                        return (
                          <tr key={emp.id} className="hover:bg-slate-50/60">
                            <td className="sticky left-0 z-10 bg-white px-4 py-2 font-medium text-slate-900 whitespace-nowrap border-r border-slate-200">
                              <div className="flex items-center gap-2">
                                <AvatarInitials name={emp.full_name} />
                                <span>{emp.full_name}</span>
                              </div>
                            </td>
                            {uniqueDates.map((d) => {
                              const entry = empEntries.find((e) => e.date === d);
                              if (!entry) return <td key={d} className="px-1 py-1 text-center text-slate-300">-</td>;
                              const short =
                                entry.assignment_status === "WORKING"
                                  ? entry.process_code || "W"
                                  : entry.assignment_status === "WEEKLY_OFF"
                                  ? "WO"
                                  : entry.assignment_status === "LEAVE"
                                  ? "L"
                                  : entry.assignment_status === "COMP_OFF"
                                  ? "CO"
                                  : entry.assignment_status === "HOLIDAY"
                                  ? "H"
                                  : "U";
                              return (
                                <td key={d} className="px-1 py-1.5 text-center">
                                  <button
                                    onClick={() => openEntryModal(entry)}
                                    className={`w-8 rounded border py-0.5 text-[10px] font-semibold transition-transform hover:scale-105 ${STATUS_COLORS[entry.assignment_status] || ""}`}
                                    title={`${entry.date}: ${entry.assignment_status} ${entry.brand_name || ""}`}
                                  >
                                    {short}
                                  </button>
                                </td>
                              );
                            })}
                          </tr>
                        );
                      })}
                  </tbody>
                </table>
              </div>
            </Card>
          )}

          {/* View 3: Brand-wise Coverage */}
          {view === "brand" && (
            <Card className="overflow-hidden">
              <CardHeader><CardTitle>Brand-wise Daily Coverage</CardTitle></CardHeader>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-3">Brand</th>
                      <th className="px-4 py-3">Process</th>
                      <th className="px-4 py-3">Operating Rule</th>
                      <th className="px-4 py-3">Min Staff</th>
                      <th className="px-4 py-3">Operating Days</th>
                      <th className="px-4 py-3">Covered</th>
                      <th className="px-4 py-3">Gaps</th>
                      <th className="px-4 py-3">Compliance</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {coverage
                      .filter((c) => !brandFilter || String(c.brand_id) === brandFilter)
                      .map((c, idx) => (
                        <tr key={idx} className="hover:bg-slate-50/70">
                          <td className="px-4 py-3 font-semibold text-slate-900">{c.brand_name}</td>
                          <td className="px-4 py-3 text-slate-700">{c.process_name}</td>
                          <td className="px-4 py-3 text-xs text-slate-500">{c.operating_type}</td>
                          <td className="tabular-nums px-4 py-3">{c.min_staff_required}</td>
                          <td className="tabular-nums px-4 py-3">{c.operating_days}</td>
                          <td className="tabular-nums px-4 py-3 font-medium text-emerald-700">{c.fully_covered_days}</td>
                          <td className="tabular-nums px-4 py-3 font-medium text-red-600">{c.gap_days}</td>
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-2">
                              <div className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-100">
                                <div
                                  className={`h-full rounded-full ${c.coverage_percentage === 100 ? "bg-emerald-500" : "bg-amber-500"}`}
                                  style={{ width: `${c.coverage_percentage}%` }}
                                />
                              </div>
                              <Badge className={c.coverage_percentage === 100 ? "bg-emerald-50 text-emerald-700 border-emerald-200" : "bg-amber-50 text-amber-700 border-amber-200"}>
                                {c.coverage_percentage}%
                              </Badge>
                            </div>
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}

          {/* View 4: Process-wise Coverage */}
          {view === "process" && (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {processes.map((proc) => {
                const procCov = coverage.filter((c) => c.process_id === proc.id);
                const procWorking = filteredEntries.filter((e) => e.process_id === proc.id && e.assignment_status === "WORKING").length;
                return (
                  <Card key={proc.id}>
                    <CardHeader>
                      <CardTitle>{proc.name} ({proc.code})</CardTitle>
                      <Badge className="bg-indigo-50 text-indigo-700 border-indigo-200 tabular-nums">{procWorking} shifts</Badge>
                    </CardHeader>
                    <CardContent className="space-y-2 text-xs">
                      {procCov.map((c, idx) => (
                        <div key={idx} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50/70 px-3 py-2">
                          <span className="font-medium text-slate-900">{c.brand_name} <span className="text-slate-400">({c.operating_type})</span></span>
                          <Badge className={c.gap_days === 0 ? "bg-emerald-50 text-emerald-700 border-emerald-200" : "bg-red-50 text-red-700 border-red-200"}>
                            {c.coverage_percentage}% ({c.gap_days} gaps)
                          </Badge>
                        </div>
                      ))}
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          )}

          {/* View 5: Pod-wise Roster */}
          {view === "pod" && (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {pods.map((pod) => {
                const podEntries = filteredEntries.filter((e) => e.pod_id === pod.id);
                const working = podEntries.filter((e) => e.assignment_status === "WORKING").length;
                const offs = podEntries.filter((e) => e.assignment_status === "WEEKLY_OFF").length;
                const leaves = podEntries.filter((e) => ["LEAVE", "COMP_OFF", "UNAVAILABLE"].includes(e.assignment_status)).length;
                return (
                  <Card key={pod.id}>
                    <CardHeader>
                      <div>
                        <CardTitle>{pod.name}</CardTitle>
                        <p className="text-xs text-slate-500">Lead: {pod.pod_lead_name || "Unassigned"}</p>
                      </div>
                      <Badge className="bg-sky-50 text-sky-700 border-sky-200">{pod.employee_count} employees</Badge>
                    </CardHeader>
                    <CardContent className="grid grid-cols-3 gap-3 text-center text-xs">
                      <div className="rounded-xl border border-emerald-100 bg-emerald-50/70 p-3">
                        <div className="tabular-nums text-lg font-bold text-emerald-700">{working}</div>
                        <div className="text-emerald-600">Working Shifts</div>
                      </div>
                      <div className="rounded-xl border border-amber-100 bg-amber-50/70 p-3">
                        <div className="tabular-nums text-lg font-bold text-amber-700">{offs}</div>
                        <div className="text-amber-600">Weekly Offs</div>
                      </div>
                      <div className="rounded-xl border border-blue-100 bg-blue-50/70 p-3">
                        <div className="tabular-nums text-lg font-bold text-blue-700">{leaves}</div>
                        <div className="text-blue-600">Leaves / Comp-Off</div>
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          )}
        </>
      )}

      {/* Day Inspector Modal */}
      <Modal open={!!inspectDate} onClose={() => setInspectDate(null)} title={`All Shifts on ${inspectDate}`} maxWidth="max-w-2xl">
        <div className="space-y-2">
          {filteredEntries
            .filter((e) => e.date === inspectDate)
            .map((e) => (
              <div key={e.id} className="flex items-center justify-between rounded-lg border border-slate-100 px-3 py-2 text-xs hover:bg-slate-50">
                <div className="flex items-center gap-2.5">
                  <AvatarInitials name={e.employee_name} />
                  <div>
                    <div className="font-semibold text-slate-900">{e.employee_name}</div>
                    <div className="text-slate-500">
                      {e.brand_name ? `${e.brand_name} · ${e.process_name}` : e.notes || "Non-working"}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge className={STATUS_COLORS[e.assignment_status] || ""}>{e.assignment_status}</Badge>
                  <Button variant="ghost" size="sm" onClick={() => openEntryModal(e)}>Edit</Button>
                </div>
              </div>
            ))}
        </div>
      </Modal>

      {/* Manual Edit Entry Modal */}
      <Modal open={!!selectedEntry} onClose={() => setSelectedEntry(null)} title={`Edit Entry — ${selectedEntry?.employee_name} (${selectedEntry?.date})`}>
        <form onSubmit={saveEntryEdit} className="space-y-3">
          {actionErr && <div className="rounded-lg bg-red-50 p-2.5 text-xs text-red-700">{actionErr}</div>}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Assignment Status</label>
            <Select value={editForm.assignment_status} onChange={(e) => setEditForm({ ...editForm, assignment_status: e.target.value })}>
              <option value="WORKING">WORKING</option>
              <option value="WEEKLY_OFF">WEEKLY_OFF</option>
              <option value="LEAVE">LEAVE</option>
              <option value="COMP_OFF">COMP_OFF</option>
              <option value="HOLIDAY">HOLIDAY</option>
              <option value="UNAVAILABLE">UNAVAILABLE</option>
            </Select>
          </div>
          {editForm.assignment_status === "WORKING" && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Brand</label>
                <Select value={editForm.brand_id} onChange={(e) => setEditForm({ ...editForm, brand_id: e.target.value })}>
                  {brands.filter((b) => b.active_status).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Process</label>
                <Select value={editForm.process_id} onChange={(e) => setEditForm({ ...editForm, process_id: e.target.value })}>
                  {processes.filter((p) => p.active_status).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </Select>
              </div>
            </div>
          )}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Notes</label>
            <Input value={editForm.notes} onChange={(e) => setEditForm({ ...editForm, notes: e.target.value })} placeholder="Reason for manual edit..." />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setSelectedEntry(null)}>Cancel</Button>
            <Button type="submit" variant="secondary">Save & Revalidate</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
