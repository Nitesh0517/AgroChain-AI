import React, { useState, useEffect } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Settings, CheckCircle2, Save } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import { ErrorBanner } from '../../components/UIHelpers'
import { useAuth } from '../../contexts/AuthContext'
import { useLanguage } from '../../contexts/LanguageContext'

export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const { setLanguage } = useLanguage()
  const [savedMsg, setSavedMsg] = useState('')

  const [form, setForm] = useState({
    full_name: '',
    mobile_number: '',
    state: '',
    district: '',
    village: '',
    preferred_language: 'en',
    farm_size_acres: 2.0,
    primary_crops_text: '',
  })

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name || '',
        mobile_number: user.mobile_number || '',
        state: user.profile?.state || 'West Bengal',
        district: user.profile?.district || '',
        village: user.profile?.village || '',
        preferred_language: user.profile?.preferred_language || 'en',
        farm_size_acres: user.profile?.farm_size_acres || 2.0,
        primary_crops_text: (user.profile?.primary_crops || []).join(', '),
      })
    }
  }, [user])

  const updateMutation = useMutation({
    mutationFn: async (payload) => (await api.put('/api/farmer/profile', payload)).data,
    onSuccess: async (data) => {
      await refreshUser()
      if (data?.profile?.preferred_language) {
        setLanguage(data.profile.preferred_language)
      }
      setSavedMsg('Profile updated successfully.')
      setTimeout(() => setSavedMsg(''), 4000)
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    updateMutation.mutate({
      full_name: form.full_name,
      mobile_number: form.mobile_number,
      state: form.state,
      district: form.district,
      village: form.village,
      preferred_language: form.preferred_language,
      farm_size_acres: Number(form.farm_size_acres) || 1.0,
      primary_crops: form.primary_crops_text.split(',').map((s) => s.trim()).filter(Boolean),
    })
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
          <Settings className="h-6 w-6 text-emeraldBrand-600" />
          Profile & Settings
        </h1>
        <p className="text-sm text-[#586D63] mt-1">Manage your farmer profile, location coordinates, and default language.</p>
      </div>

      {savedMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          {savedMsg}
        </div>
      )}

      <form onSubmit={handleSubmit} className="agro-card p-6 sm:p-8 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="agro-label">Full Name</label>
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="agro-input" />
          </div>
          <div>
            <label className="agro-label">Mobile Number</label>
            <input required value={form.mobile_number} onChange={(e) => setForm({ ...form, mobile_number: e.target.value })} className="agro-input" />
          </div>
          <div>
            <label className="agro-label">Email (Read Only)</label>
            <input disabled value={user?.email || ''} className="agro-input bg-cream-100 text-[#64786F]" />
          </div>
          <div>
            <label className="agro-label">Preferred Language</label>
            <select value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value })} className="agro-input">
              <option value="en">English</option>
              <option value="hi">Hindi (हिन्दी)</option>
              <option value="bn">Bengali (বাংলা)</option>
            </select>
          </div>
          <div>
            <label className="agro-label">State</label>
            <input required value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} className="agro-input" />
          </div>
          <div>
            <label className="agro-label">District</label>
            <input required value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="agro-input" />
          </div>
          <div>
            <label className="agro-label">Village / Town</label>
            <input value={form.village} onChange={(e) => setForm({ ...form, village: e.target.value })} className="agro-input" />
          </div>
          <div>
            <label className="agro-label">Total Farm Size (Acres)</label>
            <input type="number" step="0.1" min="0.1" value={form.farm_size_acres} onChange={(e) => setForm({ ...form, farm_size_acres: e.target.value })} className="agro-input" />
          </div>
          <div className="sm:col-span-2">
            <label className="agro-label">Primary Crops (comma separated)</label>
            <input value={form.primary_crops_text} onChange={(e) => setForm({ ...form, primary_crops_text: e.target.value })} className="agro-input" />
          </div>
        </div>

        {updateMutation.isError && <ErrorBanner message={extractErrorMessage(updateMutation.error)} />}

        <button type="submit" disabled={updateMutation.isPending} className="agro-btn-primary">
          <Save className="h-4 w-4" />
          {updateMutation.isPending ? 'Saving...' : 'Save Changes'}
        </button>
      </form>
    </div>
  )
}
