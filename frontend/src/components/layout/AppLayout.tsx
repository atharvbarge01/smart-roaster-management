import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  BarChart3,
  Bell,
  Briefcase,
  CalendarDays,
  CalendarOff,
  ChevronLeft,
  ChevronRight,
  Cog,
  GitBranch,
  Layers,
  LayoutDashboard,
  Menu,
  Search,
  Sparkles,
  UserCheck,
  Users,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/primitives";
import { MONTH_NAMES, cn } from "@/lib/utils";

const NAV_GROUPS = [
  {
    label: "Operations",
    items: [
      { to: "/", label: "Dashboard", icon: LayoutDashboard },
      { to: "/roster", label: "Roster Calendar", icon: CalendarDays },
      { to: "/conflicts", label: "Conflicts & Validation", icon: AlertTriangle },
    ],
  },
  {
    label: "Workforce",
    items: [
      { to: "/employees", label: "Employees", icon: Users },
      { to: "/pods", label: "Pods & Teams", icon: GitBranch },
      { to: "/assignments", label: "Assignments", icon: UserCheck },
      { to: "/availability", label: "Leaves & Availability", icon: CalendarOff },
    ],
  },
  {
    label: "Configuration & Insights",
    items: [
      { to: "/brands", label: "Brands", icon: Briefcase },
      { to: "/processes", label: "Processes", icon: Layers },
      { to: "/reports", label: "Reports & Analytics", icon: BarChart3 },
      { to: "/settings", label: "Settings", icon: Cog },
    ],
  },
];

export function AppLayout({
  children,
  month,
  year,
  onMonthChange,
  onGenerateRoster,
  generating,
  openConflictsCount,
}: {
  children: React.ReactNode;
  month: number;
  year: number;
  onMonthChange: (m: number, y: number) => void;
  onGenerateRoster: () => void;
  generating: boolean;
  openConflictsCount: number;
}) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const navigate = useNavigate();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      navigate(`/employees?search=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  const shiftMonth = (delta: number) => {
    let nextM = month + delta;
    let nextY = year;
    if (nextM < 1) {
      nextM = 12;
      nextY -= 1;
    } else if (nextM > 12) {
      nextM = 1;
      nextY += 1;
    }
    onMonthChange(nextM, nextY);
  };

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50/80">
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 bg-slate-950/60 backdrop-blur-[1px] lg:hidden" onClick={() => setSidebarOpen(false)} />
      )}

      {/* Dark Slate Enterprise Sidebar */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-slate-800 bg-slate-950 text-slate-300 transition-transform duration-200 lg:static lg:translate-x-0",
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-indigo-600 text-sm font-bold text-white shadow-sm ring-1 ring-indigo-400/30">
              R
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-white">RosterIQ</div>
              <div className="text-[10px] font-medium uppercase tracking-widest text-slate-400">Workforce OS</div>
            </div>
          </div>
          <button className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden" onClick={() => setSidebarOpen(false)}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                {group.label}
              </div>
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === "/"}
                      onClick={() => setSidebarOpen(false)}
                      className={({ isActive }) =>
                        cn(
                          "group flex items-center justify-between rounded-lg px-3 py-2 text-[13px] font-medium transition-colors",
                          isActive
                            ? "bg-indigo-500/15 text-white ring-1 ring-indigo-500/30"
                            : "text-slate-400 hover:bg-slate-900 hover:text-slate-100"
                        )
                      }
                    >
                      <span className="flex items-center gap-2.5">
                        <Icon className="h-4 w-4 shrink-0" />
                        <span>{item.label}</span>
                      </span>
                      {item.to === "/conflicts" && openConflictsCount > 0 && (
                        <span className="tabular-nums rounded-full bg-red-500/90 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                          {openConflictsCount}
                        </span>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-slate-800/80 p-3.5">
          <div className="rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2.5 text-xs">
            <div className="flex items-center gap-2 font-medium text-slate-200">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              CP-SAT Solver Ready
            </div>
            <div className="mt-0.5 text-[11px] text-slate-400">Constraint & Coverage Engine</div>
          </div>
        </div>
      </aside>

      {/* Main Content Shell */}
      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200/90 bg-white px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </button>

            {/* Month/Year Stepper */}
            <div className="flex items-center rounded-lg border border-slate-200 bg-slate-50/70 p-0.5">
              <button
                onClick={() => shiftMonth(-1)}
                className="rounded-md p-1 text-slate-500 transition-colors hover:bg-white hover:text-slate-900"
                title="Previous Month"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <div className="flex items-center gap-1 px-1.5">
                <select
                  value={month}
                  onChange={(e) => onMonthChange(Number(e.target.value), year)}
                  className="bg-transparent text-xs font-semibold text-slate-800 focus:outline-none sm:text-sm"
                >
                  {MONTH_NAMES.map((m, idx) => (
                    <option key={m} value={idx + 1}>
                      {m}
                    </option>
                  ))}
                </select>
                <select
                  value={year}
                  onChange={(e) => onMonthChange(month, Number(e.target.value))}
                  className="tabular-nums bg-transparent text-xs font-semibold text-slate-800 focus:outline-none sm:text-sm"
                >
                  {[2025, 2026, 2027].map((y) => (
                    <option key={y} value={y}>
                      {y}
                    </option>
                  ))}
                </select>
              </div>
              <button
                onClick={() => shiftMonth(1)}
                className="rounded-md p-1 text-slate-500 transition-colors hover:bg-white hover:text-slate-900"
                title="Next Month"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>

            {/* Global Employee Search */}
            <form onSubmit={handleSearch} className="relative hidden md:flex items-center">
              <Search className="pointer-events-none absolute left-3 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search employees..."
                className="h-9 w-60 rounded-lg border border-slate-200 bg-slate-50/70 pl-8 pr-3 text-xs text-slate-800 placeholder:text-slate-400 transition-colors focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/15"
              />
            </form>
          </div>

          <div className="flex items-center gap-2.5">
            <Button variant="secondary" size="sm" onClick={onGenerateRoster} disabled={generating}>
              <Sparkles className="h-3.5 w-3.5" />
              <span>{generating ? "Generating..." : "Generate Roster"}</span>
            </Button>

            <button
              onClick={() => navigate("/conflicts")}
              className="relative rounded-lg border border-slate-200 bg-white p-2 text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-900"
              title="Notifications & Conflicts"
            >
              <Bell className="h-4 w-4" />
              {openConflictsCount > 0 && (
                <span className="tabular-nums absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white ring-2 ring-white">
                  {openConflictsCount > 9 ? "9+" : openConflictsCount}
                </span>
              )}
            </button>

            <div className="hidden sm:flex items-center gap-2.5 border-l border-slate-200 pl-3">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-900 text-xs font-semibold text-white ring-2 ring-slate-100">
                OM
              </div>
              <div className="text-xs leading-tight">
                <div className="font-semibold text-slate-800">Ops Manager</div>
                <div className="text-[11px] text-slate-500">Operations Lead</div>
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          <div className="mx-auto max-w-[1440px]">{children}</div>
        </main>
      </div>
    </div>
  );
}
