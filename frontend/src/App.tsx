import { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { api } from "@/lib/api";
import { AssignmentsPage } from "@/pages/AssignmentsPage";
import { AvailabilityPage } from "@/pages/AvailabilityPage";
import { BrandsPage } from "@/pages/BrandsPage";
import { ConflictsPage } from "@/pages/ConflictsPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { EmployeeDetailPage } from "@/pages/EmployeeDetailPage";
import { EmployeesPage } from "@/pages/EmployeesPage";
import { PodsPage } from "@/pages/PodsPage";
import { ProcessesPage } from "@/pages/ProcessesPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { RosterCalendarPage } from "@/pages/RosterCalendarPage";
import { SettingsPage } from "@/pages/SettingsPage";

export function App() {
  const [month, setMonth] = useState(12);
  const [year, setYear] = useState(2026);
  const [generating, setGenerating] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [openConflictsCount, setOpenConflictsCount] = useState(0);

  const refreshCounts = async () => {
    try {
      const dash = await api.getDashboard(month, year);
      setOpenConflictsCount(dash.summary?.scheduling_conflicts || 0);
    } catch {
      // ignore if backend starting
    }
  };

  useEffect(() => {
    refreshCounts();
  }, [month, year, refreshKey]);

  const handleGenerateRoster = async () => {
    setGenerating(true);
    try {
      await api.generateRoster(month, year);
      setRefreshKey((k) => k + 1);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <BrowserRouter>
      <AppLayout
        month={month}
        year={year}
        onMonthChange={(m, y) => {
          setMonth(m);
          setYear(y);
        }}
        onGenerateRoster={handleGenerateRoster}
        generating={generating}
        openConflictsCount={openConflictsCount}
      >
        <Routes>
          <Route path="/" element={<DashboardPage month={month} year={year} refreshKey={refreshKey} />} />
          <Route
            path="/roster"
            element={
              <RosterCalendarPage
                month={month}
                year={year}
                onGenerateRoster={handleGenerateRoster}
                onRosterUpdated={() => setRefreshKey((k) => k + 1)}
              />
            }
          />
          <Route path="/employees" element={<EmployeesPage />} />
          <Route path="/employees/:id" element={<EmployeeDetailPage month={month} year={year} />} />
          <Route path="/brands" element={<BrandsPage />} />
          <Route path="/processes" element={<ProcessesPage />} />
          <Route path="/pods" element={<PodsPage />} />
          <Route path="/assignments" element={<AssignmentsPage />} />
          <Route path="/availability" element={<AvailabilityPage month={month} year={year} />} />
          <Route
            path="/conflicts"
            element={<ConflictsPage month={month} year={year} onRosterUpdated={() => setRefreshKey((k) => k + 1)} />}
          />
          <Route path="/reports" element={<ReportsPage month={month} year={year} />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </AppLayout>
    </BrowserRouter>
  );
}

export default App;

