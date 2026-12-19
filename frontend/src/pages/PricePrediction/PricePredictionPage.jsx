import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { TrendingUp, Sparkles, Info, RefreshCw, Activity } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import SourceBadge from '../../components/SourceBadge'
import { ErrorBanner, formatINR } from '../../components/UIHelpers'

export default function PricePredictionPage() {
  const queryClient = useQueryClient()
  const [crop, setCrop] = useState('Tomato')
  const [marketId, setMarketId] = useState('')
  const [horizonDays, setHorizonDays] = useState(14)

  const { data: meta } = useQuery({
    queryKey: ['markets-meta'],
    queryFn: async () => (await api.get('/api/markets')).data,
  })

  const { data: history } = useQuery({
    queryKey: ['prediction-history'],
    queryFn: async () => (await api.get('/api/predictions/history')).data,
  })

  const predictMutation = useMutation({
    mutationFn: async (payload) => (await api.post('/api/predictions/price', payload)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['prediction-history'] })
    },
  })

  const handleRun = (e) => {
    e.preventDefault()
    predictMutation.mutate({
      crop_name: crop,
      market_id: marketId ? Number(marketId) : null,
      horizon_days: Number(horizonDays),
    })
  }

  const res = predictMutation.data

  const chartSeries = res
    ? [
        ...(res.history_tail || []).map((h) => ({
          date: h.date.slice(5),
          historical: h.modal_price,
        })),
        ...(res.forecast_points || []).map((f) => ({
          date: f.date.slice(5),
          forecast: f.predicted_price,
          band: [f.low, f.high],
        })),
      ]
    : []

  const comparisonEntries = res?.metrics_json?.comparison
    ? Object.entries(res.metrics_json.comparison)
    : []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
            <TrendingUp className="h-6 w-6 text-emeraldBrand-600" />
            AI Price Prediction
          </h1>
          <p className="text-sm text-[#586D63] mt-1">
            Scikit-learn time-series regression pipeline comparing Linear Regression, Random Forest, and Gradient Boosting.
          </p>
        </div>
        <SourceBadge source={res?.data_source || 'DEMO DATA'} />
      </div>

      {/* Controls */}
      <form onSubmit={handleRun} className="agro-card p-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 items-end">
        <div>
          <label className="agro-label">Crop</label>
          <select value={crop} onChange={(e) => setCrop(e.target.value)} className="agro-input">
            {(meta?.crops || ['Tomato', 'Potato', 'Onion', 'Mango', 'Banana', 'Apple', 'Rice', 'Wheat']).map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="agro-label">Market (Mandi)</label>
          <select value={marketId} onChange={(e) => setMarketId(e.target.value)} className="agro-input">
            <option value="">Primary / Nearest Market</option>
            {(meta?.markets || []).map((m) => (
              <option key={m.id} value={m.id}>{m.name} ({m.state})</option>
            ))}
          </select>
        </div>
        <div>
          <label className="agro-label">Forecast Horizon</label>
          <select value={horizonDays} onChange={(e) => setHorizonDays(Number(e.target.value))} className="agro-input">
            <option value={7}>Next 7 Days</option>
            <option value={14}>Next 14 Days</option>
            <option value={21}>Next 21 Days</option>
            <option value={30}>Next 30 Days</option>
          </select>
        </div>
        <button type="submit" disabled={predictMutation.isPending} className="agro-btn-emerald w-full py-2.5">
          {predictMutation.isPending ? (
            <><RefreshCw className="h-4 w-4 animate-spin" /> Training & Forecasting...</>
          ) : (
            <><Sparkles className="h-4 w-4" /> Generate Forecast</>
          )}
        </button>
      </form>

      {predictMutation.isError && <ErrorBanner message={extractErrorMessage(predictMutation.error)} />}

      {res ? (
        <div className="space-y-6">
          {/* Summary cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <div className="agro-card p-5">
              <div className="text-xs font-semibold text-[#5E7269]">Current Available Modal</div>
              <div className="text-2xl font-extrabold text-forest-900 tabular-nums mt-1">{formatINR(res.current_modal_price)}/qtl</div>
              <div className="text-xs text-[#64786F] mt-1">{res.market_name}</div>
            </div>
            <div className="agro-card p-5 border-emeraldBrand-500/30">
              <div className="text-xs font-semibold text-[#5E7269]">Forecast ({res.horizon_days}d)</div>
              <div className="text-2xl font-extrabold text-emeraldBrand-600 tabular-nums mt-1">{formatINR(res.predicted_modal_price)}/qtl</div>
              <div className="text-xs font-semibold mt-1 text-forest-800">
                Trend: {res.trend_direction} {res.expected_change_pct !== undefined ? `(${res.expected_change_pct > 0 ? '+' : ''}${res.expected_change_pct}%)` : ''}
              </div>
            </div>
            <div className="agro-card p-5">
              <div className="text-xs font-semibold text-[#5E7269]">Estimated Uncertainty Range</div>
              <div className="text-xl font-extrabold text-forest-900 tabular-nums mt-1">
                {formatINR(res.predicted_low)} – {formatINR(res.predicted_high)}
              </div>
              <div className="text-xs text-[#64786F] mt-1">±1.65× test residual spread</div>
            </div>
            <div className="agro-card p-5">
              <div className="text-xs font-semibold text-[#5E7269]">Confidence & Model</div>
              <div className={`text-xl font-extrabold mt-1 ${res.confidence_level === 'Moderate' ? 'text-emeraldBrand-600' : 'text-amber-600'}`}>{res.confidence_level}</div>
              <div className="text-[11px] text-[#64786F] mt-1 truncate">{res.model_used}</div>
            </div>
          </div>

          {/* Chart */}
          <div className="agro-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-extrabold text-forest-900">Historical Prices & {res.horizon_days}-Day Forecast Band</h2>
                <p className="text-xs text-[#64786F]">{res.crop_name} at {res.market_name}</p>
              </div>
              <SourceBadge source={res.data_source} />
            </div>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={chartSeries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E8EDE5" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} domain={['auto', 'auto']} />
                  <Tooltip />
                  <Legend />
                  <Area
                    type="monotone"
                    dataKey="band"
                    name="Uncertainty Range"
                    fill="#10B981"
                    fillOpacity={0.14}
                    stroke="none"
                  />
                  <Line type="monotone" dataKey="historical" name="Historical Modal ₹/qtl" stroke="#0E3B2E" strokeWidth={2.4} dot={false} />
                  <Line type="monotone" dataKey="forecast" name="Predicted Modal ₹/qtl" stroke="#C89B3C" strokeWidth={2.5} strokeDasharray="6 3" dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Model Evaluation Comparison */}
          <div className="agro-card p-6 space-y-4">
            <div className="flex items-center gap-2">
              <Activity className="h-5 w-5 text-emeraldBrand-600" />
              <h2 className="text-base font-extrabold text-forest-900">Held-Out Model Evaluation Metrics (80/20 Chronological Split)</h2>
            </div>

            {comparisonEntries.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-[#E4E9E0] text-left text-[11px] font-bold uppercase tracking-wider text-[#5A6D64]">
                      <th className="py-2.5 pr-4">Model</th>
                      <th className="py-2.5 px-4 text-right">MAE (₹/qtl)</th>
                      <th className="py-2.5 px-4 text-right">RMSE (₹/qtl)</th>
                      <th className="py-2.5 pl-4 text-right">R² Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EEF2EB]">
                    {comparisonEntries.map(([name, m]) => (
                      <tr key={name} className={name === res.model_used ? 'bg-emerald-50/60 font-semibold' : ''}>
                        <td className="py-3 pr-4">
                          {name}{' '}
                          {name === res.model_used && (
                            <span className="ml-2 rounded-full bg-emeraldBrand-600 px-2 py-0.5 text-[10px] text-white">Selected</span>
                          )}
                        </td>
                        <td className="py-3 px-4 text-right tabular-nums">{m.mae}</td>
                        <td className="py-3 px-4 text-right tabular-nums">{m.rmse}</td>
                        <td className="py-3 pl-4 text-right tabular-nums">{m.r2}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-[#586D63]">Baseline moving average used due to limited historical rows.</p>
            )}

            <div className="flex items-start gap-2.5 rounded-xl bg-amber-50 border border-amber-200 p-3.5 text-xs text-amber-900">
              <Info className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" />
              <span>
                {res.metrics_json?.note} Training rows: {res.metrics_json?.train_rows ?? '—'} · Test rows: {res.metrics_json?.test_rows ?? '—'}.
                Agricultural prices fluctuate sharply with weather and policy shocks; treat forecasts as directional support rather than guarantees.
              </span>
            </div>
          </div>
        </div>
      ) : (
        <div className="agro-card p-10 text-center space-y-2">
          <Sparkles className="h-8 w-8 text-emeraldBrand-600 mx-auto" />
          <h3 className="text-base font-bold text-forest-900">Run Your First Price Forecast</h3>
          <p className="text-sm text-[#5A6D64] max-w-lg mx-auto">
            Choose a crop, market, and horizon above. The backend trains and compares three scikit-learn regressors on the available historical series and returns real MAE, RMSE, and R² evaluation metrics.
          </p>
        </div>
      )}

      {/* Prediction History */}
      {history?.length > 0 && (
        <div className="agro-card p-6 space-y-3">
          <h2 className="text-base font-extrabold text-forest-900">Recent Forecast Runs</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#E4E9E0] text-left text-[11px] font-bold uppercase tracking-wider text-[#5A6D64]">
                  <th className="py-2 pr-3">Crop</th>
                  <th className="py-2 px-3">Market</th>
                  <th className="py-2 px-3">Horizon</th>
                  <th className="py-2 px-3 text-right">Current</th>
                  <th className="py-2 px-3 text-right">Predicted</th>
                  <th className="py-2 pl-3">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2EB]">
                {history.slice(0, 6).map((h) => (
                  <tr key={h.id}>
                    <td className="py-2.5 pr-3 font-semibold">{h.crop_name}</td>
                    <td className="py-2.5 px-3 text-xs text-[#556A61]">{h.market_name}</td>
                    <td className="py-2.5 px-3 tabular-nums">{h.horizon_days}d</td>
                    <td className="py-2.5 px-3 text-right tabular-nums">{formatINR(h.current_modal_price)}</td>
                    <td className="py-2.5 px-3 text-right tabular-nums font-bold text-emeraldBrand-600">{formatINR(h.predicted_modal_price)}</td>
                    <td className="py-2.5 pl-3 text-xs">{h.confidence_level}</td>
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
