import React, { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { Store, Search, ArrowUpDown, TrendingUp } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import SourceBadge from '../../components/SourceBadge'
import { LoadingState, ErrorBanner, formatINR } from '../../components/UIHelpers'

export default function MarketIntelligencePage() {
  const [searchParams] = useSearchParams()
  const initialCrop = searchParams.get('crop') || 'Tomato'

  const [crop, setCrop] = useState(initialCrop)
  const [stateFilter, setStateFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [districtFilter, setDistrictFilter] = useState('')
  const [historyDays, setHistoryDays] = useState(60)
  const [sortBy, setSortBy] = useState('modal_price')

  useEffect(() => {
    const paramCrop = searchParams.get('crop')
    if (paramCrop) setCrop(paramCrop)
  }, [searchParams])

  const { data: meta } = useQuery({
    queryKey: ['markets-meta'],
    queryFn: async () => (await api.get('/api/markets')).data,
  })

  const { data: priceData, isLoading, error, refetch } = useQuery({
    queryKey: ['market-prices', crop, stateFilter, categoryFilter, districtFilter],
    queryFn: async () =>
      (
        await api.get('/api/markets/prices', {
          params: {
            crop: crop || undefined,
            state: stateFilter || undefined,
            category: categoryFilter || undefined,
            district: districtFilter || undefined,
          },
        })
      ).data,
  })

  const { data: compareData } = useQuery({
    queryKey: ['market-compare', crop, stateFilter],
    queryFn: async () =>
      (
        await api.get('/api/markets/compare', {
          params: { crop: crop || 'Tomato', state: stateFilter || undefined },
        })
      ).data,
    enabled: Boolean(crop),
  })

  const { data: historyData } = useQuery({
    queryKey: ['market-history', crop, historyDays],
    queryFn: async () =>
      (
        await api.get('/api/markets/history', {
          params: { crop: crop || 'Tomato', days: historyDays },
        })
      ).data,
    enabled: Boolean(crop),
  })

  const records = [...(priceData?.records || [])].sort((a, b) => {
    if (sortBy === 'modal_price') return b.modal_price - a.modal_price
    if (sortBy === 'arrival_tonnes') return b.arrival_tonnes - a.arrival_tonnes
    return (a.distance_km ?? 9999) - (b.distance_km ?? 9999)
  })

  const barData = (compareData?.markets || []).slice(0, 7).map((m) => ({
    name: m.market_name.split(' ')[0],
    full: m.market_name,
    min: m.min_price,
    modal: m.modal_price,
    max: m.max_price,
  }))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
            <Store className="h-6 w-6 text-emeraldBrand-600" />
            Agricultural Market Intelligence
          </h1>
          <p className="text-sm text-[#586D63] mt-1">
            Compare mandi prices, arrivals, and historical trends. Sources are transparently labeled.
          </p>
        </div>
        <div className="flex flex-col items-end gap-1">
          <SourceBadge source={priceData?.data_source || 'DEMO DATA'} />
          <span className="text-[11px] text-[#6E8077]">
            {priceData?.provider || 'Simulated AGMARKNET-compatible dataset'}
          </span>
        </div>
      </div>

      {/* Filters */}
      <div className="agro-card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div>
          <label className="agro-label">Crop / Commodity</label>
          <select value={crop} onChange={(e) => setCrop(e.target.value)} className="agro-input">
            <option value="">All Crops</option>
            {(meta?.crops || ['Tomato', 'Potato', 'Onion', 'Mango', 'Banana', 'Apple', 'Rice', 'Wheat']).map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="agro-label">Category</label>
          <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="agro-input">
            <option value="">All Categories</option>
            {(meta?.categories || ['Vegetables', 'Fruits', 'Cereals']).map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="agro-label">State</label>
          <select value={stateFilter} onChange={(e) => setStateFilter(e.target.value)} className="agro-input">
            <option value="">All States</option>
            {(meta?.states || []).map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <div>
          <label className="agro-label">District Search</label>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-[#7A8A82]" />
            <input
              value={districtFilter}
              onChange={(e) => setDistrictFilter(e.target.value)}
              placeholder="e.g. Darjeeling"
              className="agro-input pl-8"
            />
          </div>
        </div>
        <div>
          <label className="agro-label">Sort Table By</label>
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} className="agro-input">
            <option value="modal_price">Highest Modal Price</option>
            <option value="distance_km">Nearest Distance</option>
            <option value="arrival_tonnes">Highest Arrivals</option>
          </select>
        </div>
      </div>

      {/* Comparison KPI Banner */}
      {compareData?.highest_market && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="agro-card p-5 border-emeraldBrand-500/30">
            <div className="text-xs font-semibold text-[#5E7269]">Highest Available Modal Price</div>
            <div className="text-2xl font-extrabold text-emeraldBrand-600 tabular-nums mt-1">
              {formatINR(compareData.highest_market.modal_price)}/qtl
            </div>
            <div className="text-xs text-[#4A5D55] mt-1">{compareData.highest_market.market_name} ({compareData.highest_market.state})</div>
          </div>
          <div className="agro-card p-5">
            <div className="text-xs font-semibold text-[#5E7269]">Average Modal Price</div>
            <div className="text-2xl font-extrabold text-forest-900 tabular-nums mt-1">
              {formatINR(compareData.average_modal)}/qtl
            </div>
            <div className="text-xs text-[#4A5D55] mt-1">Across {compareData.markets.length} tracked markets</div>
          </div>
          <div className="agro-card p-5">
            <div className="text-xs font-semibold text-[#5E7269]">Cross-Market Spread</div>
            <div className="text-2xl font-extrabold text-gold-600 tabular-nums mt-1">
              {formatINR(compareData.spread_inr)}/qtl
            </div>
            <div className="text-xs text-[#4A5D55] mt-1">Difference between highest and lowest mandi</div>
          </div>
        </div>
      )}

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="agro-card p-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-extrabold text-forest-900">Market Price Comparison ({crop || 'All'})</h2>
              <p className="text-xs text-[#64786F]">Min, Modal, and Max INR/quintal</p>
            </div>
            <SourceBadge source={compareData?.data_source || 'DEMO DATA'} />
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDE5" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip labelFormatter={(_, p) => p?.[0]?.payload?.full || ''} />
                <Legend />
                <Bar dataKey="min" name="Min" fill="#9BB5A6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="modal" name="Modal" fill="#0E3B2E" radius={[4, 4, 0, 0]} />
                <Bar dataKey="max" name="Max" fill="#C89B3C" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="agro-card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-extrabold text-forest-900 flex items-center gap-1.5">
                <TrendingUp className="h-4 w-4 text-emeraldBrand-600" />
                Historical Price Trend ({crop || 'Tomato'})
              </h2>
              <p className="text-xs text-[#64786F]">Average modal price across tracked markets</p>
            </div>
            <div className="flex gap-1">
              {[30, 60, 120].map((d) => (
                <button
                  key={d}
                  onClick={() => setHistoryDays(d)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    historyDays === d ? 'bg-forest-800 text-white' : 'bg-cream-200 text-forest-800 hover:bg-cream-300'
                  }`}
                >
                  {d}d
                </button>
              ))}
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={historyData?.series || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDE5" />
                <XAxis dataKey="date" tickFormatter={(d) => d.slice(5)} tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} domain={['auto', 'auto']} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="modal_price" name="Modal ₹/qtl" stroke="#10B981" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="max_price" name="Max ₹/qtl" stroke="#C89B3C" strokeWidth={1.5} strokeDasharray="4 4" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Market Comparison Table */}
      <div className="agro-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-extrabold text-forest-900 flex items-center gap-2">
            <ArrowUpDown className="h-4 w-4 text-forest-700" />
            Mandi Price Table ({records.length} records)
          </h2>
          {priceData?.note && (
            <span className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1">
              {priceData.note}
            </span>
          )}
        </div>

        {isLoading ? (
          <LoadingState message="Fetching market records..." />
        ) : error ? (
          <ErrorBanner message={extractErrorMessage(error)} onRetry={refetch} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#E4E9E0] text-left text-[11px] font-bold uppercase tracking-wider text-[#5A6D64]">
                  <th className="py-3 pr-3">Market Name</th>
                  <th className="py-3 px-3">State / District</th>
                  <th className="py-3 px-3">Crop</th>
                  <th className="py-3 px-3 text-right">Min</th>
                  <th className="py-3 px-3 text-right">Max</th>
                  <th className="py-3 px-3 text-right">Modal</th>
                  <th className="py-3 px-3 text-right">Arrivals</th>
                  <th className="py-3 px-3 text-right">Distance</th>
                  <th className="py-3 pl-3">Source / Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2EB]">
                {records.map((r) => (
                  <tr key={`${r.market_id}-${r.crop_name}-${r.id}`} className="hover:bg-cream-50/80 transition">
                    <td className="py-3 pr-3 font-semibold text-forest-900">{r.market_name}</td>
                    <td className="py-3 px-3 text-xs text-[#556A61]">{r.state}<br />{r.district}</td>
                    <td className="py-3 px-3 font-medium">{r.crop_name}</td>
                    <td className="py-3 px-3 text-right tabular-nums text-[#556A61]">{formatINR(r.min_price)}</td>
                    <td className="py-3 px-3 text-right tabular-nums text-[#556A61]">{formatINR(r.max_price)}</td>
                    <td className="py-3 px-3 text-right tabular-nums font-bold text-forest-900">{formatINR(r.modal_price)}</td>
                    <td className="py-3 px-3 text-right tabular-nums text-[#556A61]">{r.arrival_tonnes} t</td>
                    <td className="py-3 px-3 text-right tabular-nums text-[#556A61]">
                      {r.distance_km != null ? `${r.distance_km} km` : '—'}
                    </td>
                    <td className="py-3 pl-3">
                      <SourceBadge source={r.data_source} />
                      <div className="text-[10.5px] text-[#73847B] mt-1">{r.price_date}</div>
                    </td>
                  </tr>
                ))}
                {records.length === 0 && (
                  <tr>
                    <td colSpan="9" className="py-10 text-center text-sm text-[#64786F]">
                      No market records matched your current filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
