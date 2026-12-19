import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { ShieldCheck, Database } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import { LoadingState, ErrorBanner } from '../../components/UIHelpers'

export default function AdminPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['admin-overview'],
    queryFn: async () => (await api.get('/api/admin/overview')).data,
  })

  if (isLoading) return <LoadingState message="Loading admin data overview..." />
  if (error) return <ErrorBanner message={extractErrorMessage(error, 'Admin access required.')} />

  const entries = Object.entries(data?.counts || {})

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
          <ShieldCheck className="h-6 w-6 text-emeraldBrand-600" />
          Admin & Data Management
        </h1>
        <p className="text-sm text-[#586D63] mt-1">Database record counts and registered user accounts.</p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {entries.map(([key, val]) => (
          <div key={key} className="agro-card p-4">
            <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-[#5E7269]">
              <Database className="h-3.5 w-3.5 text-emeraldBrand-600" />
              {key.replace(/_/g, ' ')}
            </div>
            <div className="text-2xl font-extrabold tabular-nums text-forest-900 mt-1">{val}</div>
          </div>
        ))}
      </div>

      <div className="agro-card p-6 space-y-3">
        <h2 className="text-base font-extrabold text-forest-900">Registered Users</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#E4E9E0] text-left text-[11px] font-bold uppercase tracking-wider text-[#5A6D64]">
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 px-3">Email</th>
                <th className="py-2 px-3">Role</th>
                <th className="py-2 pl-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EEF2EB]">
              {(data?.users || []).map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 pr-3 font-semibold">{u.full_name}</td>
                  <td className="py-2.5 px-3 font-mono text-xs">{u.email}</td>
                  <td className="py-2.5 px-3 capitalize">{u.role}</td>
                  <td className="py-2.5 pl-3">
                    <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                      {u.is_active ? 'Active' : 'Inactive'}
                    </span>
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
