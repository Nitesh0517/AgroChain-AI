import React from 'react'

export default function SourceBadge({ source = 'DEMO DATA', className = '' }) {
  const s = (source || 'DEMO DATA').toUpperCase()
  let style = 'bg-amber-50 text-amber-800 border-amber-200'
  let dot = 'bg-amber-500'

  if (s.includes('LIVE')) {
    style = 'bg-emerald-50 text-emerald-800 border-emerald-200'
    dot = 'bg-emerald-500 animate-pulse'
  } else if (s.includes('CACHED')) {
    style = 'bg-sky-50 text-sky-800 border-sky-200'
    dot = 'bg-sky-500'
  } else if (s.includes('USER')) {
    style = 'bg-forest-800/5 text-forest-800 border-forest-800/20'
    dot = 'bg-forest-700'
  } else if (s.includes('FALLBACK')) {
    style = 'bg-stone-100 text-stone-700 border-stone-300'
    dot = 'bg-stone-500'
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-bold tracking-wider uppercase whitespace-nowrap ${style} ${className}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {s}
    </span>
  )
}
