import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Edit2, Eye, Plus, Search, UserX } from "lucide-react";
import {
  AvatarInitials,
  Badge,
  Button,
  Card,
  CardContent,
  Input,
  LoadingState,
  Modal,
  PageHeader,
  Select,
} from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { Brand, Employee, Pod, Process } from "@/types";

const WEEKDAYS = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"];

export function EmployeesPage() {
  const [searchParams] = useSearchParams();
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [pods, setPods] = useState<Pod[]>([]);
  const [brands, setBrands] = useState<Brand[]>([]);
  const [processes, setProcesses] = useState<Process[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [podId, setPodId] = useState("");
  const [brandId, setBrandId] = useState("");
  const [processId, setProcessId] = useState("");
  const [statusFilter, setStatusFilter] = useState("ACTIVE");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Employee | null>(null);
  const [form, setForm] = useState({
    employee_code: "",
    full_name: "",
    email: "",
    phone: "",
    designation: "CX Associate",
    pod_id: "",
    employment_status: "ACTIVE",
    joining_date: "2026-01-01",
    max_working_days_per_week: 6,
    preferred_weekly_off: "SUNDAY",
    skills: "CS",
  });
  const [formError, setFormError] = useState<string | null>(null);
  const navigate = useNavigate();

  const loadData = async () => {
    setLoading(true);
    try {
      const [emps, p, b, pr] = await Promise.all([
        api.listEmployees({
          search,
          pod_id: podId || undefined,
          brand_id: brandId || undefined,
          process_id: processId || undefined,
          employment_status: statusFilter || undefined,
        }),
        api.listPods(),
        api.listBrands(),
        api.listProcesses(),
      ]);
      setEmployees(emps);
      setPods(p);
      setBrands(b);
      setProcesses(pr);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [search, podId, brandId, processId, statusFilter]);

  const openCreate = () => {
    setEditing(null);
    setForm({
      employee_code: `EMP-${String(employees.length + 1).padStart(3, "0")}`,
      full_name: "",
      email: "",
      phone: "",
      designation: "CX Associate",
      pod_id: pods[0]?.id ? String(pods[0].id) : "",
      employment_status: "ACTIVE",
      joining_date: new Date().toISOString().slice(0, 10),
      max_working_days_per_week: 6,
      preferred_weekly_off: "SUNDAY",
      skills: "CS",
    });
    setFormError(null);
    setModalOpen(true);
  };

  const openEdit = (e: Employee) => {
    setEditing(e);
    setForm({
      employee_code: e.employee_code,
      full_name: e.full_name,
      email: e.email,
      phone: e.phone || "",
      designation: e.designation,
      pod_id: e.pod_id ? String(e.pod_id) : "",
      employment_status: e.employment_status,
      joining_date: e.joining_date,
      max_working_days_per_week: e.max_working_days_per_week,
      preferred_weekly_off: e.preferred_weekly_off,
      skills: e.skills || "",
    });
    setFormError(null);
    setModalOpen(true);
  };

  const handleSubmit = async (ev: React.FormEvent) => {
    ev.preventDefault();
    setFormError(null);
    try {
      const payload = {
        ...form,
        pod_id: form.pod_id ? Number(form.pod_id) : null,
        max_working_days_per_week: Number(form.max_working_days_per_week),
      };
      if (editing) {
        await api.updateEmployee(editing.id, payload);
      } else {
        await api.createEmployee(payload);
      }
      setModalOpen(false);
      loadData();
    } catch (err: any) {
      setFormError(err.message);
    }
  };

  const handleDeactivate = async (emp: Employee) => {
    if (!confirm(`Deactivate ${emp.full_name}? Historical roster records will be preserved.`)) return;
    await api.deactivateEmployee(emp.id);
    loadData();
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Employees"
        subtitle={`Manage workforce profiles, pod memberships, and weekly-off preferences (${employees.length} shown).`}
        actions={
          <Button variant="secondary" onClick={openCreate}>
            <Plus className="h-4 w-4" /> Add Employee
          </Button>
        }
      />

      <Card>
        <CardContent className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <Input
              className="pl-9"
              placeholder="Search name, code, email..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <Select value={podId} onChange={(e) => setPodId(e.target.value)}>
            <option value="">All Pods</option>
            {pods.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </Select>
          <Select value={brandId} onChange={(e) => setBrandId(e.target.value)}>
            <option value="">All Brands</option>
            {brands.map((b) => (
              <option key={b.id} value={b.id}>{b.name}</option>
            ))}
          </Select>
          <Select value={processId} onChange={(e) => setProcessId(e.target.value)}>
            <option value="">All Processes</option>
            {processes.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </Select>
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="ACTIVE">Active</option>
            <option value="INACTIVE">Inactive</option>
          </Select>
        </CardContent>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50/90 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3">Employee</th>
                <th className="px-4 py-3">Pod</th>
                <th className="px-4 py-3">Designation</th>
                <th className="px-4 py-3">Max Days/Wk</th>
                <th className="px-4 py-3">Pref. Off</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr><td colSpan={7}><LoadingState label="Loading employees..." /></td></tr>
              ) : employees.length === 0 ? (
                <tr><td colSpan={7} className="px-4 py-10 text-center text-sm text-slate-400">No employees match the filters.</td></tr>
              ) : (
                employees.map((e) => (
                  <tr key={e.id} className="transition-colors hover:bg-slate-50/80">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        <AvatarInitials name={e.full_name} />
                        <div>
                          <button
                            onClick={() => navigate(`/employees/${e.id}`)}
                            className="font-medium text-slate-900 hover:text-indigo-600 text-left"
                          >
                            {e.full_name}
                          </button>
                          <div className="text-xs text-slate-500">{e.employee_code} · {e.email}</div>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{e.pod_name || "-"}</td>
                    <td className="px-4 py-3 text-slate-700">{e.designation}</td>
                    <td className="tabular-nums px-4 py-3 text-slate-700">{e.max_working_days_per_week} days</td>
                    <td className="px-4 py-3 text-xs font-medium text-slate-600">{e.preferred_weekly_off}</td>
                    <td className="px-4 py-3">
                      <Badge className={e.employment_status === "ACTIVE" ? "bg-emerald-50 text-emerald-700 border-emerald-200" : "bg-slate-100 text-slate-600 border-slate-200"}>
                        {e.employment_status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1">
                        <Button variant="ghost" size="sm" onClick={() => navigate(`/employees/${e.id}`)} title="View details">
                          <Eye className="h-3.5 w-3.5" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => openEdit(e)} title="Edit">
                          <Edit2 className="h-3.5 w-3.5" />
                        </Button>
                        {e.employment_status === "ACTIVE" && (
                          <Button variant="ghost" size="sm" onClick={() => handleDeactivate(e)} title="Deactivate">
                            <UserX className="h-3.5 w-3.5 text-red-600" />
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editing ? "Edit Employee" : "Add Employee"}>
        <form onSubmit={handleSubmit} className="space-y-3">
          {formError && <div className="rounded-lg bg-red-50 p-2.5 text-xs text-red-700">{formError}</div>}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Employee Code</label>
              <Input required value={form.employee_code} onChange={(e) => setForm({ ...form, employee_code: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Full Name</label>
              <Input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Email</label>
              <Input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Phone</label>
              <Input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Designation</label>
              <Input required value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Pod</label>
              <Select value={form.pod_id} onChange={(e) => setForm({ ...form, pod_id: e.target.value })}>
                <option value="">Unassigned</option>
                {pods.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </Select>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Max Days/Week</label>
              <Input type="number" min={1} max={7} value={form.max_working_days_per_week} onChange={(e) => setForm({ ...form, max_working_days_per_week: Number(e.target.value) })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Preferred Off</label>
              <Select value={form.preferred_weekly_off} onChange={(e) => setForm({ ...form, preferred_weekly_off: e.target.value })}>
                {WEEKDAYS.map((w) => <option key={w} value={w}>{w}</option>)}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Joining Date</label>
              <Input type="date" value={form.joining_date} onChange={(e) => setForm({ ...form, joining_date: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Skills (comma-separated)</label>
            <Input value={form.skills} onChange={(e) => setForm({ ...form, skills: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit" variant="secondary">{editing ? "Save Changes" : "Create Employee"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
