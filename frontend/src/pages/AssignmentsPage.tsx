import React, { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { Badge, Button, Card, CardContent, Input, Modal, Select } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { Assignment, Brand, Employee, Process } from "@/types";

export function AssignmentsPage() {
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [brands, setBrands] = useState<Brand[]>([]);
  const [processes, setProcesses] = useState<Process[]>([]);

  const [filterEmp, setFilterEmp] = useState("");
  const [filterBrand, setFilterBrand] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    employee_id: "",
    brand_id: "",
    process_id: "",
    start_date: "2026-01-01",
    assignment_type: "PRIMARY",
  });
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    const [a, e, b, p] = await Promise.all([
      api.listAssignments({ employee_id: filterEmp || undefined, brand_id: filterBrand || undefined }),
      api.listEmployees({ employment_status: "ACTIVE" }),
      api.listBrands(),
      api.listProcesses(),
    ]);
    setAssignments(a);
    setEmployees(e);
    setBrands(b);
    setProcesses(p);
  };

  useEffect(() => {
    load();
  }, [filterEmp, filterBrand]);

  const handleSubmit = async (ev: React.FormEvent) => {
    ev.preventDefault();
    setError(null);
    try {
      await api.createAssignment({
        employee_id: Number(form.employee_id),
        brand_id: Number(form.brand_id),
        process_id: Number(form.process_id),
        start_date: form.start_date,
        assignment_type: form.assignment_type,
        active_status: true,
      });
      setModalOpen(false);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Employee Assignments</h1>
          <p className="text-sm text-slate-500">Many-to-many mapping of employees to brands and processes.</p>
        </div>
        <Button
          variant="secondary"
          onClick={() => {
            setForm({
              employee_id: employees[0]?.id ? String(employees[0].id) : "",
              brand_id: brands[0]?.id ? String(brands[0].id) : "",
              process_id: processes[0]?.id ? String(processes[0].id) : "",
              start_date: new Date().toISOString().slice(0, 10),
              assignment_type: "PRIMARY",
            });
            setError(null);
            setModalOpen(true);
          }}
        >
          <Plus className="h-4 w-4" /> New Assignment
        </Button>
      </div>

      <Card>
        <CardContent className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
          <Select value={filterEmp} onChange={(e) => setFilterEmp(e.target.value)}>
            <option value="">Filter by Employee (All)</option>
            {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
          </Select>
          <Select value={filterBrand} onChange={(e) => setFilterBrand(e.target.value)}>
            <option value="">Filter by Brand (All)</option>
            {brands.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
          </Select>
        </CardContent>
      </Card>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Employee</th>
                <th className="px-4 py-3">Brand</th>
                <th className="px-4 py-3">Process</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Period</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {assignments.map((a) => (
                <tr key={a.id} className="hover:bg-slate-50/70">
                  <td className="px-4 py-3 font-medium text-slate-900">{a.employee_name}</td>
                  <td className="px-4 py-3 text-slate-700">{a.brand_name}</td>
                  <td className="px-4 py-3 text-slate-700">{a.process_name} ({a.process_code})</td>
                  <td className="px-4 py-3">
                    <Badge className={a.assignment_type === "PRIMARY" ? "bg-indigo-50 text-indigo-700 border-indigo-200" : "bg-slate-100 text-slate-700 border-slate-200"}>
                      {a.assignment_type}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {a.start_date} {a.end_date ? `→ ${a.end_date}` : "→ Ongoing"}
                  </td>
                  <td className="px-4 py-3">
                    <Badge className={a.active_status ? "bg-emerald-50 text-emerald-700 border-emerald-200" : "bg-slate-100 text-slate-500 border-slate-200"}>
                      {a.active_status ? "Active" : "Ended"}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 text-right">
                    {a.active_status && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={async () => {
                          await api.deleteAssignment(a.id);
                          load();
                        }}
                      >
                        <Trash2 className="h-3.5 w-3.5 text-red-600" />
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Assign Employee to Brand & Process">
        <form onSubmit={handleSubmit} className="space-y-3">
          {error && <div className="rounded bg-red-50 p-2 text-xs text-red-700">{error}</div>}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Employee</label>
            <Select required value={form.employee_id} onChange={(e) => setForm({ ...form, employee_id: e.target.value })}>
              {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name} ({e.employee_code})</option>)}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Brand</label>
            <Select required value={form.brand_id} onChange={(e) => setForm({ ...form, brand_id: e.target.value })}>
              {brands.filter((b) => b.active_status).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Process</label>
            <Select required value={form.process_id} onChange={(e) => setForm({ ...form, process_id: e.target.value })}>
              {processes.filter((p) => p.active_status).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </Select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Assignment Type</label>
              <Select value={form.assignment_type} onChange={(e) => setForm({ ...form, assignment_type: e.target.value })}>
                <option value="PRIMARY">PRIMARY</option>
                <option value="SECONDARY">SECONDARY</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Start Date</label>
              <Input type="date" required value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit" variant="secondary">Save Assignment</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

