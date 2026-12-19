import React, { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  MapPin,
  CloudSun,
  Sprout,
  TrendingUp,
  AlertTriangle,
  Truck,
  Sparkles,
  ArrowUpRight,
  Compass,
  CheckCircle2,
  Droplets,
  Wind,
  RefreshCw,
} from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts'
import api, { extractErrorMessage } from '../../services/api'
import SourceBadge from '../../components/SourceBadge'
import { LoadingState, ErrorBanner, formatINR } from '../../components/UIHelpers'
import { useLanguage } from '../../contexts/LanguageContext'

const ENGINE_CROPS = ['Tomato', 'Potato', 'Onion', 'Mango', 'Banana', 'Apple', 'Rice', 'Wheat']

export default function DashboardPage() {
  const { t } = useLanguage()
  const [engineCrop, setEngineCrop] = useState('Tomato')
  const [engineQty, setEngineQty] = useState(20)
  const [engineTemp, setEngineTemp] = useState(27)
  const [engineHumidity, setEngineHumidity] = useState(74)

  const { data: dash, isLoading, error, refetch } = useQuery({
    queryKey: ['dashboard'],
    queryFn: async () => (await api.get('/api/farmer/dashboard')).data,
  })

  const engineMutation = useMutation({
    mutationFn: async (payload) => (await api.post('/api/decision-engine/recommend', payload)).data,
  })

  const runEngine = (e) => {
    e?.preventDefault()
    engineMutation.mutate({
      crop_name: engineCrop,
      quantity_quintals: Number(engineQty) || 20,
      storage_temp_c: Number(engineTemp) || 26,
      storage_humidity_pct: Number(engineHumidity) || 70,
      horizon_days: 7,
    })
  }

  if (isLoading) return <LoadingState message="Loading your Farm-to-Market dashboard..." />
  if (error) return <ErrorBanner message={extractErrorMessage(error)} onRetry={refetch} />

  const summary = dash?.summary || {}
  const weather = dash?.weather || {}
  const opportunities = dash?.nearby_opportunities || []
  const recResult = engineMutation.data

  const chartData = opportunities.slice(0, 5).map((o) => ({
    name: o.market_name.split(' ')[0],
    modal: o.modal_price,
    fullName: o.market_name,
  }))

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative overflow-hidden rounded-3xl bg-forest-900 p-6 sm:p-8 text-white shadow-card"
      >
        <div className="absolute -right-24 -top-24 h-72 w-72 rounded-full bg-emeraldBrand-500/20 blur-3xl pointer-events-none" />
        <div className="absolute right-10 bottom-0 h-44 w-44 rounded-full bg-gold-500/15 blur-2xl pointer-events-none" />

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="space-y-2.5 max-w-2xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-emerald-100">
                <MapPin className="h-3.5 w-3.5 text-gold-400" />
                {dash?.location}
              </span>
              <SourceBadge source={dash?.market_data_source || 'DEMO DATA'} className="!bg-amber-400/20 !text-amber-200 !border-amber-300/30" />
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              {t('welcome')}, {dash?.farmer?.full_name?.split(' ')[0]}
            </h1>
            <p className="text-sm text-emerald-100/80 leading-relaxed">
              Your supply chain intelligence overview for <strong className="text-white">{dash?.focus_crop}</strong> and{' '}
              {summary.registered_crops_count} registered crop lots ({summary.total_inventory_quintals} qtl total).
            </p>
          </div>

          {/* Weather Widget */}
          <div className="shrink-0 rounded-2xl border border-white/15 bg-white/10 backdrop-blur-md p-4 sm:min-w-[260px]">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-emerald-100">
                <CloudSun className="h-4 w-4 text-gold-400" />
                {weather.condition || 'Partly cloudy'}
              </div>
              <SourceBadge source={weather.data_source || 'DEMO DATA'} className="!px-2 !py-0 !text-[9px] !bg-white/10 !text-white !border-white/20" />
            </div>
            <div className="flex items-end justify-between gap-4">
              <div className="text-3xl font-extrabold tabular-nums">{weather.temperature_c ?? 26}°C</div>
              <div className="text-[11px] text-emerald-100/80 space-y-1 text-right">
                <div className="flex items-center justify-end gap-1">
                  <Droplets className="h-3 w-3 text-emeraldBrand-400" />
                  {weather.humidity_pct ?? 70}% RH
                </div>
                <div className="flex items-center justify-end gap-1">
                  <Wind className="h-3 w-3 text-emeraldBrand-400" />
                  {weather.wind_kmh ?? 10} km/h
                </div>
              </div>
            </div>
          </div>
        </div>
      </motion.section>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {[
          {
            label: 'Registered Inventory',
            value: `${summary.total_inventory_quintals || 0} qtl`,
            sub: `${summary.registered_crops_count || 0} crops across ${summary.total_farms || 0} farms`,
            icon: Sprout,
            tone: 'bg-emerald-50 text-emerald-700',
            link: '/farm',
          },
          {
            label: `Top ${dash?.focus_crop} Modal Price`,
            value: `${formatINR(summary.best_modal_price)}/qtl`,
            sub: `Avg top 5: ${formatINR(summary.avg_modal_price)}/qtl`,
            icon: TrendingUp,
            tone: 'bg-amber-50 text-amber-700',
            link: '/markets',
          },
          {
            label: 'Latest Spoilage Check',
            value: dash?.spoilage_alerts?.[0] ? `${dash.spoilage_alerts[0].risk_category} (${dash.spoilage_alerts[0].risk_score})` : 'No checks',
            sub: dash?.spoilage_alerts?.[0]?.crop_name || 'Run an assessment',
            icon: AlertTriangle,
            tone: dash?.spoilage_alerts?.[0]?.risk_category === 'High' ? 'bg-red-50 text-red-700' : 'bg-orange-50 text-orange-700',
            link: '/spoilage',
          },
          {
            label: 'Active Transport Bookings',
            value: String(summary.active_bookings || 0),
            sub: 'Track dispatches & freight',
            icon: Truck,
            tone: 'bg-sky-50 text-sky-700',
            link: '/logistics',
          },
        ].map((kpi) => (
          <Link
            key={kpi.label}
            to={kpi.link}
            className="agro-card p-5 flex flex-col justify-between gap-3 hover:border-emeraldBrand-500/40 transition group"
          >
            <div className="flex items-start justify-between">
              <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${kpi.tone}`}>
                <kpi.icon className="h-5 w-5" />
              </div>
              <ArrowUpRight className="h-4 w-4 text-[#8FA097] group-hover:text-emeraldBrand-600 transition" />
            </div>
            <div>
              <div className="text-xs font-semibold text-[#5E7269]">{kpi.label}</div>
              <div className="text-2xl font-extrabold text-forest-900 tabular-nums mt-0.5">{kpi.value}</div>
              <div className="text-[11.5px] text-[#6E8077] mt-1">{kpi.sub}</div>
            </div>
          </Link>
        ))}
      </div>

      {/* CENTRAL DIFFERENTIATOR: FARM-TO-MARKET INTELLIGENCE ENGINE */}
      <section className="agro-card overflow-hidden border-emeraldBrand-500/25">
        <div className="bg-gradient-to-r from-forest-800 via-forest-700 to-emeraldBrand-600 px-6 py-4 text-white flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/15">
              <Compass className="h-5 w-5 text-gold-400" />
            </div>
            <div>
              <h2 className="text-base font-extrabold tracking-tight">Farm-to-Market Intelligence Engine</h2>
              <p className="text-xs text-emerald-50/80">
                Unifies mandi prices, ML trend forecast, spoilage exposure & freight estimates into one net-profit decision.
              </p>
            </div>
          </div>
          <SourceBadge source="DEMO DATA" className="!bg-white/15 !text-white !border-white/25" />
        </div>

        <div className="p-6 space-y-5">
          <form onSubmit={runEngine} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end">
            <div>
              <label className="agro-label">Select Crop</label>
              <select value={engineCrop} onChange={(e) => setEngineCrop(e.target.value)} className="agro-input">
                {ENGINE_CROPS.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="agro-label">Quantity (Quintals)</label>
              <input type="number" min="1" max="1000" value={engineQty} onChange={(e) => setEngineQty(e.target.value)} className="agro-input" />
            </div>
            <div>
              <label className="agro-label">Storage Temp (°C)</label>
              <input type="number" min="0" max="50" value={engineTemp} onChange={(e) => setEngineTemp(e.target.value)} className="agro-input" />
            </div>
            <div>
              <label className="agro-label">Humidity (% RH)</label>
              <input type="number" min="10" max="100" value={engineHumidity} onChange={(e) => setEngineHumidity(e.target.value)} className="agro-input" />
            </div>
            <button type="submit" disabled={engineMutation.isPending} className="agro-btn-emerald w-full py-2.5">
              {engineMutation.isPending ? (
                <><RefreshCw className="h-4 w-4 animate-spin" /> Analyzing...</>
              ) : (
                <><Sparkles className="h-4 w-4" /> Analyze Best Market</>
              )}
            </button>
          </form>

          {engineMutation.isError && <ErrorBanner message={extractErrorMessage(engineMutation.error)} />}

          {recResult && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
              <div className="rounded-2xl bg-cream-100 border border-[#D8E2D4] p-5">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emeraldBrand-600">
                    <CheckCircle2 className="h-4 w-4" />
                    Unified Recommendation — {recResult.recommended_market?.market_name}
                  </span>
                  <SourceBadge source={recResult.data_source} />
                </div>
                <p className="text-sm font-medium text-forest-900 leading-relaxed">{recResult.summary}</p>
                <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-2">
                  {recResult.factors?.map((f, idx) => (
                    <div key={idx} className="flex items-start gap-2 text-xs text-[#4A5D55]">
                      <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-gold-500 shrink-0" />
                      <span>{f}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-[#E4E9E0] text-left text-[11px] font-bold uppercase tracking-wider text-[#5A6D64]">
                      <th className="py-2.5 pr-3">Market</th>
                      <th className="py-2.5 px-3">Distance</th>
                      <th className="py-2.5 px-3">Modal Price</th>
                      <th className="py-2.5 px-3">Gross Revenue</th>
                      <th className="py-2.5 px-3">Est. Freight</th>
                      <th className="py-2.5 px-3">Spoilage Est.</th>
                      <th className="py-2.5 pl-3 text-right">Net Realization</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EEF2EB]">
                    {recResult.options?.map((opt, idx) => (
                      <tr key={opt.market_id} className={idx === 0 ? 'bg-emerald-50/50 font-semibold' : ''}>
                        <td className="py-3 pr-3">
                          <div className="text-forest-900">{opt.market_name}</div>
                          <div className="text-[11px] font-normal text-[#6B7E75]">{opt.matched_transport}</div>
                        </td>
                        <td className="py-3 px-3 tabular-nums text-[#4A5D55]">{opt.estimated_road_km} km</td>
                        <td className="py-3 px-3 tabular-nums">{formatINR(opt.modal_price_inr_qtl)}/qtl</td>
                        <td className="py-3 px-3 tabular-nums">{formatINR(opt.gross_revenue_inr)}</td>
                        <td className="py-3 px-3 tabular-nums text-amber-700">−{formatINR(opt.estimated_freight_inr)}</td>
                        <td className="py-3 px-3 tabular-nums text-red-700">−{formatINR(opt.estimated_spoilage_loss_inr)} ({opt.spoilage_loss_pct}%)</td>
                        <td className="py-3 pl-3 text-right tabular-nums text-emeraldBrand-600 font-bold">
                          {formatINR(opt.net_realization_inr)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </motion.div>
          )}
        </div>
      </section>

      {/* Main Split Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Market Comparison Chart */}
        <div className="lg:col-span-7 agro-card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-extrabold text-forest-900">Top {dash?.focus_crop} Market Prices</h2>
              <p className="text-xs text-[#64786F]">Latest available modal prices (INR/quintal)</p>
            </div>
            <SourceBadge source={dash?.market_data_source || 'DEMO DATA'} />
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDE5" />
                <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#4A5D55' }} />
                <YAxis tick={{ fontSize: 12, fill: '#4A5D55' }} />
                <Tooltip
                  formatter={(v) => [`₹${v}/qtl`, 'Modal Price']}
                  labelFormatter={(_, payload) => payload?.[0]?.payload?.fullName || ''}
                  contentStyle={{ borderRadius: 12, borderColor: '#DCE3D8' }}
                />
                <Bar dataKey="modal" fill="#0E3B2E" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* AI Recommendations */}
        <div className="lg:col-span-5 agro-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-forest-900">Actionable Insights</h2>
            <Sparkles className="h-4 w-4 text-gold-500" />
          </div>
          <div className="space-y-3">
            {dash?.recommendations?.map((rec, i) => (
              <div key={i} className="rounded-xl border border-[#E4E9E0] bg-cream-50 p-3.5">
                <div className="text-xs font-bold text-forest-900">{rec.title}</div>
                <p className="mt-1 text-xs leading-relaxed text-[#556A61]">{rec.detail}</p>
              </div>
            ))}
          </div>
          <div className="pt-1 flex flex-wrap gap-2">
            <Link to="/assistant" className="agro-btn-primary text-xs py-2">Ask AI Assistant</Link>
            <Link to="/predictions" className="agro-btn-secondary text-xs py-2">View Price Forecast</Link>
          </div>
        </div>
      </div>

      {/* Bottom Grid: Crops & Logistics Updates */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="agro-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-forest-900">Registered Crops</h2>
            <Link to="/farm" className="text-xs font-semibold text-emeraldBrand-600 hover:underline">Manage →</Link>
          </div>
          <div className="divide-y divide-[#EEF2EB]">
            {(dash?.crops || []).slice(0, 5).map((crop) => (
              <div key={crop.id} className="py-3 flex items-center justify-between gap-3">
                <div>
                  <div className="text-sm font-bold text-forest-900">{crop.crop_name}</div>
                  <div className="text-xs text-[#64786F]">{crop.variety || crop.category} · {crop.storage_condition}</div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold tabular-nums text-forest-900">{crop.quantity_quintals} qtl</div>
                  <span className="inline-block rounded-full bg-cream-200 px-2 py-0.5 text-[10px] font-semibold text-forest-800">{crop.status}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="agro-card p-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-base font-extrabold text-forest-900">Recent Logistics Bookings</h2>
            <Link to="/logistics" className="text-xs font-semibold text-emeraldBrand-600 hover:underline whitespace-nowrap shrink-0">Open Logistics →</Link>
          </div>
          {dash?.logistics_updates?.length ? (
            <div className="divide-y divide-[#EEF2EB]">
              {dash.logistics_updates.map((b) => (
                <div key={b.id} className="py-3 flex items-center justify-between gap-3">
                  <div>
                    <div className="text-sm font-bold text-forest-900">{b.crop_name} ({b.quantity_quintals} qtl)</div>
                    <div className="text-xs text-[#64786F]">→ {b.delivery_destination} · {b.pickup_date}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-bold tabular-nums text-forest-900">{formatINR(b.estimated_cost_inr)}</div>
                    <span className={`inline-block rounded-full border px-2 py-0.5 text-[10px] font-bold ${
                      b.status === 'Cancelled'
                        ? 'bg-stone-100 text-stone-600 border-stone-200'
                        : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    }`}>{b.status}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-[#64786F] py-6 text-center">No transport bookings yet.</p>
          )}
        </div>
      </div>
    </div>
  )
}
