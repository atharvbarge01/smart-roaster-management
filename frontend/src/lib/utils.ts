import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December"
];

export const STATUS_COLORS: Record<string, string> = {
  WORKING: "bg-emerald-100 text-emerald-800 border-emerald-200",
  WEEKLY_OFF: "bg-amber-100 text-amber-800 border-amber-200",
  LEAVE: "bg-blue-100 text-blue-800 border-blue-200",
  COMP_OFF: "bg-purple-100 text-purple-800 border-purple-200",
  HOLIDAY: "bg-slate-200 text-slate-700 border-slate-300",
  UNAVAILABLE: "bg-red-100 text-red-800 border-red-200",
};

export const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: "bg-red-100 text-red-800 border-red-200",
  HIGH: "bg-orange-100 text-orange-800 border-orange-200",
  MEDIUM: "bg-amber-100 text-amber-800 border-amber-200",
  LOW: "bg-slate-100 text-slate-700 border-slate-200",
};

