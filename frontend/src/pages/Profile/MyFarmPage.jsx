import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Sprout, Plus, Trash2, MapPin } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import { ErrorBanner } from '../../components/UIHelpers'

export default function MyFarmPage() {
  const queryClient = useQueryClient()
  const [showFarmForm, setShowFarmForm] = useState(false)
  const [showCropForm, setShowCropForm] = useState(false)

  const [farmForm, setFarmForm] = useState({ name: '', state: 'West Bengal', district: 'Darjeeling', village: '', size_acres: 2.0, soil_type: 'Alluvial Loam', irrigation_type: 'Drip Irrigation' })
  const [cropForm, setCropForm] = useState({ crop_name: 'Tomato', variety: 'Hybrid Desi', category: 'Vegetables', quantity_quintals: 15, status: 'Growing', storage_condition: 'Ventilated Crates', farm_id: '' })

  const { data: farms } = useQuery({ queryKey: ['farms'], queryFn: async () => (await api.get('/api/farmer/farms')).data })
  const { data: crops } = useQuery({ queryKey: ['crops'], queryFn: async () => (await api.get('/api/farmer/crops')).data })

  const addFarm = useMutation({
    mutationFn: async (p) => (await api.post('/api/farmer/farms', p)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['farms'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      setShowFarmForm(false)
      setFarmForm({ name: '', state: 'West Bengal', district: 'Darjeeling', village: '', size_acres: 2.0, soil_type: 'Alluvial Loam', irrigation_type: 'Drip Irrigation' })
    },
  })

  const addCrop = useMutation({
    mutationFn: async (p) => (await api.post('/api/farmer/crops', p)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['crops'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      setShowCropForm(false)
    },
  })

  const deleteCrop = useMutation({
    mutationFn: async (id) => api.delete(`/api/farmer/crops/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['crops'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
            <Sprout className="h-6 w-6 text-emeraldBrand-600" />
            My Farm & Crop Inventory
          </h1>
          <p className="text-sm text-[#586D63] mt-1">Manage farm plots, harvest quantities, and storage conditions.</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowFarmForm((v) => !v)} className="agro-btn-secondary text-xs">
            <Plus className="h-4 w-4" /> Add Farm Plot
          </button>
          <button onClick={() => setShowCropForm((v) => !v)} className="agro-btn-primary text-xs">
            <Plus className="h-4 w-4" /> Add Crop Lot
          </button>
        </div>
      </div>

      {showFarmForm && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            addFarm.mutate({ ...farmForm, size_acres: Number(farmForm.size_acres) })
          }}
          className="agro-card p-6 grid grid-cols-1 sm:grid-cols-3 gap-4"
        >
          <div className="sm:col-span-3 text-sm font-bold text-forest-900">Register New Farm Plot</div>
          <input required placeholder="Plot Name (e.g. Riverbed South)" value={farmForm.name} onChange={(e) => setFarmForm({ ...farmForm, name: e.target.value })} className="agro-input" />
          <input required placeholder="State" value={farmForm.state} onChange={(e) => setFarmForm({ ...farmForm, state: e.target.value })} className="agro-input" />
          <input required placeholder="District" value={farmForm.district} onChange={(e) => setFarmForm({ ...farmForm, district: e.target.value })} className="agro-input" />
          <input placeholder="Village" value={farmForm.village} onChange={(e) => setFarmForm({ ...farmForm, village: e.target.value })} className="agro-input" />
          <input required type="number" step="0.1" min="0.1" placeholder="Size (Acres)" value={farmForm.size_acres} onChange={(e) => setFarmForm({ ...farmForm, size_acres: e.target.value })} className="agro-input" />
          <input placeholder="Soil Type" value={farmForm.soil_type} onChange={(e) => setFarmForm({ ...farmForm, soil_type: e.target.value })} className="agro-input" />
          {addFarm.isError && <div className="sm:col-span-3"><ErrorBanner message={extractErrorMessage(addFarm.error)} /></div>}
          <div className="sm:col-span-3 flex gap-2 justify-end">
            <button type="button" onClick={() => setShowFarmForm(false)} className="agro-btn-secondary">Cancel</button>
            <button type="submit" disabled={addFarm.isPending} className="agro-btn-emerald">Save Plot</button>
          </div>
        </form>
      )}

      {showCropForm && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            addCrop.mutate({
              ...cropForm,
              quantity_quintals: Number(cropForm.quantity_quintals),
              farm_id: cropForm.farm_id ? Number(cropForm.farm_id) : null,
            })
          }}
          className="agro-card p-6 grid grid-cols-1 sm:grid-cols-3 gap-4"
        >
          <div className="sm:col-span-3 text-sm font-bold text-forest-900">Add Crop Lot</div>
          <select value={cropForm.crop_name} onChange={(e) => setCropForm({ ...cropForm, crop_name: e.target.value })} className="agro-input">
            {['Tomato', 'Potato', 'Onion', 'Mango', 'Banana', 'Apple', 'Rice', 'Wheat'].map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <input placeholder="Variety" value={cropForm.variety} onChange={(e) => setCropForm({ ...cropForm, variety: e.target.value })} className="agro-input" />
          <input required type="number" step="0.5" min="0.5" placeholder="Quantity (qtl)" value={cropForm.quantity_quintals} onChange={(e) => setCropForm({ ...cropForm, quantity_quintals: e.target.value })} className="agro-input" />
          <select value={cropForm.status} onChange={(e) => setCropForm({ ...cropForm, status: e.target.value })} className="agro-input">
            {['Growing', 'Ready for Harvest', 'Harvested', 'In Transit', 'Sold'].map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={cropForm.storage_condition} onChange={(e) => setCropForm({ ...cropForm, storage_condition: e.target.value })} className="agro-input">
            {['Ambient Shed', 'Ventilated Crates', 'Cold Storage', 'Dry Raised Rack', 'Dry Gunny Warehouse'].map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={cropForm.farm_id} onChange={(e) => setCropForm({ ...cropForm, farm_id: e.target.value })} className="agro-input">
            <option value="">Assign Farm Plot (Optional)</option>
            {(farms || []).map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
          </select>
          {addCrop.isError && <div className="sm:col-span-3"><ErrorBanner message={extractErrorMessage(addCrop.error)} /></div>}
          <div className="sm:col-span-3 flex gap-2 justify-end">
            <button type="button" onClick={() => setShowCropForm(false)} className="agro-btn-secondary">Cancel</button>
            <button type="submit" disabled={addCrop.isPending} className="agro-btn-emerald">Save Crop</button>
          </div>
        </form>
      )}

      {/* Farms grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {(farms || []).map((f) => (
          <div key={f.id} className="agro-card p-5 space-y-2">
            <div className="flex items-start justify-between">
              <h3 className="text-base font-extrabold text-forest-900">{f.name}</h3>
              <span className="rounded-full bg-cream-200 px-2.5 py-0.5 text-[11px] font-bold text-forest-800">{f.size_acres} acres</span>
            </div>
            <p className="text-xs text-[#556A61] flex items-center gap-1">
              <MapPin className="h-3.5 w-3.5 text-emeraldBrand-600" />
              {f.village ? `${f.village}, ` : ''}{f.district}, {f.state}
            </p>
            <div className="pt-2 flex flex-wrap gap-2 text-[11px] text-[#5E7269]">
              <span className="rounded-lg bg-cream-50 border border-[#E4E9E0] px-2 py-1">Soil: {f.soil_type}</span>
              <span className="rounded-lg bg-cream-50 border border-[#E4E9E0] px-2 py-1">{f.irrigation_type}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Crops table */}
      <div className="agro-card p-6 space-y-4">
        <h2 className="text-base font-extrabold text-forest-900">Crop Inventory</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#E4E9E0] text-left text-[11px] font-bold uppercase tracking-wider text-[#5A6D64]">
                <th className="py-2.5 pr-3">Crop</th>
                <th className="py-2.5 px-3">Variety</th>
                <th className="py-2.5 px-3">Storage</th>
                <th className="py-2.5 px-3 text-right">Quantity</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 pl-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EEF2EB]">
              {(crops || []).map((c) => (
                <tr key={c.id}>
                  <td className="py-3 pr-3 font-bold text-forest-900">{c.crop_name}</td>
                  <td className="py-3 px-3 text-xs text-[#556A61]">{c.variety}</td>
                  <td className="py-3 px-3 text-xs text-[#556A61]">{c.storage_condition}</td>
                  <td className="py-3 px-3 text-right tabular-nums font-semibold">{c.quantity_quintals} qtl</td>
                  <td className="py-3 px-3">
                    <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-[10.5px] font-bold text-emerald-700">
                      {c.status}
                    </span>
                  </td>
                  <td className="py-3 pl-3 text-right">
                    <button
                      onClick={() => deleteCrop.mutate(c.id)}
                      className="rounded-lg p-1.5 text-[#7A8A82] hover:bg-red-50 hover:text-red-600 transition"
                      aria-label="Delete crop"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
