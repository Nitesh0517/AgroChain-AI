import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { BarChart3, Download, Package, IndianRupee, Truck, ShieldAlert } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import SourceBadge from '../../components/SourceBadge'
import { LoadingState, ErrorBanner, formatINR } from '../../components/UIHelpers'

const PIE_COLORS = ['#0E3B2E', '#10B981', '#C89B3C', '#0284C7', '#6B7E75', '#E5B95C']

export default function AnalyticsPage() {
  const [cropFilter, setCropFilter] = useState('')
  const [days, setDays] = useState(45)
  const [exporting, setExporting] = useState(false)

  const { data: overview, isLoading, error } = useQuery({
    queryKey: ['analytics-overview', days],
    queryFn: async () => (await api.get('/api/analytics/overview', { params: { days } })).data,
  })
  const { data: cropData } = useQuery({
    queryKey: ['analytics-crops'],
    queryFn: async () => (await api.get('/api/analytics/crops')).data,
  })
  const { data: marketData } = useQuery({
    queryKey: ['analytics-markets', cropFilter, days],
    queryFn: async () =>
      (await api.get('/api/analytics/markets', { params: { crop: cropFilter || undefined, days } })).data,
  })

  const handleExportCSV = async () => {
    setExporting(true)
    try {
      const res = await api.get('/api/analytics/export-csv', {
        params: { crop: cropFilter || undefined, days },
        responseType: 'blob',
      })
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = `agrochain_report_${cropFilter || 'all'}_${days}d.csv`
      document.body.appendChild(a)
      a.click()
      a.remove()
      window.URL.revokeObjectURL(url)
    } finally {
      setExporting(false)
    }
  }

  if (isLoading) return <LoadingState message="Loading analytics..." />
  if (error) return <ErrorBanner message={extractErrorMessage(error)} />

  const kpis = overview?.kpis || {}

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
            <BarChart3 className="h-6 w-6 text-emeraldBrand-600" />
            Analytics & Reports
          </h1>
          <p className="text-sm text-[#586D63] mt-1">
            Crop inventory valuation estimates, market comparisons, spoilage logs, and CSV exports.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <SourceBadge source="DEMO DATA / USER RECORDS" />
          <button onClick={handleExportCSV} disabled={exporting} className="agro-btn-primary text-xs py-2">
            <Download className="h-4 w-4" />
            {exporting ? 'Exporting...' : 'Export CSV'}
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="agro-card p-4 flex flex-wrap items-center gap-3">
        <select value={cropFilter} onChange={(e) => setCropFilter(e.target.value)} className="agro-input w-auto min-w-[160px]">
          <option value="">All Crops</option>
          {['Tomato', 'Potato', 'Onion', 'Mango', 'Banana', 'Apple', 'Rice', 'Wheat'].map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <div className="flex gap-1.5">
          {[30, 45, 90, 180].map((d) => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`rounded-xl px-3 py-2 text-xs font-semibold transition ${
                days === d ? 'bg-forest-800 text-white' : 'bg-cream-200 text-forest-800 hover:bg-cream-300'
              }`}
            >
              Last {d}d
            </button>
          ))}
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {[
          { icon: Package, label: 'Inventory Volume', value: `${kpis.total_inventory_quintals || 0} qtl`, sub: 'From your My Farm records' },
          { icon: IndianRupee, label: 'Est. Inventory Value', value: formatINR(kpis.estimated_inventory_value_inr), sub: 'At avg demo modal rates' },
          { icon: Truck, label: 'Est. Freight Spend', value: formatINR(kpis.total_estimated_freight_inr), sub: `${kpis.total_bookings || 0} total bookings` },
          { icon: ShieldAlert, label: 'Avg Spoilage Risk', value: `${kpis.avg_spoilage_risk || 0}/100`, sub: `${kpis.spoilage_checks || 0} assessments logged` },
        ].map((k) => (
          <div key={k.label} className="agro-card p-5 space-y-2">
            <k.icon className="h-5 w-5 text-emeraldBrand-600" />
            <div className="text-xs font-semibold text-[#5E7269]">{k.label}</div>
            <div className="text-2xl font-extrabold text-forest-900 tabular-nums">{k.value}</div>
            <div className="text-[11px] text-[#6E8077]">{k.sub}</div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 agro-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-forest-900">Average Modal Price by Market ({cropFilter || 'All'})</h2>
            <SourceBadge source="DEMO DATA" />
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={(marketData?.markets || []).slice(0, 8).map((m) => ({ ...m, short: m.market_name.split(' ')[0] }))}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDE5" />
                <XAxis dataKey="short" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip labelFormatter={(_, p) => p?.[0]?.payload?.market_name || ''} />
                <Bar dataKey="avg_modal_price" name="Avg Modal ₹/qtl" fill="#0E3B2E" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 agro-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-forest-900">Crop Inventory Share (qtl)</h2>
            <SourceBadge source="USER RECORDS" />
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={cropData?.crops || []}
                  dataKey="quantity_quintals"
                  nameKey="crop_name"
                  cx="50%"
                  cy="50%"
                  innerRadius={56}
                  outerRadius={92}
                  paddingAngle={3}
                >
                  {(cropData?.crops || []).map((_, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v) => [`${v} qtl`, 'Quantity']} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  )
}
