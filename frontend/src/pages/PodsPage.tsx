import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Modal, Select } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { Employee, Pod } from "@/types";

export function PodsPage() {
  const [pods, setPods] = useState<Pod[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ name: "", pod_lead_employee_id: "", description: "" });
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    const [p, e] = await Promise.all([api.listPods(), api.listEmployees({ employment_status: "ACTIVE" })]);
    setPods(p);
    setEmployees(e);
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.createPod({
        name: form.name,
        pod_lead_employee_id: form.pod_lead_employee_id ? Number(form.pod_lead_employee_id) : null,
        description: form.description,
      });
      setModalOpen(false);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Pods & Teams</h1>
          <p className="text-sm text-slate-500">Operational pods and their designated pod leads.</p>
        </div>
        <Button variant="secondary" onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> Add Pod
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {pods.map((pod) => {
          const members = employees.filter((e) => e.pod_id === pod.id);
          return (
            <Card key={pod.id}>
              <CardHeader>
                <div>
                  <CardTitle>{pod.name}</CardTitle>
                  <p className="text-xs text-slate-500">{pod.description}</p>
                </div>
                <Badge className="bg-cyan-50 text-cyan-700 border-cyan-200">{pod.employee_count} members</Badge>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="text-xs">
                  <span className="font-medium text-slate-500">Pod Lead:</span>{" "}
                  <span className="font-semibold text-slate-900">{pod.pod_lead_name || "Unassigned"}</span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {members.map((m) => (
                    <Badge key={m.id} className="bg-slate-50 text-slate-700 border-slate-200">
                      {m.full_name}
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Create Operational Pod">
        <form onSubmit={handleSubmit} className="space-y-3">
          {error && <div className="rounded bg-red-50 p-2 text-xs text-red-700">{error}</div>}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Pod Name</label>
            <Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Pod Lead</label>
            <Select value={form.pod_lead_employee_id} onChange={(e) => setForm({ ...form, pod_lead_employee_id: e.target.value })}>
              <option value="">Select Pod Lead</option>
              {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Description</label>
            <Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit" variant="secondary">Create Pod</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

