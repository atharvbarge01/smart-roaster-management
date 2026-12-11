import React, { useEffect, useState } from "react";
import { Check, Plus, Trash2, X } from "lucide-react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Modal, Select } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { AvailabilityRecord, Employee, PublicHoliday } from "@/types";

export function AvailabilityPage({ month, year }: { month: number; year: number }) {
  const [records, setRecords] = useState<AvailabilityRecord[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [holidays, setHolidays] = useState<PublicHoliday[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    employee_id: "",
    date: `${year}-${String(month).padStart(2, "0")}-15`,
    availability_type: "PLANNED_LEAVE",
    reason: "",
    approval_status: "APPROVED",
  });
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    const [av, emps, hols] = await Promise.all([
      api.listAvailability({ month, year }),
      api.listEmployees({ employment_status: "ACTIVE" }),
      api.listHolidays(),
    ]);
    setRecords(av);
    setEmployees(emps);
    setHolidays(hols);
  };

  useEffect(() => {
    load();
  }, [month, year]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.createAvailability({
        ...form,
        employee_id: Number(form.employee_id),
      });
      setModalOpen(false);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const updateApproval = async (id: number, status: string) => {
    await api.updateAvailability(id, { approval_status: status });
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Leaves, Comp-Offs & Availability</h1>
          <p className="text-sm text-slate-500">Approved leaves and comp-offs are enforced as hard constraints by the scheduling engine.</p>
        </div>
        <Button
          variant="secondary"
          onClick={() => {
            setForm({
              employee_id: employees[0]?.id ? String(employees[0].id) : "",
              date: `${year}-${String(month).padStart(2, "0")}-15`,
              availability_type: "PLANNED_LEAVE",
              reason: "",
              approval_status: "APPROVED",
            });
            setError(null);
            setModalOpen(true);
          }}
        >
          <Plus className="h-4 w-4" /> Add Leave / Availability
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader><CardTitle>Availability & Leave Records ({records.length})</CardTitle></CardHeader>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Employee</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Reason</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.length === 0 ? (
                  <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-400">No availability records for this month.</td></tr>
                ) : (
                  records.map((r) => (
                    <tr key={r.id}>
                      <td className="px-4 py-3 font-medium text-slate-900">{r.employee_name}</td>
                      <td className="px-4 py-3 text-slate-700">{r.date}</td>
                      <td className="px-4 py-3">
                        <Badge className="bg-blue-50 text-blue-700 border-blue-200">{r.availability_type}</Badge>
                      </td>
                      <td className="px-4 py-3">
                        <Badge className={
                          r.approval_status === "APPROVED" ? "bg-emerald-50 text-emerald-700 border-emerald-200" :
                          r.approval_status === "PENDING" ? "bg-amber-50 text-amber-700 border-amber-200" :
                          "bg-red-50 text-red-700 border-red-200"
                        }>
                          {r.approval_status}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500">{r.reason || "-"}</td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex gap-1">
                          {r.approval_status === "PENDING" && (
                            <>
                              <Button variant="ghost" size="sm" onClick={() => updateApproval(r.id, "APPROVED")} title="Approve">
                                <Check className="h-3.5 w-3.5 text-emerald-600" />
                              </Button>
                              <Button variant="ghost" size="sm" onClick={() => updateApproval(r.id, "REJECTED")} title="Reject">
                                <X className="h-3.5 w-3.5 text-red-600" />
                              </Button>
                            </>
                          )}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={async () => {
                              await api.deleteAvailability(r.id);
                              load();
                            }}
                          >
                            <Trash2 className="h-3.5 w-3.5 text-slate-500" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <CardHeader><CardTitle>Public Holidays</CardTitle></CardHeader>
          <CardContent className="space-y-2.5">
            {holidays.map((h) => (
              <div key={h.id} className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                <div className="font-semibold text-slate-900">{h.holiday_name}</div>
                <div className="mt-0.5 text-slate-500">{h.holiday_date} · {h.applicable_location}</div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add Leave / Availability Record">
        <form onSubmit={handleSubmit} className="space-y-3">
          {error && <div className="rounded bg-red-50 p-2 text-xs text-red-700">{error}</div>}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Employee</label>
            <Select required value={form.employee_id} onChange={(e) => setForm({ ...form, employee_id: e.target.value })}>
              {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
            </Select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Date</label>
              <Input type="date" required value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Type</label>
              <Select value={form.availability_type} onChange={(e) => setForm({ ...form, availability_type: e.target.value })}>
                <option value="PLANNED_LEAVE">PLANNED_LEAVE</option>
                <option value="COMP_OFF">COMP_OFF</option>
                <option value="WEEKLY_OFF">WEEKLY_OFF</option>
                <option value="UNAVAILABLE">UNAVAILABLE</option>
              </Select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Approval Status</label>
            <Select value={form.approval_status} onChange={(e) => setForm({ ...form, approval_status: e.target.value })}>
              <option value="APPROVED">APPROVED</option>
              <option value="PENDING">PENDING</option>
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Reason</label>
            <Input value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit" variant="secondary">Save Record</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

