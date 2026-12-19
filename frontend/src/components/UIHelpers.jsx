import React from 'react'
import { Loader2, AlertCircle } from 'lucide-react'

export function LoadingState({ message = 'Loading intelligence...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-[#556A61]">
      <Loader2 className="h-7 w-7 animate-spin text-emeraldBrand-600 mb-3" />
      <p className="text-sm font-medium">{message}</p>
    </div>
  )
}

export function ErrorBanner({ message, onRetry }) {
  if (!message) return null
  return (
    <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50/90 px-4 py-3 text-sm text-red-800">
      <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-red-600" />
      <div className="flex-1">{message}</div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="text-xs font-semibold underline hover:text-red-900"
        >
          Retry
        </button>
      )}
    </div>
  )
}

export function formatINR(val) {
  const num = Number(val || 0)
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(num)
}
