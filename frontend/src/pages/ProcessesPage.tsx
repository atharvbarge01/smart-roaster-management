import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Modal } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { Assignment, OperatingRule, Process } from "@/types";

export function ProcessesPage() {
  const [processes, setProcesses] = useState<Process[]>([]);
  const [rules, setRules] = useState<OperatingRule[]>([]);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({ name: "", code: "", description: "" });
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    const [p, r, a] = await Promise.all([api.listProcesses(), api.listRules(), api.listAssignments({ active_only: true })]);
    setProcesses(p);
    setRules(r);
    setAssignments(a);
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.createProcess(form);
      setModalOpen(false);
      setForm({ name: "", code: "", description: "" });
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Processes</h1>
          <p className="text-sm text-slate-500">Operational workflows across D2C brands (CS, ACC, Retention, NDR).</p>
        </div>
        <Button variant="secondary" onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> Add Process
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {processes.map((proc) => {
          const procRules = rules.filter((r) => r.process_id === proc.id);
          const procAssigns = assignments.filter((a) => a.process_id === proc.id);
          return (
            <Card key={proc.id}>
              <CardHeader>
                <div>
                  <CardTitle>{proc.name}</CardTitle>
                  <p className="text-xs text-slate-500">{proc.description}</p>
                </div>
                <Badge className="bg-indigo-50 text-indigo-700 border-indigo-200">{proc.code}</Badge>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                <div className="flex gap-4">
                  <div><span className="font-semibold text-slate-900">{procRules.length}</span> brand rules</div>
                  <div><span className="font-semibold text-slate-900">{procAssigns.length}</span> employee assignments</div>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {procRules.map((r) => (
                    <Badge key={r.id} className="bg-slate-50 text-slate-700 border-slate-200">
                      {r.brand_name}: min {r.min_staff_required} ({r.operating_type})
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add Process">
        <form onSubmit={handleSubmit} className="space-y-3">
          {error && <div className="rounded bg-red-50 p-2 text-xs text-red-700">{error}</div>}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Process Name</label>
            <Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Code (e.g. VIP)</label>
            <Input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Description</label>
            <Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit" variant="secondary">Create Process</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

