import React from "react";

export function BrandLogo({ compact = false }) {
  return (
    <div className="flex items-center gap-3 select-none">
      <div className="relative flex items-center justify-center w-10 h-10 rounded-xl bg-[#0D1B2A] border border-[#2498F5]/40 shadow-[0_0_20px_rgba(36,152,245,0.18)]">
        <svg viewBox="0 0 64 64" className="w-7 h-7" fill="none" aria-hidden="true">
          <path
            d="M32 6L52 14V30C52 44.2 43.4 54 32 58C20.6 54 12 44.2 12 30V14L32 6Z"
            fill="#07111F"
            stroke="#2498F5"
            strokeWidth="3.2"
          />
          <path
            d="M19 31C22.8 25 27.3 22.3 32 22.3C36.7 22.3 41.2 25 45 31C41.2 37 36.7 39.7 32 39.7C27.3 39.7 22.8 37 19 31Z"
            stroke="#56C8FF"
            strokeWidth="2.4"
            strokeLinejoin="round"
          />
          <circle cx="32" cy="31" r="4.5" fill="#2498F5" />
          <circle cx="32" cy="31" r="1.8" fill="#FFFFFF" />
        </svg>
      </div>
      <div>
        <div className="flex items-center gap-2">
          <span className="font-semibold tracking-[0.14em] text-sm sm:text-base text-white">
            DRIVEGUARD <span className="text-[#56C8FF]">AI</span>
          </span>
        </div>
        {!compact && (
          <p className="text-[10px] tracking-[0.22em] text-[#94A9BD] uppercase font-medium">
            Every Journey. Safer.
          </p>
        )}
      </div>
    </div>
  );
}
