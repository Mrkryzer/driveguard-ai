import React from "react";
import { NavLink } from "react-router-dom";
import {
  LayoutGrid,
  Video,
  Bell,
  BarChart2,
  Cpu,
  Settings,
} from "lucide-react";
import { BrandLogo } from "./Logo";

const NAV_ITEMS = [
  { to: "/", label: "Home", icon: LayoutGrid },
  { to: "/monitor", label: "Monitor", icon: Video },
  { to: "/alerts", label: "Alerts", icon: Bell },
  { to: "/analytics", label: "Analytics", icon: BarChart2 },
  { to: "/models", label: "AI Models", icon: Cpu },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout({ children, backendOnline, activeAlertsCount = 0 }) {
  return (
    <div className="min-h-screen bg-[#F5F7FA] text-[#172033] flex flex-col md:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex md:w-64 md:flex-col md:fixed md:inset-y-0 bg-white border-r border-[#E8EDF3] px-4 py-6 z-30">
        <div className="mb-7 px-1">
          <BrandLogo />
        </div>

        <nav className="flex-1 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center justify-between px-3 py-2.5 rounded-lg text-[14px] font-medium transition-colors duration-150 ${
                  isActive
                    ? "bg-[#EAF2FF] text-[#2878E8]"
                    : "text-[#8490A2] hover:text-[#172033] hover:bg-[#F5F7FA]"
                }`
              }
            >
              <span className="flex items-center gap-3">
                <Icon className="w-[18px] h-[18px]" strokeWidth={1.9} />
                {label}
              </span>
              {label === "Alerts" && activeAlertsCount > 0 && (
                <span className="px-1.5 py-0.5 text-[11px] font-semibold rounded bg-[#E5484D]/10 text-[#E5484D] tabular-nums">
                  {activeAlertsCount}
                </span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto pt-4 border-t border-[#E8EDF3]">
          <div className="flex items-center gap-2.5 px-3 py-2.5 rounded-lg bg-[#F5F7FA] border border-[#E8EDF3]">
            <span
              className={`w-2 h-2 rounded-full shrink-0 ${
                backendOnline ? "bg-[#16A36A]" : "bg-[#E5484D]"
              }`}
            />
            <div className="min-w-0">
              <div className="text-xs font-semibold text-[#172033]">
                {backendOnline ? "DMS Engine Ready" : "Engine Offline"}
              </div>
              <div className="text-[11px] text-[#8490A2] truncate">
                {backendOnline ? "FastAPI + Vision Connected" : "Check Backend Connection"}
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile Header */}
      <header className="md:hidden sticky top-0 z-30 bg-white/90 backdrop-blur-md border-b border-[#E8EDF3] px-4 py-3 flex items-center justify-between">
        <BrandLogo compact />
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-[#F5F7FA] border border-[#E8EDF3] text-[11px] font-medium text-[#172033]">
          <span
            className={`w-2 h-2 rounded-full ${
              backendOnline ? "bg-[#16A36A]" : "bg-[#E5484D]"
            }`}
          />
          <span>{backendOnline ? "DMS Ready" : "Offline"}</span>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 md:pl-64 pb-24 md:pb-12">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
          {children}
        </div>
      </main>

      {/* Mobile Bottom Tab Bar */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-40 ios-tabbar px-1 py-1.5 flex items-center justify-around">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `relative flex flex-col items-center gap-0.5 px-2.5 py-1 rounded-lg text-[10px] font-medium transition-colors duration-150 ${
                isActive ? "text-[#2878E8]" : "text-[#8490A2]"
              }`
            }
          >
            <Icon className="w-5 h-5" strokeWidth={1.9} />
            <span>{label}</span>
            {label === "Alerts" && activeAlertsCount > 0 && (
              <span className="absolute top-0.5 right-1.5 w-2 h-2 rounded-full bg-[#E5484D]" />
            )}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
