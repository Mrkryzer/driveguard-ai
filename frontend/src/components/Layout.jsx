import React from "react";
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Camera,
  BellRing,
  BarChart3,
  Cpu,
  Settings,
  Wifi,
  WifiOff,
} from "lucide-react";
import { BrandLogo } from "./Logo";

const NAV_ITEMS = [
  { to: "/", label: "Home", icon: LayoutDashboard },
  { to: "/monitor", label: "Monitor", icon: Camera },
  { to: "/alerts", label: "Alerts", icon: BellRing },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/models", label: "AI Models", icon: Cpu },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout({ children, backendOnline, activeAlertsCount = 0 }) {
  return (
    <div className="min-h-screen bg-[#07111F] text-white flex flex-col md:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex md:w-64 md:flex-col md:fixed md:inset-y-0 bg-[#0D1B2A]/90 border-r border-[#1C324B] px-4 py-6 z-30">
        <div className="mb-8 px-1">
          <BrandLogo />
        </div>

        <nav className="flex-1 space-y-1.5">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? "bg-[#2498F5]/15 text-[#56C8FF] border border-[#2498F5]/35"
                    : "text-[#94A9BD] hover:text-white hover:bg-[#122438]/60 border border-transparent"
                }`
              }
            >
              <span className="flex items-center gap-3">
                <Icon className="w-4 h-4" />
                {label}
              </span>
              {label === "Alerts" && activeAlertsCount > 0 && (
                <span className="px-2 py-0.5 text-[11px] rounded-full bg-red-500/20 text-red-400 border border-red-500/30">
                  {activeAlertsCount}
                </span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto pt-4 border-t border-[#1C324B]">
          <div className="flex items-center gap-2.5 px-3 py-2.5 rounded-xl bg-[#07111F]/80 border border-[#1C324B]">
            {backendOnline ? (
              <>
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
                <Wifi className="w-4 h-4 text-emerald-400" />
                <div className="text-xs">
                  <div className="font-medium text-white">AI Engine Online</div>
                  <div className="text-[#94A9BD] text-[11px]">FastAPI + Vision Active</div>
                </div>
              </>
            ) : (
              <>
                <span className="w-2.5 h-2.5 rounded-full bg-red-400" />
                <WifiOff className="w-4 h-4 text-red-400" />
                <div className="text-xs">
                  <div className="font-medium text-white">Engine Disconnected</div>
                  <div className="text-[#94A9BD] text-[11px]">Check Backend Server</div>
                </div>
              </>
            )}
          </div>
        </div>
      </aside>

      {/* Mobile Header */}
      <header className="md:hidden sticky top-0 z-30 bg-[#07111F]/90 backdrop-blur-md border-b border-[#1C324B] px-4 py-3 flex items-center justify-between">
        <BrandLogo compact />
        <div className="flex items-center gap-2 px-2.5 py-1 rounded-full bg-[#0D1B2A] border border-[#1C324B] text-xs">
          <span
            className={`w-2 h-2 rounded-full ${
              backendOnline ? "bg-emerald-400 animate-pulse" : "bg-red-400"
            }`}
          />
          <span className="text-[#94A9BD] font-medium">
            {backendOnline ? "Engine Online" : "Offline"}
          </span>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 md:pl-64 pb-24 md:pb-10">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-5 sm:py-7">
          {children}
        </div>
      </main>

      {/* Mobile Bottom Navigation */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-40 automotive-glass px-1.5 py-2 flex items-center justify-around">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `relative flex flex-col items-center gap-1 px-2 py-1 rounded-xl text-[10px] font-medium transition-colors ${
                isActive ? "text-[#56C8FF]" : "text-[#94A9BD]"
              }`
            }
          >
            <Icon className="w-5 h-5" />
            <span>{label}</span>
            {label === "Alerts" && activeAlertsCount > 0 && (
              <span className="absolute -top-0.5 right-1 w-2 h-2 rounded-full bg-red-500" />
            )}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
