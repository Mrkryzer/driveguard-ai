import React from "react";

export function BrandLogo({ compact = false }) {
  return (
    <div className="flex items-center gap-3 select-none">
      <div className="flex items-center justify-center w-9 h-9 rounded-lg bg-[#EAF2FF] border border-[#2878E8]/20 shrink-0">
        <svg viewBox="0 0 64 64" className="w-6 h-6" fill="none" aria-hidden="true">
          <path
            d="M32 8L50 15.5V30C50 42.5 42 51.2 32 54.5C22 51.2 14 42.5 14 30V15.5L32 8Z"
            fill="#FFFFFF"
            stroke="#2878E8"
            strokeWidth="3.2"
            strokeLinejoin="round"
          />
          <path
            d="M21 31.5C24.2 26.3 28 24 32 24C36 24 39.8 26.3 43 31.5C39.8 36.7 36 39 32 39C28 39 24.2 36.7 21 31.5Z"
            stroke="#2878E8"
            strokeWidth="2.4"
            strokeLinejoin="round"
          />
          <circle cx="32" cy="31.5" r="3.8" fill="#2878E8" />
        </svg>
      </div>
      <div className="min-w-0">
        <div className="text-[15px] font-semibold tracking-tight text-[#172033] leading-tight">
          DRIVEGUARD AI
        </div>
        {!compact && (
          <p className="text-[11px] text-[#8490A2] font-medium truncate">
            Intelligent Driver Detection System
          </p>
        )}
      </div>
    </div>
  );
}
