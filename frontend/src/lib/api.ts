const BASE_URL = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      msg = body.detail || body.message || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  // Dashboard & Analytics
  getDashboard: (month?: number, year?: number) => {
    const q = new URLSearchParams();
    if (month) q.set("month", String(month));
    if (year) q.set("year", String(year));
    const qs = q.toString();
    return request<any>(`/dashboard${qs ? `?${qs}` : ""}`);
  },
  getAnalytics: (rosterId: number) => request<any>(`/analytics?roster_id=${rosterId}`),

  // Pods
  listPods: () => request<any[]>("/pods"),
  createPod: (data: any) => request<any>("/pods", { method: "POST", body: JSON.stringify(data) }),
  updatePod: (id: number, data: any) => request<any>(`/pods/${id}`, { method: "PUT", body: JSON.stringify(data) }),

  // Employees
  listEmployees: (params?: Record<string, string | number | undefined>) => {
    const q = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "" && v !== "ALL") q.set(k, String(v));
      });
    }
    const qs = q.toString();
    return request<any[]>(`/employees${qs ? `?${qs}` : ""}`);
  },
  getEmployee: (id: number) => request<any>(`/employees/${id}`),
  createEmployee: (data: any) => request<any>("/employees", { method: "POST", body: JSON.stringify(data) }),
  updateEmployee: (id: number, data: any) => request<any>(`/employees/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deactivateEmployee: (id: number) => request<any>(`/employees/${id}`, { method: "DELETE" }),

  // Brands
  listBrands: () => request<any[]>("/brands"),
  createBrand: (data: any) => request<any>("/brands", { method: "POST", body: JSON.stringify(data) }),
  updateBrand: (id: number, data: any) => request<any>(`/brands/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deactivateBrand: (id: number) => request<any>(`/brands/${id}`, { method: "DELETE" }),

  // Processes
  listProcesses: () => request<any[]>("/processes"),
  createProcess: (data: any) => request<any>("/processes", { method: "POST", body: JSON.stringify(data) }),
  updateProcess: (id: number, data: any) => request<any>(`/processes/${id}`, { method: "PUT", body: JSON.stringify(data) }),

  // Assignments
  listAssignments: (params?: Record<string, string | number | boolean | undefined>) => {
    const q = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "") q.set(k, String(v));
      });
    }
    const qs = q.toString();
    return request<any[]>(`/assignments${qs ? `?${qs}` : ""}`);
  },
  createAssignment: (data: any) => request<any>("/assignments", { method: "POST", body: JSON.stringify(data) }),
  updateAssignment: (id: number, data: any) => request<any>(`/assignments/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteAssignment: (id: number) => request<any>(`/assignments/${id}`, { method: "DELETE" }),

  // Operating Rules
  listRules: (brandId?: number) => request<any[]>(`/operating-rules${brandId ? `?brand_id=${brandId}` : ""}`),
  createRule: (data: any) => request<any>("/operating-rules", { method: "POST", body: JSON.stringify(data) }),
  updateRule: (id: number, data: any) => request<any>(`/operating-rules/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteRule: (id: number) => request<any>(`/operating-rules/${id}`, { method: "DELETE" }),

  // Availability & Holidays
  listAvailability: (params?: Record<string, string | number | undefined>) => {
    const q = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "") q.set(k, String(v));
      });
    }
    const qs = q.toString();
    return request<any[]>(`/availability${qs ? `?${qs}` : ""}`);
  },
  createAvailability: (data: any) => request<any>("/availability", { method: "POST", body: JSON.stringify(data) }),
  updateAvailability: (id: number, data: any) => request<any>(`/availability/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteAvailability: (id: number) => request<any>(`/availability/${id}`, { method: "DELETE" }),
  listHolidays: () => request<any[]>("/holidays"),
  createHoliday: (data: any) => request<any>("/holidays", { method: "POST", body: JSON.stringify(data) }),
  deleteHoliday: (id: number) => request<any>(`/holidays/${id}`, { method: "DELETE" }),

  // Rosters
  listRosters: () => request<any[]>("/rosters"),
  getRoster: (id: number) => request<any>(`/rosters/${id}`),
  generateRoster: (month: number, year: number) =>
    request<any>("/rosters/generate", {
      method: "POST",
      body: JSON.stringify({ month, year, overwrite_existing: true }),
    }),
  updateRosterEntry: (rosterId: number, entryId: number, data: any) =>
    request<any>(`/rosters/${rosterId}/entries/${entryId}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  validateRoster: (rosterId: number) => request<any>(`/rosters/${rosterId}/validate`, { method: "POST" }),
  publishRoster: (rosterId: number) => request<any>(`/rosters/${rosterId}/publish`, { method: "POST" }),

  // Coverage & Conflicts & Change Management
  getCoverage: (rosterId: number) => request<any[]>(`/coverage?roster_id=${rosterId}`),
  listConflicts: (params?: Record<string, string | number | undefined>) => {
    const q = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "" && v !== "ALL") q.set(k, String(v));
      });
    }
    const qs = q.toString();
    return request<any[]>(`/conflicts${qs ? `?${qs}` : ""}`);
  },
  resolveConflict: (id: number, data: any) =>
    request<any>(`/conflicts/${id}/resolve`, { method: "POST", body: JSON.stringify(data) }),
  submitAvailabilityChange: (rosterId: number, data: any) =>
    request<any>(`/rosters/${rosterId}/availability-change`, { method: "POST", body: JSON.stringify(data) }),
  getImpactAnalysis: (rosterId: number, employeeId: number, dateStr: string) =>
    request<any>(`/rosters/${rosterId}/impact-analysis?employee_id=${employeeId}&date=${dateStr}`),

  // Export URL builder
  exportUrl: (rosterId: number, reportType: string, fmt: "csv" | "xlsx") =>
    `${BASE_URL}/exports/${rosterId}?report_type=${reportType}&fmt=${fmt}`,
};

