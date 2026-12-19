import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ScanLine, UploadCloud, ShieldAlert, CheckCircle2, RefreshCw } from 'lucide-react'
import api, { API_BASE_URL, extractErrorMessage } from '../../services/api'
import SourceBadge from '../../components/SourceBadge'
import { ErrorBanner } from '../../components/UIHelpers'

const SUPPORTED = ['Tomato', 'Potato', 'Apple', 'Banana', 'Mango']
const MAX_MB = 5

export default function CropQualityPage() {
  const queryClient = useQueryClient()
  const [cropName, setCropName] = useState('Tomato')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [validationError, setValidationError] = useState('')

  const { data: history } = useQuery({
    queryKey: ['quality-history'],
    queryFn: async () => (await api.get('/api/quality/history')).data,
  })

  const uploadMutation = useMutation({
    mutationFn: async () => {
      const fd = new FormData()
      fd.append('crop_name', cropName)
      fd.append('image', file)
      const res = await api.post('/api/quality/analyze', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      return res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['quality-history'] })
    },
  })

  const handleFileChange = (selected) => {
    setValidationError('')
    if (!selected) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(selected.type)) {
      setValidationError('Please select a JPEG, PNG, or WebP image file.')
      return
    }
    if (selected.size > MAX_MB * 1024 * 1024) {
      setValidationError(`Image exceeds maximum allowed size of ${MAX_MB} MB.`)
      return
    }
    setFile(selected)
    setPreview(URL.createObjectURL(selected))
  }

  const handleAnalyze = (e) => {
    e.preventDefault()
    if (!file) {
      setValidationError('Please upload a crop photograph first.')
      return
    }
    uploadMutation.mutate()
  }

  const result = uploadMutation.data

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
            <ScanLine className="h-6 w-6 text-emeraldBrand-600" />
            AI Crop Quality Assessment
          </h1>
          <p className="text-sm text-[#586D63] mt-1">
            Upload a clear daylight photograph of harvested produce for visual inspection and grading guidance.
          </p>
        </div>
        <SourceBadge source="DEMO MODE" />
      </div>

      {/* Transparency disclaimer */}
      <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs leading-relaxed text-amber-900">
        <ShieldAlert className="h-5 w-5 shrink-0 text-amber-700 mt-0.5" />
        <div>
          <strong>Important Notice:</strong> This is an AI-assisted visual assessment — <em>not</em> an official agricultural grading certificate. It cannot diagnose invisible internal damage from a standard photograph. When no pretrained neural weights are configured, AgroChain AI runs real Pillow/NumPy color, uniformity, dark-spot, and sharpness analysis in clearly labeled demonstration mode.
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Upload panel */}
        <form onSubmit={handleAnalyze} className="lg:col-span-5 agro-card p-6 space-y-5">
          <div>
            <label className="agro-label">Crop Category</label>
            <select value={cropName} onChange={(e) => setCropName(e.target.value)} className="agro-input">
              {SUPPORTED.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>

          <label
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault()
              handleFileChange(e.dataTransfer.files?.[0])
            }}
            className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#C7D4C2] bg-cream-50 hover:bg-cream-100 p-6 cursor-pointer transition text-center min-h-[220px]"
          >
            {preview ? (
              <img src={preview} alt="Crop preview" className="max-h-56 rounded-xl object-contain shadow-sm" />
            ) : (
              <>
                <UploadCloud className="h-10 w-10 text-emeraldBrand-600 mb-3" />
                <div className="text-sm font-bold text-forest-900">Click or drop crop photo here</div>
                <div className="text-xs text-[#64786F] mt-1">JPEG, PNG, or WebP · Max {MAX_MB} MB</div>
              </>
            )}
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={(e) => handleFileChange(e.target.files?.[0])}
              className="sr-only"
            />
          </label>

          {validationError && <ErrorBanner message={validationError} />}
          {uploadMutation.isError && <ErrorBanner message={extractErrorMessage(uploadMutation.error)} />}

          <button type="submit" disabled={uploadMutation.isPending || !file} className="agro-btn-primary w-full py-3">
            {uploadMutation.isPending ? (
              <><RefreshCw className="h-4 w-4 animate-spin" /> Inspecting Image...</>
            ) : (
              <><ScanLine className="h-4 w-4" /> Assess Visual Quality</>
            )}
          </button>
        </form>

        {/* Results panel */}
        <div className="lg:col-span-7 agro-card p-6 space-y-5">
          {result ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#EDF1EA] pb-4">
                <div>
                  <span className="text-xs font-bold uppercase tracking-wider text-emeraldBrand-600">Visual Inspection Result</span>
                  <h2 className="text-xl font-extrabold text-forest-900 mt-0.5">{result.quality_grade}</h2>
                  <p className="text-xs text-[#64786F] mt-0.5">
                    Crop: {result.crop_name} · Mode: {result.model_mode}
                  </p>
                </div>
                <div className="text-right">
                  <div className="text-[11px] font-semibold text-[#5A6D64]">Model Confidence</div>
                  <div className="text-2xl font-extrabold text-forest-900 tabular-nums">
                    {Math.round(result.confidence_score * 100)}%
                  </div>
                </div>
              </div>

              {/* Image Feature Bars */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {[
                  { label: 'Color Match', val: result.metrics_json?.color_match_pct },
                  { label: 'Uniformity', val: result.metrics_json?.uniformity_pct },
                  { label: 'Dark Spots', val: result.metrics_json?.dark_spot_pct },
                  { label: 'Sharpness', val: result.metrics_json?.sharpness_score },
                ].map((m) => (
                  <div key={m.label} className="rounded-xl bg-cream-50 border border-[#E4E9E0] p-3">
                    <div className="text-[11px] font-semibold text-[#5E7269]">{m.label}</div>
                    <div className="text-lg font-extrabold tabular-nums text-forest-900 mt-0.5">{m.val ?? 0}%</div>
                    <div className="mt-1.5 h-1.5 w-full rounded-full bg-[#DCE4D8] overflow-hidden">
                      <div
                        className={`h-full rounded-full ${m.label === 'Dark Spots' ? 'bg-amber-500' : 'bg-emeraldBrand-600'}`}
                        style={{ width: `${Math.min(100, m.val || 0)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="rounded-xl bg-cream-50 border border-[#E4E9E0] p-4 space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-forest-800">Visible Observations</h3>
                  <ul className="space-y-1.5 text-xs text-[#4A5D55]">
                    {result.observations?.map((obs, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-forest-700 shrink-0" />
                        <span>{obs}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-xl bg-emerald-50/50 border border-emerald-200 p-4 space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-800">Suggested Next Steps</h3>
                  <ul className="space-y-1.5 text-xs text-forest-900">
                    {result.next_steps?.map((ns, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 mt-0.5 text-emeraldBrand-600" />
                        <span>{ns}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <p className="text-[11px] text-[#6A7B73] border-t border-[#EDF1EA] pt-3">
                {result.disclaimer}
              </p>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center h-full py-12 text-center">
              <ScanLine className="h-10 w-10 text-[#9DB098] mb-3" />
              <h3 className="text-base font-bold text-forest-900">Awaiting Crop Photograph</h3>
              <p className="text-xs text-[#64786F] max-w-sm mt-1">
                Select one of the supported crops ({SUPPORTED.join(', ')}) and upload a photo to view real color, uniformity, blemish-proxy, and sharpness metrics.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* History */}
      {history?.length > 0 && (
        <div className="agro-card p-6 space-y-4">
          <h2 className="text-base font-extrabold text-forest-900">Previous Visual Assessments</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {history.slice(0, 6).map((item) => (
              <div key={item.id} className="rounded-xl border border-[#E4E9E0] overflow-hidden flex flex-col">
                {item.image_url && (
                  <img
                    src={`${API_BASE_URL}${item.image_url}`}
                    alt={item.crop_name}
                    className="h-36 w-full object-cover bg-cream-200"
                  />
                )}
                <div className="p-3.5 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-forest-900">{item.crop_name}</span>
                    <span className="text-[10px] text-[#64786F]">{new Date(item.created_at).toLocaleDateString()}</span>
                  </div>
                  <div className="text-xs font-semibold text-emeraldBrand-600">{item.quality_grade}</div>
                  <div className="text-[11px] text-[#5E7269]">Confidence: {Math.round(item.confidence_score * 100)}%</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
