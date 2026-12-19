import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ThermometerSnowflake, AlertTriangle, CheckCircle2, RefreshCw, Shield } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import { ErrorBanner } from '../../components/UIHelpers'

const CROPS = ['Tomato', 'Potato', 'Onion', 'Mango', 'Banana', 'Apple', 'Rice', 'Wheat']
const STORAGE_TYPES = ['Ambient Shed', 'Ventilated Crates', 'Cold Storage', 'Dry Raised Rack', 'Open Floor Heap', 'Dry Gunny Warehouse']
const CONDITIONS = ['Excellent', 'Good', 'Fair / Minor Bruising', 'Damaged / Overripe']

export default function SpoilageRiskPage() {
  const queryClient = useQueryClient()
  const todayStr = new Date().toISOString().split('T')[0]

  const [form, setForm] = useState({
    crop_name: 'Tomato',
    harvest_date: todayStr,
    storage_temp_c: 28,
    storage_humidity_pct: 76,
    storage_condition: 'Ventilated Crates',
    transport_hours: 4,
    crop_condition: 'Good',
  })

  const { data: history } = useQuery({
    queryKey: ['spoilage-history'],
    queryFn: async () => (await api.get('/api/spoilage/history')).data,
  })

  const assessMutation = useMutation({
    mutationFn: async (payload) => (await api.post('/api/spoilage/assess', payload)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['spoilage-history'] })
      queryClient.invalidateQueries({ queryKey: ['notifications'] })
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    assessMutation.mutate({
      ...form,
      storage_temp_c: Number(form.storage_temp_c),
      storage_humidity_pct: Number(form.storage_humidity_pct),
      transport_hours: Number(form.transport_hours),
    })
  }

  const res = assessMutation.data
  const riskTone =
    res?.risk_category === 'High'
      ? { badge: 'bg-red-100 text-red-800 border-red-200', bar: 'bg-red-600', ring: 'border-red-300' }
      : res?.risk_category === 'Moderate'
      ? { badge: 'bg-amber-100 text-amber-800 border-amber-200', bar: 'bg-amber-500', ring: 'border-amber-300' }
      : { badge: 'bg-emerald-100 text-emerald-800 border-emerald-200', bar: 'bg-emerald-600', ring: 'border-emerald-300' }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
          <ThermometerSnowflake className="h-6 w-6 text-emeraldBrand-600" />
          Post-Harvest Spoilage Risk Prediction
        </h1>
        <p className="text-sm text-[#586D63] mt-1">
          Explainable crop-physiology risk model evaluating temperature, humidity, harvest age, storage, and transit stress.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <form onSubmit={handleSubmit} className="lg:col-span-5 agro-card p-6 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="agro-label">Crop Type</label>
              <select value={form.crop_name} onChange={(e) => setForm({ ...form, crop_name: e.target.value })} className="agro-input">
                {CROPS.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="agro-label">Harvest Date</label>
              <input type="date" value={form.harvest_date} onChange={(e) => setForm({ ...form, harvest_date: e.target.value })} className="agro-input" />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="agro-label">Storage Temp (°C)</label>
              <input type="number" step="0.5" min="-5" max="55" value={form.storage_temp_c} onChange={(e) => setForm({ ...form, storage_temp_c: e.target.value })} className="agro-input" />
            </div>
            <div>
              <label className="agro-label">Humidity (% RH)</label>
              <input type="number" min="5" max="100" value={form.storage_humidity_pct} onChange={(e) => setForm({ ...form, storage_humidity_pct: e.target.value })} className="agro-input" />
            </div>
          </div>

          <div>
            <label className="agro-label">Storage Condition</label>
            <select value={form.storage_condition} onChange={(e) => setForm({ ...form, storage_condition: e.target.value })} className="agro-input">
              {STORAGE_TYPES.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="agro-label">Transit Duration (hrs)</label>
              <input type="number" step="0.5" min="0" max="120" value={form.transport_hours} onChange={(e) => setForm({ ...form, transport_hours: e.target.value })} className="agro-input" />
            </div>
            <div>
              <label className="agro-label">Crop Condition</label>
              <select value={form.crop_condition} onChange={(e) => setForm({ ...form, crop_condition: e.target.value })} className="agro-input">
                {CONDITIONS.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>

          {assessMutation.isError && <ErrorBanner message={extractErrorMessage(assessMutation.error)} />}

          <button type="submit" disabled={assessMutation.isPending} className="agro-btn-primary w-full py-3">
            {assessMutation.isPending ? (
              <><RefreshCw className="h-4 w-4 animate-spin" /> Evaluating Risk...</>
            ) : (
              <><ThermometerSnowflake className="h-4 w-4" /> Assess Spoilage Risk</>
            )}
          </button>
        </form>

        <div className="lg:col-span-7 agro-card p-6 space-y-5">
          {res ? (
            <>
              <div className={`rounded-2xl border-2 p-5 ${riskTone.ring} bg-cream-50`}>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <span className="text-xs font-bold uppercase tracking-wider text-[#5A6D64]">Risk Assessment — {res.crop_name}</span>
                    <div className="flex items-center gap-3 mt-1">
                      <span className="text-4xl font-extrabold tabular-nums text-forest-900">{res.risk_score}</span>
                      <span className="text-sm font-semibold text-[#64786F]">/ 100</span>
                      <span className={`rounded-full border px-3 py-0.5 text-xs font-bold ${riskTone.badge}`}>
                        {res.risk_category} Risk
                      </span>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-[11px] font-semibold text-[#5E7269]">Illustrative Safe Window*</div>
                    <div className="text-xl font-extrabold tabular-nums text-forest-900">~{res.estimated_safe_window_days} days</div>
                  </div>
                </div>
                <div className="mt-4 h-3 w-full rounded-full bg-[#E1E7DD] overflow-hidden">
                  <div className={`h-full rounded-full transition-all duration-500 ${riskTone.bar}`} style={{ width: `${res.risk_score}%` }} />
                </div>
              </div>

              <div className="space-y-2.5">
                <h3 className="text-xs font-bold uppercase tracking-wider text-forest-800">Main Contributing Factors</h3>
                <div className="space-y-2">
                  {res.contributing_factors?.map((f, i) => (
                    <div key={i} className="rounded-xl border border-[#E4E9E0] bg-white p-3.5 flex items-start justify-between gap-3">
                      <div>
                        <div className="text-xs font-bold text-forest-900">{f.factor}</div>
                        <p className="text-xs text-[#556A61] mt-0.5">{f.detail}</p>
                      </div>
                      <span
                        className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          f.impact === 'High'
                            ? 'bg-red-100 text-red-700'
                            : f.impact === 'Moderate'
                            ? 'bg-amber-100 text-amber-700'
                            : 'bg-emerald-100 text-emerald-700'
                        }`}
                      >
                        {f.impact}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="rounded-xl bg-cream-50 border border-[#E4E9E0] p-4 space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-forest-800">Storage Recommendations</h3>
                  <ul className="space-y-1.5 text-xs text-[#4A5D55]">
                    {res.storage_recommendations?.map((r, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 mt-0.5 text-emeraldBrand-600" />
                        <span>{r}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-xl bg-sky-50/50 border border-sky-200 p-4 space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-sky-900">Transportation Recommendations</h3>
                  <ul className="space-y-1.5 text-xs text-sky-950">
                    {res.transport_recommendations?.map((r, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5 text-sky-700" />
                        <span>{r}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <p className="text-[11px] text-[#6E8077] flex items-center gap-1.5">
                <Shield className="h-3.5 w-3.5" />
                *Methodology: {res.methodology}. Not a lab-validated shelf-life guarantee.
              </p>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center h-full py-12 text-center">
              <ThermometerSnowflake className="h-10 w-10 text-[#9DB098] mb-3" />
              <h3 className="text-base font-bold text-forest-900">Explainable Risk Scoring</h3>
              <p className="text-xs text-[#64786F] max-w-sm mt-1">
                Enter your crop storage temperature, humidity, harvest date, and expected transit hours to see which factors drive spoilage exposure.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* History */}
      {history?.length > 0 && (
        <div className="agro-card p-6 space-y-3">
          <h2 className="text-base font-extrabold text-forest-900">Spoilage Assessment History</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#E4E9E0] text-left text-[11px] font-bold uppercase tracking-wider text-[#5A6D64]">
                  <th className="py-2 pr-3">Crop</th>
                  <th className="py-2 px-3">Temp / RH</th>
                  <th className="py-2 px-3">Storage</th>
                  <th className="py-2 px-3">Transit</th>
                  <th className="py-2 px-3 text-right">Score</th>
                  <th className="py-2 pl-3">Risk Level</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2EB]">
                {history.slice(0, 8).map((h) => (
                  <tr key={h.id}>
                    <td className="py-2.5 pr-3 font-semibold">{h.crop_name}</td>
                    <td className="py-2.5 px-3 tabular-nums text-xs">{h.storage_temp_c}°C / {h.storage_humidity_pct}%</td>
                    <td className="py-2.5 px-3 text-xs text-[#556A61]">{h.storage_condition}</td>
                    <td className="py-2.5 px-3 text-xs tabular-nums">{h.transport_hours} hrs</td>
                    <td className="py-2.5 px-3 text-right tabular-nums font-bold">{h.risk_score}</td>
                    <td className="py-2.5 pl-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10.5px] font-bold ${
                          h.risk_category === 'High'
                            ? 'bg-red-100 text-red-700'
                            : h.risk_category === 'Moderate'
                            ? 'bg-amber-100 text-amber-700'
                            : 'bg-emerald-100 text-emerald-700'
                        }`}
                      >
                        {h.risk_category}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
