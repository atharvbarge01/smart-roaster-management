import React, { useEffect, useState } from "react";
import { Edit2, Plus, PowerOff, Settings2 } from "lucide-react";
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Modal, Select } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { Assignment, Brand, OperatingRule, Process } from "@/types";

export function BrandsPage() {
  const [brands, setBrands] = useState<Brand[]>([]);
  const [processes, setProcesses] = useState<Process[]>([]);
  const [rules, setRules] = useState<OperatingRule[]>([]);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [selectedBrand, setSelectedBrand] = useState<Brand | null>(null);

  const [brandModal, setBrandModal] = useState(false);
  const [editingBrand, setEditingBrand] = useState<Brand | null>(null);
  const [brandForm, setBrandForm] = useState({ name: "", description: "", active_status: true });

  const [ruleModal, setRuleModal] = useState(false);
  const [ruleForm, setRuleForm] = useState({
    brand_id: 0,
    process_id: 0,
    operating_type: "ALL_DAYS",
    sunday_working: true,
    public_holiday_working: true,
    min_staff_required: 1,
    max_staff_required: 2,
    shift_start_time: "09:00",
    shift_end_time: "18:00",
    effective_from: "2026-01-01",
  });
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    const [b, p, r, a] = await Promise.all([
      api.listBrands(),
      api.listProcesses(),
      api.listRules(),
      api.listAssignments({ active_only: true }),
    ]);
    setBrands(b);
    setProcesses(p);
    setRules(r);
    setAssignments(a);
    if (!selectedBrand && b.length > 0) setSelectedBrand(b[0]);
  };

  useEffect(() => {
    load();
  }, []);

  const saveBrand = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      if (editingBrand) {
        await api.updateBrand(editingBrand.id, brandForm);
      } else {
        await api.createBrand(brandForm);
      }
      setBrandModal(false);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const saveRule = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.createRule({
        ...ruleForm,
        brand_id: Number(ruleForm.brand_id),
        process_id: Number(ruleForm.process_id),
        min_staff_required: Number(ruleForm.min_staff_required),
        max_staff_required: ruleForm.max_staff_required ? Number(ruleForm.max_staff_required) : null,
      });
      setRuleModal(false);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const brandRules = selectedBrand ? rules.filter((r) => r.brand_id === selectedBrand.id) : [];
  const brandAssigns = selectedBrand ? assignments.filter((a) => a.brand_id === selectedBrand.id) : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Brands & Operating Rules</h1>
          <p className="text-sm text-slate-500">Configure D2C brands, process calendars, and minimum daily staffing.</p>
        </div>
        <Button
          variant="secondary"
          onClick={() => {
            setEditingBrand(null);
            setBrandForm({ name: "", description: "", active_status: true });
            setError(null);
            setBrandModal(true);
          }}
        >
          <Plus className="h-4 w-4" /> Add Brand
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader><CardTitle>Brands ({brands.length})</CardTitle></CardHeader>
          <div className="divide-y divide-slate-100">
            {brands.map((b) => {
              const empCount = new Set(assignments.filter((a) => a.brand_id === b.id).map((a) => a.employee_id)).size;
              return (
                <div
                  key={b.id}
                  onClick={() => setSelectedBrand(b)}
                  className={`flex cursor-pointer items-center justify-between px-4 py-3 text-sm transition-colors ${
                    selectedBrand?.id === b.id ? "bg-indigo-50/70" : "hover:bg-slate-50"
                  }`}
                >
                  <div>
                    <div className="font-semibold text-slate-900">{b.name}</div>
                    <div className="text-xs text-slate-500">{empCount} assigned employee(s)</div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Badge className={b.active_status ? "bg-emerald-50 text-emerald-700 border-emerald-200" : "bg-slate-100 text-slate-500 border-slate-200"}>
                      {b.active_status ? "Active" : "Inactive"}
                    </Badge>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setEditingBrand(b);
                        setBrandForm({ name: b.name, description: b.description || "", active_status: b.active_status });
                        setBrandModal(true);
                      }}
                      className="rounded p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
                    >
                      <Edit2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </Card>

        <div className="space-y-6 lg:col-span-2">
          {selectedBrand && (
            <>
              <Card>
                <CardHeader>
                  <div>
                    <CardTitle>{selectedBrand.name} — Operating Rules</CardTitle>
                    <p className="text-xs text-slate-500">{selectedBrand.description}</p>
                  </div>
                  <div className="flex gap-2">
                    {selectedBrand.active_status && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={async () => {
                          await api.deactivateBrand(selectedBrand.id);
                          load();
                        }}
                      >
                        <PowerOff className="h-3.5 w-3.5" /> Deactivate
                      </Button>
                    )}
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => {
                        setRuleForm({
                          brand_id: selectedBrand.id,
                          process_id: processes[0]?.id || 0,
                          operating_type: "ALL_DAYS",
                          sunday_working: true,
                          public_holiday_working: true,
                          min_staff_required: 1,
                          max_staff_required: 2,
                          shift_start_time: "09:00",
                          shift_end_time: "18:00",
                          effective_from: "2026-01-01",
                        });
                        setError(null);
                        setRuleModal(true);
                      }}
                    >
                      <Settings2 className="h-3.5 w-3.5" /> Add Process Rule
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  {brandRules.length === 0 ? (
                    <p className="text-xs text-slate-400">No operating rules configured for this brand yet.</p>
                  ) : (
                    <div className="space-y-3">
                      {brandRules.map((r) => (
                        <div key={r.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 p-3 text-xs">
                          <div>
                            <div className="font-semibold text-slate-900">{r.process_name} ({r.process_code})</div>
                            <div className="mt-0.5 text-slate-500">
                              Calendar: <span className="font-medium text-slate-700">{r.operating_type}</span> · Sunday:{" "}
                              {r.sunday_working ? "Working" : "Off"} · Holidays: {r.public_holiday_working ? "Working" : "Off"}
                            </div>
                            <div className="mt-0.5 text-slate-500">
                              Shift: {r.shift_start_time.slice(0, 5)}–{r.shift_end_time.slice(0, 5)} · Min Staff: {r.min_staff_required}
                            </div>
                          </div>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={async () => {
                              await api.deleteRule(r.id);
                              load();
                            }}
                          >
                            Remove
                          </Button>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader><CardTitle>Assigned Employees ({brandAssigns.length})</CardTitle></CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {brandAssigns.map((a) => (
                      <div key={a.id} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-xs">
                        <div>
                          <div className="font-semibold text-slate-900">{a.employee_name}</div>
                          <div className="text-slate-500">{a.process_name}</div>
                        </div>
                        <Badge className="bg-indigo-50 text-indigo-700 border-indigo-200">{a.assignment_type}</Badge>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>

      <Modal open={brandModal} onClose={() => setBrandModal(false)} title={editingBrand ? "Edit Brand" : "Add Brand"}>
        <form onSubmit={saveBrand} className="space-y-3">
          {error && <div className="rounded bg-red-50 p-2 text-xs text-red-700">{error}</div>}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Brand Name</label>
            <Input required value={brandForm.name} onChange={(e) => setBrandForm({ ...brandForm, name: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Description</label>
            <Input value={brandForm.description} onChange={(e) => setBrandForm({ ...brandForm, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setBrandModal(false)}>Cancel</Button>
            <Button type="submit" variant="secondary">Save Brand</Button>
          </div>
        </form>
      </Modal>

      <Modal open={ruleModal} onClose={() => setRuleModal(false)} title="Configure Process Operating Rule">
        <form onSubmit={saveRule} className="space-y-3">
          {error && <div className="rounded bg-red-50 p-2 text-xs text-red-700">{error}</div>}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Process</label>
            <Select value={ruleForm.process_id} onChange={(e) => setRuleForm({ ...ruleForm, process_id: Number(e.target.value) })}>
              {processes.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.code})</option>)}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Operating Type</label>
            <Select value={ruleForm.operating_type} onChange={(e) => setRuleForm({ ...ruleForm, operating_type: e.target.value })}>
              <option value="ALL_DAYS">ALL_DAYS (365 Days)</option>
              <option value="DAILY_EXCEPT_HOLIDAYS">DAILY_EXCEPT_HOLIDAYS</option>
              <option value="WEEKDAYS_ONLY">WEEKDAYS_ONLY</option>
            </Select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
              <input type="checkbox" checked={ruleForm.sunday_working} onChange={(e) => setRuleForm({ ...ruleForm, sunday_working: e.target.checked })} />
              Sunday Working
            </label>
            <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
              <input type="checkbox" checked={ruleForm.public_holiday_working} onChange={(e) => setRuleForm({ ...ruleForm, public_holiday_working: e.target.checked })} />
              Public Holiday Working
            </label>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Min Staff Required</label>
              <Input type="number" min={1} value={ruleForm.min_staff_required} onChange={(e) => setRuleForm({ ...ruleForm, min_staff_required: Number(e.target.value) })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Max Staff (Optional)</label>
              <Input type="number" min={1} value={ruleForm.max_staff_required} onChange={(e) => setRuleForm({ ...ruleForm, max_staff_required: Number(e.target.value) })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Shift Start</label>
              <Input type="time" value={ruleForm.shift_start_time} onChange={(e) => setRuleForm({ ...ruleForm, shift_start_time: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">Shift End</label>
              <Input type="time" value={ruleForm.shift_end_time} onChange={(e) => setRuleForm({ ...ruleForm, shift_end_time: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setRuleModal(false)}>Cancel</Button>
            <Button type="submit" variant="secondary">Save Rule</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

