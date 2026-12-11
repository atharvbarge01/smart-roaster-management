import React, { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { PublicHoliday } from "@/types";

export function SettingsPage() {
  const [holidays, setHolidays] = useState<PublicHoliday[]>([]);
  const [form, setForm] = useState({ holiday_name: "", holiday_date: "", applicable_location: "ALL", description: "" });

  const load = () => api.listHolidays().then(setHolidays);
  useEffect(() => {
    load();
  }, []);

  const addHoliday = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.createHoliday(form);
    setForm({ holiday_name: "", holiday_date: "", applicable_location: "ALL", description: "" });
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Settings & Public Holidays</h1>
        <p className="text-sm text-slate-500">Manage company-wide public holidays and scheduling engine configuration.</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Add Public Holiday</CardTitle></CardHeader>
          <CardContent>
            <form onSubmit={addHoliday} className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Holiday Name</label>
                <Input required value={form.holiday_name} onChange={(e) => setForm({ ...form, holiday_name: e.target.value })} placeholder="e.g. Diwali" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700">Date</label>
                  <Input type="date" required value={form.holiday_date} onChange={(e) => setForm({ ...form, holiday_date: e.target.value })} />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-700">Location</label>
                  <Input value={form.applicable_location} onChange={(e) => setForm({ ...form, applicable_location: e.target.value })} />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">Description</label>
                <Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </div>
              <Button type="submit" variant="secondary"><Plus className="h-4 w-4" /> Add Holiday</Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Configured Public Holidays ({holidays.length})</CardTitle></CardHeader>
          <CardContent className="divide-y divide-slate-100">
            {holidays.map((h) => (
              <div key={h.id} className="flex items-center justify-between py-2.5 text-sm">
                <div>
                  <div className="font-medium text-slate-900">{h.holiday_name}</div>
                  <div className="text-xs text-slate-500">{h.holiday_date} · {h.applicable_location}</div>
                </div>
                <Button variant="ghost" size="sm" onClick={async () => { await api.deleteHoliday(h.id); load(); }}>
                  <Trash2 className="h-3.5 w-3.5 text-red-600" />
                </Button>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

