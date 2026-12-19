import React from 'react'

export default function AgroLogo({ dark = false, compact = false }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div
        className={`relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
          dark
            ? 'bg-emeraldBrand-500/20 ring-1 ring-emeraldBrand-400/40'
            : 'bg-forest-800 shadow-glow'
        }`}
      >
        <svg viewBox="0 0 36 36" className="h-6 w-6" fill="none" aria-hidden="true">
          {/* Connected leaf & supply-chain nodes */}
          <path
            d="M8 26C8 15 16 7 28 8C27 20 19 28 8 26Z"
            fill={dark ? '#10B981' : '#10B981'}
            fillOpacity="0.28"
            stroke="#34D399"
            strokeWidth="2"
            strokeLinejoin="round"
          />
          <path
            d="M9 25L21 13"
            stroke="#E5B95C"
            strokeWidth="2"
            strokeLinecap="round"
          />
          <circle cx="11" cy="23" r="2.2" fill="#E5B95C" />
          <circle cx="18" cy="16" r="2.2" fill="#FFFFFF" />
          <circle cx="25" cy="10" r="2.6" fill="#34D399" />
          <path
            d="M18 16L25 10"
            stroke="#FFFFFF"
            strokeWidth="1.5"
            strokeDasharray="2 2"
            strokeLinecap="round"
          />
        </svg>
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className={`text-[15px] font-extrabold tracking-tight ${dark ? 'text-white' : 'text-forest-900'}`}>
            AgroChain <span className={dark ? 'text-emeraldBrand-400' : 'text-emeraldBrand-600'}>AI</span>
          </div>
          <div className={`text-[10px] font-medium tracking-wide ${dark ? 'text-emerald-100/70' : 'text-[#5A6D64]'}`}>
            Farm → Market Intel
          </div>
        </div>
      )}
    </div>
  )
}
