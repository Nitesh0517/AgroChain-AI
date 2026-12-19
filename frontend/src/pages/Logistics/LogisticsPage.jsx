import React, { useEffect, useRef, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import L from 'leaflet'
import { Truck, MapPin, Snowflake, Star, Calendar, CheckCircle2, Info, X } from 'lucide-react'
import api, { extractErrorMessage } from '../../services/api'
import SourceBadge from '../../components/SourceBadge'
import { ErrorBanner, formatINR } from '../../components/UIHelpers'

function LogisticsMap({ origin, listings, selectedId }) {
  const mapRef = useRef(null)
  const mapInstance = useRef(null)
  const layerGroup = useRef(null)

  useEffect(() => {
    if (!mapRef.current || mapInstance.current) return
    mapInstance.current = L.map(mapRef.current, {
      center: [origin?.lat || 26.7271, origin?.lng || 88.3953],
      zoom: 7,
      scrollWheelZoom: false,
    })
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(mapInstance.current)
    layerGroup.current = L.layerGroup().addTo(mapInstance.current)

    return () => {
      mapInstance.current?.remove()
      mapInstance.current = null
    }
  }, [])

  useEffect(() => {
    if (!mapInstance.current || !layerGroup.current) return
    layerGroup.current.clearLayers()

    const bounds = []
    if (origin?.lat && origin?.lng) {
      L.circleMarker([origin.lat, origin.lng], {
        radius: 9,
        color: '#0E3B2E',
        fillColor: '#10B981',
        fillOpacity: 1,
        weight: 3,
      })
        .bindPopup('<strong>Your Farm Location</strong>')
        .addTo(layerGroup.current)
      bounds.push([origin.lat, origin.lng])
    }

    ;(listings || []).forEach((lst) => {
      const isSelected = lst.id === selectedId
      L.circleMarker([lst.destination_lat, lst.destination_lng], {
        radius: isSelected ? 8 : 6,
        color: isSelected ? '#C89B3C' : '#0E3B2E',
        fillColor: lst.is_refrigerated ? '#0284C7' : '#C89B3C',
        fillOpacity: 0.9,
        weight: 2,
      })
        .bindPopup(
          `<strong>${lst.destination_market}</strong><br/>${lst.provider_name} · ${lst.vehicle_type}<br/>Est. Freight: ₹${lst.estimated_cost_inr} (~${lst.estimated_distance_km} km)`
        )
        .addTo(layerGroup.current)
      bounds.push([lst.destination_lat, lst.destination_lng])

      if (origin?.lat && origin?.lng) {
        L.polyline(
          [
            [origin.lat, origin.lng],
            [lst.destination_lat, lst.destination_lng],
          ],
          {
            color: isSelected ? '#10B981' : '#64786F',
            weight: isSelected ? 3 : 1.5,
            dashArray: '6 6',
            opacity: isSelected ? 0.95 : 0.45,
          }
        ).addTo(layerGroup.current)
      }
    })

    if (bounds.length >= 2) {
      mapInstance.current.fitBounds(bounds, { padding: [35, 35], maxZoom: 10 })
    }
  }, [origin, listings, selectedId])

  return <div ref={mapRef} className="h-[340px] w-full rounded-2xl overflow-hidden border border-[#DCE3D8]" />
}

export default function LogisticsPage() {
  const queryClient = useQueryClient()
  const [quantity, setQuantity] = useState(15)
  const [destinationFilter, setDestinationFilter] = useState('')
  const [refrigeratedOnly, setRefrigeratedOnly] = useState(false)
  const [selectedListing, setSelectedListing] = useState(null)
  const [bookingModal, setBookingModal] = useState(null)
  const [bookingForm, setBookingForm] = useState({
    crop_name: 'Tomato',
    quantity_quintals: 15,
    pickup_location: 'Matigara Farm',
    pickup_date: new Date(Date.now() + 86400000).toISOString().split('T')[0],
    notes: '',
  })
  const [bookingSuccess, setBookingSuccess] = useState('')

  const { data: listingsData, error } = useQuery({
    queryKey: ['logistics-listings', quantity, destinationFilter, refrigeratedOnly],
    queryFn: async () =>
      (
        await api.get('/api/logistics/listings', {
          params: {
            quantity_quintals: Number(quantity) || 10,
            destination: destinationFilter || undefined,
            refrigerated_only: refrigeratedOnly,
          },
        })
      ).data,
  })

  const { data: bookings } = useQuery({
    queryKey: ['logistics-bookings'],
    queryFn: async () => (await api.get('/api/logistics/bookings')).data,
  })

  const bookingMutation = useMutation({
    mutationFn: async (payload) => (await api.post('/api/logistics/bookings', payload)).data,
    onSuccess: (data) => {
      setBookingModal(null)
      setBookingSuccess(`Booking requested for ${data.crop_name} (${data.quantity_quintals} qtl) via ${data.provider_name}.`)
      queryClient.invalidateQueries({ queryKey: ['logistics-listings'] })
      queryClient.invalidateQueries({ queryKey: ['logistics-bookings'] })
      queryClient.invalidateQueries({ queryKey: ['notifications'] })
      setTimeout(() => setBookingSuccess(''), 6000)
    },
  })

  const cancelMutation = useMutation({
    mutationFn: async (id) => (await api.patch(`/api/logistics/bookings/${id}/status`, { status: 'Cancelled' })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['logistics-listings'] })
      queryClient.invalidateQueries({ queryKey: ['logistics-bookings'] })
    },
  })

  const listings = listingsData?.listings || []

  const openBook = (lst) => {
    setBookingForm((prev) => ({
      ...prev,
      quantity_quintals: Math.min(Number(quantity) || 10, lst.available_capacity_quintals),
    }))
    setBookingModal(lst)
  }

  const submitBooking = (e) => {
    e.preventDefault()
    if (!bookingModal) return
    bookingMutation.mutate({
      listing_id: bookingModal.id,
      crop_name: bookingForm.crop_name,
      quantity_quintals: Number(bookingForm.quantity_quintals),
      pickup_location: bookingForm.pickup_location,
      delivery_destination: bookingModal.destination_market,
      pickup_date: bookingForm.pickup_date,
      notes: bookingForm.notes,
    })
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 flex items-center gap-2.5">
            <Truck className="h-6 w-6 text-emeraldBrand-600" />
            Smart Logistics & Transportation
          </h1>
          <p className="text-sm text-[#586D63] mt-1">
            Match available transport capacity by distance, freight estimate, and cold-chain suitability.
          </p>
        </div>
        <SourceBadge source="DEMO DATA" />
      </div>

      {bookingSuccess && (
        <div className="flex items-center gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
          {bookingSuccess}
        </div>
      )}

      {/* Filters */}
      <div className="agro-card p-5 grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
        <div>
          <label className="agro-label">Crop Load (Quintals)</label>
          <input type="number" min="1" max="200" value={quantity} onChange={(e) => setQuantity(e.target.value)} className="agro-input" />
        </div>
        <div>
          <label className="agro-label">Destination Mandi</label>
          <input
            value={destinationFilter}
            onChange={(e) => setDestinationFilter(e.target.value)}
            placeholder="e.g. Jalpaiguri, Malda, Kolkata"
            className="agro-input"
          />
        </div>
        <label className="flex items-center gap-2.5 rounded-xl border border-[#D8E0D4] bg-cream-50 px-3.5 py-2.5 text-sm font-medium text-forest-900 cursor-pointer">
          <input
            type="checkbox"
            checked={refrigeratedOnly}
            onChange={(e) => setRefrigeratedOnly(e.target.checked)}
            className="h-4 w-4 rounded accent-emeraldBrand-600"
          />
          <Snowflake className="h-4 w-4 text-sky-600" />
          Refrigerated (Cold Chain) Only
        </label>
      </div>

      {/* Interactive Leaflet Map */}
      <div className="agro-card p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-extrabold text-forest-900 flex items-center gap-2">
            <MapPin className="h-4 w-4 text-emeraldBrand-600" />
            Farm-to-Mandi Estimated Corridor Map
          </h2>
          <div className="flex items-center gap-3 text-[11px] text-[#556A61]">
            <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-emeraldBrand-500" /> Farm</span>
            <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-sky-600" /> Cold Chain</span>
            <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-gold-500" /> Standard</span>
          </div>
        </div>
        <LogisticsMap origin={listingsData?.origin} listings={listings} selectedId={selectedListing?.id} />
        <p className="text-[11px] text-[#6E8077] flex items-center gap-1.5">
          <Info className="h-3.5 w-3.5 shrink-0" />
          {listingsData?.route_note || 'Dashed lines represent estimated straight-line corridors, not live vehicle GPS.'}
        </p>
      </div>

      {error && <ErrorBanner message={extractErrorMessage(error)} />}

      {/* Recommended Transport Options */}
      <div className="space-y-3">
        <h2 className="text-base font-extrabold text-forest-900">Matched Transport Listings (Demo Providers)</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {listings.map((lst) => (
            <div
              key={lst.id}
              onClick={() => setSelectedListing(lst)}
              className={`agro-card p-5 space-y-3 cursor-pointer transition ${
                selectedListing?.id === lst.id ? 'border-emeraldBrand-500 ring-2 ring-emeraldBrand-500/15' : 'hover:border-emeraldBrand-500/40'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-sm font-extrabold text-forest-900">{lst.provider_name}</h3>
                    {lst.is_refrigerated && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-sky-50 border border-sky-200 px-2 py-0.5 text-[10px] font-bold text-sky-700">
                        <Snowflake className="h-3 w-3" /> Cold Chain
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-[#5E7269] mt-0.5">
                    {lst.vehicle_type} · <span className="font-mono">{lst.vehicle_number}</span> ·{' '}
                    <span className="inline-flex items-center gap-0.5 text-amber-600 font-semibold">
                      <Star className="h-3 w-3 fill-amber-400 text-amber-400" /> {lst.provider_rating}
                    </span>
                  </div>
                </div>
                <span className="rounded-lg bg-emerald-50 border border-emerald-200 px-2.5 py-1 text-[11px] font-extrabold text-emerald-800">
                  Match {lst.match_score}%
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs bg-cream-50 rounded-xl p-3 border border-[#E7ECE4]">
                <div>
                  <div className="text-[#6B7E75]">Route</div>
                  <div className="font-semibold text-forest-900">{lst.origin_location} → {lst.destination_market}</div>
                </div>
                <div className="text-right">
                  <div className="text-[#6B7E75]">Est. Freight</div>
                  <div className="font-extrabold text-forest-900 tabular-nums">{formatINR(lst.estimated_cost_inr)}</div>
                  <div className="text-[10.5px] text-[#6B7E75]">~{lst.estimated_distance_km} km est.</div>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="text-[#556A61] flex items-center gap-3">
                  <span>Capacity: <strong>{lst.available_capacity_quintals}/{lst.capacity_quintals} qtl</strong></span>
                  <span className="flex items-center gap-1"><Calendar className="h-3 w-3" /> {lst.available_date}</span>
                </div>
                <button
                  type="button"
                  disabled={lst.available_capacity_quintals <= 0}
                  onClick={(e) => {
                    e.stopPropagation()
                    openBook(lst)
                  }}
                  className="agro-btn-primary text-xs py-2 px-3.5"
                >
                  Request Booking
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Bookings Table */}
      <div className="agro-card p-6 space-y-4">
        <h2 className="text-base font-extrabold text-forest-900">Your Transport Bookings</h2>
        {bookings?.length ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#E4E9E0] text-left text-[11px] font-bold uppercase tracking-wider text-[#5A6D64]">
                  <th className="py-2.5 pr-3">Crop / Load</th>
                  <th className="py-2.5 px-3">Carrier / Vehicle</th>
                  <th className="py-2.5 px-3">Destination</th>
                  <th className="py-2.5 px-3">Pickup Date</th>
                  <th className="py-2.5 px-3 text-right">Est. Cost</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 pl-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2EB]">
                {bookings.map((b) => (
                  <tr key={b.id}>
                    <td className="py-3 pr-3 font-semibold">{b.crop_name} ({b.quantity_quintals} qtl)</td>
                    <td className="py-3 px-3 text-xs text-[#556A61]">{b.provider_name}<br />{b.vehicle_number}</td>
                    <td className="py-3 px-3 text-xs">{b.delivery_destination}</td>
                    <td className="py-3 px-3 text-xs tabular-nums">{b.pickup_date}</td>
                    <td className="py-3 px-3 text-right tabular-nums font-bold">{formatINR(b.estimated_cost_inr)}</td>
                    <td className="py-3 px-3">
                      <span className={`rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                        b.status === 'Cancelled' ? 'bg-stone-100 text-stone-600' : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      }`}>
                        {b.status}
                      </span>
                    </td>
                    <td className="py-3 pl-3 text-right">
                      {['Requested', 'Confirmed'].includes(b.status) && (
                        <button
                          onClick={() => cancelMutation.mutate(b.id)}
                          className="text-xs font-semibold text-red-600 hover:underline"
                        >
                          Cancel
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-[#64786F] text-center py-6">No bookings created yet.</p>
        )}
      </div>

      {/* Booking Modal */}
      {bookingModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-forest-950/60 backdrop-blur-sm p-4">
          <div className="w-full max-w-md agro-card p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-extrabold text-forest-900">Request Transport Booking</h3>
              <button onClick={() => setBookingModal(null)} className="rounded-lg p-1 hover:bg-cream-100">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="text-xs text-[#556A61] bg-cream-50 rounded-xl p-3 border border-[#E4E9E0]">
              <strong>{bookingModal.provider_name}</strong> ({bookingModal.vehicle_type} · {bookingModal.vehicle_number})<br />
              Destination: <strong>{bookingModal.destination_market}</strong> · Available: <strong>{bookingModal.available_capacity_quintals} qtl</strong>
            </div>
            <form onSubmit={submitBooking} className="space-y-3">
              <div>
                <label className="agro-label">Crop</label>
                <input required value={bookingForm.crop_name} onChange={(e) => setBookingForm({ ...bookingForm, crop_name: e.target.value })} className="agro-input" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="agro-label">Quantity (qtl)</label>
                  <input required type="number" step="0.5" min="0.5" max={bookingModal.available_capacity_quintals} value={bookingForm.quantity_quintals} onChange={(e) => setBookingForm({ ...bookingForm, quantity_quintals: e.target.value })} className="agro-input" />
                </div>
                <div>
                  <label className="agro-label">Pickup Date</label>
                  <input required type="date" value={bookingForm.pickup_date} onChange={(e) => setBookingForm({ ...bookingForm, pickup_date: e.target.value })} className="agro-input" />
                </div>
              </div>
              <div>
                <label className="agro-label">Pickup Location</label>
                <input required value={bookingForm.pickup_location} onChange={(e) => setBookingForm({ ...bookingForm, pickup_location: e.target.value })} className="agro-input" />
              </div>
              <div>
                <label className="agro-label">Notes (optional)</label>
                <input value={bookingForm.notes} onChange={(e) => setBookingForm({ ...bookingForm, notes: e.target.value })} placeholder="Morning pickup preferred" className="agro-input" />
              </div>
              {bookingMutation.isError && <ErrorBanner message={extractErrorMessage(bookingMutation.error)} />}
              <div className="flex gap-2 pt-2">
                <button type="button" onClick={() => setBookingModal(null)} className="agro-btn-secondary flex-1">Cancel</button>
                <button type="submit" disabled={bookingMutation.isPending} className="agro-btn-emerald flex-1">
                  {bookingMutation.isPending ? 'Submitting...' : 'Confirm Request'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
