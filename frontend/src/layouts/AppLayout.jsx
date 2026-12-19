import React, { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { motion, AnimatePresence } from 'framer-motion'
import {
  LayoutDashboard,
  Store,
  TrendingUp,
  ScanLine,
  ThermometerSnowflake,
  Truck,
  MessageSquareText,
  Sprout,
  BarChart3,
  Settings,
  ShieldCheck,
  Search,
  Bell,
  LogOut,
  Menu,
  X,
  Globe,
  CheckCheck,
} from 'lucide-react'
import AgroLogo from '../components/Logo'
import SourceBadge from '../components/SourceBadge'
import { useAuth } from '../contexts/AuthContext'
import { useLanguage } from '../contexts/LanguageContext'
import api from '../services/api'

const QUICK_SEARCH_ROUTES = [
  { keywords: ['overview', 'dashboard', 'home', 'engine'], label: 'Overview & Decision Engine', to: '/dashboard' },
  { keywords: ['market', 'mandi', 'price', 'tomato', 'potato', 'onion', 'mango', 'rice'], label: 'Market Intelligence', to: '/markets' },
  { keywords: ['predict', 'forecast', 'ml', 'trend'], label: 'AI Price Prediction', to: '/predictions' },
  { keywords: ['quality', 'image', 'photo', 'scan', 'grade'], label: 'Crop Quality Check', to: '/quality' },
  { keywords: ['spoilage', 'rot', 'storage', 'temp', 'humidity'], label: 'Spoilage Risk Engine', to: '/spoilage' },
  { keywords: ['logistics', 'truck', 'transport', 'map', 'route', 'booking'], label: 'Smart Logistics', to: '/logistics' },
  { keywords: ['assistant', 'chat', 'gemini', 'ai', 'hindi', 'bengali'], label: 'Multilingual AI Assistant', to: '/assistant' },
  { keywords: ['farm', 'crop', 'plot', 'inventory'], label: 'My Farm & Crops', to: '/farm' },
  { keywords: ['analytics', 'report', 'csv', 'export'], label: 'Analytics & Reports', to: '/analytics' },
  { keywords: ['setting', 'profile', 'language'], label: 'Settings & Profile', to: '/settings' },
]

export default function AppLayout() {
  const { user, logout } = useAuth()
  const { language, setLanguage, t } = useLanguage()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const queryClient = useQueryClient()

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  const [mobileOpen, setMobileOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [searchFocused, setSearchFocused] = useState(false)

  const navItems = [
    { to: '/dashboard', icon: LayoutDashboard, label: t('overview') },
    { to: '/markets', icon: Store, label: t('market') },
    { to: '/predictions', icon: TrendingUp, label: t('prediction') },
    { to: '/quality', icon: ScanLine, label: t('quality') },
    { to: '/spoilage', icon: ThermometerSnowflake, label: t('spoilage') },
    { to: '/logistics', icon: Truck, label: t('logistics') },
    { to: '/assistant', icon: MessageSquareText, label: t('assistant') },
    { to: '/farm', icon: Sprout, label: t('myFarm') },
    { to: '/analytics', icon: BarChart3, label: t('analytics') },
    { to: '/settings', icon: Settings, label: t('settings') },
  ]
  if (user?.role === 'admin') {
    navItems.push({ to: '/admin', icon: ShieldCheck, label: t('admin') })
  }

  const { data: notifData } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => (await api.get('/api/notifications')).data,
    refetchInterval: 45000,
    enabled: Boolean(user),
  })

  const unreadCount = notifData?.unread_count || 0
  const notifications = notifData?.notifications || []

  const handleMarkRead = async (id) => {
    await api.patch(`/api/notifications/${id}/read`)
    queryClient.invalidateQueries({ queryKey: ['notifications'] })
  }

  const handleMarkAllRead = async () => {
    await api.post('/api/notifications/read-all')
    queryClient.invalidateQueries({ queryKey: ['notifications'] })
  }

  const searchMatches = searchTerm.trim()
    ? QUICK_SEARCH_ROUTES.filter(
        (r) =>
          r.label.toLowerCase().includes(searchTerm.toLowerCase()) ||
          r.keywords.some((k) => k.includes(searchTerm.toLowerCase()))
      )
    : []

  const handleSearchSelect = (to) => {
    const q = searchTerm.trim()
    setSearchTerm('')
    setSearchFocused(false)
    if (to === '/markets' && q && ['tomato', 'potato', 'onion', 'mango', 'rice', 'wheat', 'apple', 'banana'].includes(q.toLowerCase())) {
      navigate(`/markets?crop=${encodeURIComponent(q)}`)
    } else {
      navigate(to)
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const renderSidebarContent = () => (
    <div className="flex h-full flex-col bg-forest-900 text-white">
      <div className="flex h-16 items-center justify-between px-5 border-b border-white/10">
        <AgroLogo dark />
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden rounded-lg p-1.5 text-emerald-100/70 hover:bg-white/10"
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-[13.5px] font-medium transition-all ${
                  isActive
                    ? 'bg-emeraldBrand-500/20 text-white ring-1 ring-emeraldBrand-400/35 shadow-sm'
                    : 'text-emerald-50/75 hover:bg-white/10 hover:text-white'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    className={`h-[18px] w-[18px] shrink-0 transition ${
                      isActive ? 'text-emeraldBrand-400' : 'text-emerald-200/60 group-hover:text-emeraldBrand-400'
                    }`}
                  />
                  <span className="truncate">{item.label}</span>
                  {isActive && (
                    <span className="ml-auto h-1.5 w-1.5 rounded-full bg-gold-400" />
                  )}
                </>
              )}
            </NavLink>
          )
        })}
      </div>

      <div className="p-3.5 border-t border-white/10">
        <div className="rounded-xl bg-forest-800/90 border border-white/10 p-3">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-gold-400">
              Platform Mode
            </span>
            <span className="h-2 w-2 rounded-full bg-amber-400" />
          </div>
          <p className="text-[11px] leading-relaxed text-emerald-100/75">
            Interactive Demo Mode active. Market records are labeled clearly for transparency.
          </p>
        </div>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen flex bg-cream-100">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 z-30 shadow-xl">
        {renderSidebarContent()}
      </aside>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
              className="fixed inset-0 bg-forest-950/60 backdrop-blur-sm z-40 lg:hidden"
            />
            <motion.aside
              initial={{ x: -272 }}
              animate={{ x: 0 }}
              exit={{ x: -272 }}
              transition={{ type: 'spring', stiffness: 320, damping: 32 }}
              className="fixed inset-y-0 left-0 w-64 z-50 lg:hidden shadow-2xl"
            >
              {renderSidebarContent()}
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col lg:pl-64 min-w-0">
        {/* Topbar */}
        <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-[#E4E9E0] bg-white/90 backdrop-blur-md px-4 sm:px-6">
          <button
            onClick={() => setMobileOpen(true)}
            className="lg:hidden rounded-xl border border-[#DCE3D8] p-2 text-forest-800 hover:bg-cream-100"
            aria-label="Open sidebar"
          >
            <Menu className="h-5 w-5" />
          </button>

          {/* Search Bar */}
          <div className="relative flex-1 max-w-md">
            <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-[#6B7E75]" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              onFocus={() => setSearchFocused(true)}
              onBlur={() => setTimeout(() => setSearchFocused(false), 180)}
              placeholder={t('searchPlaceholder')}
              className="w-full rounded-xl border border-[#E0E6DC] bg-cream-50 pl-9 pr-3 py-2 text-sm text-[#11211B] placeholder:text-[#7A8A82] focus:border-emeraldBrand-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emeraldBrand-500/15 transition"
            />
            {searchFocused && searchMatches.length > 0 && (
              <div className="absolute left-0 right-0 mt-1.5 rounded-xl border border-[#E0E6DC] bg-white shadow-xl py-1.5 z-50">
                {searchMatches.map((m) => (
                  <button
                    key={m.to}
                    type="button"
                    onMouseDown={() => handleSearchSelect(m.to)}
                    className="flex w-full items-center justify-between px-3.5 py-2 text-left text-sm text-forest-900 hover:bg-cream-100"
                  >
                    <span className="font-medium">{m.label}</span>
                    <span className="text-[11px] text-[#6B7E75]">Jump →</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="ml-auto flex items-center gap-2 sm:gap-3">
            <SourceBadge source="DEMO DATA" className="hidden xl:inline-flex" />

            {/* Language selector */}
            <div className="flex items-center gap-1 rounded-xl border border-[#E0E6DC] bg-cream-50 px-2 py-1.5">
              <Globe className="h-3.5 w-3.5 text-forest-700" />
              <select
                aria-label="Language selector"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="bg-transparent text-xs font-semibold text-forest-900 focus:outline-none cursor-pointer"
              >
                <option value="en">EN</option>
                <option value="hi">हिन्दी</option>
                <option value="bn">বাংলা</option>
              </select>
            </div>

            {/* Notification Bell */}
            <div className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative rounded-xl border border-[#E0E6DC] bg-white p-2 text-forest-800 hover:bg-cream-100 transition"
                aria-label="Notifications"
              >
                <Bell className="h-[18px] w-[18px]" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-gold-500 px-1 text-[10px] font-bold text-white shadow">
                    {unreadCount}
                  </span>
                )}
              </button>

              <AnimatePresence>
                {notifOpen && (
                  <motion.div
                    initial={{ opacity: 0, y: 8, scale: 0.98 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 8, scale: 0.98 }}
                    className="absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl border border-[#E0E6DC] bg-white shadow-2xl overflow-hidden z-50"
                  >
                    <div className="flex items-center justify-between px-4 py-3 border-b border-[#EDF1EA] bg-cream-50">
                      <span className="text-sm font-bold text-forest-900">Notifications</span>
                      {unreadCount > 0 && (
                        <button
                          onClick={handleMarkAllRead}
                          className="inline-flex items-center gap-1 text-[11px] font-semibold text-emeraldBrand-600 hover:text-emeraldBrand-500"
                        >
                          <CheckCheck className="h-3.5 w-3.5" />
                          Mark all read
                        </button>
                      )}
                    </div>
                    <div className="max-h-80 overflow-y-auto divide-y divide-[#F0F3ED]">
                      {notifications.length === 0 ? (
                        <p className="p-6 text-center text-xs text-[#6B7E75]">No notifications yet.</p>
                      ) : (
                        notifications.slice(0, 8).map((n) => (
                          <button
                            key={n.id}
                            onClick={() => !n.is_read && handleMarkRead(n.id)}
                            className={`w-full text-left px-4 py-3 hover:bg-cream-50 transition ${
                              !n.is_read ? 'bg-emerald-50/40' : ''
                            }`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <p className="text-xs font-semibold text-forest-900">{n.title}</p>
                              {!n.is_read && <span className="h-2 w-2 rounded-full bg-emeraldBrand-500 shrink-0 mt-1" />}
                            </div>
                            <p className="mt-1 text-[11.5px] leading-relaxed text-[#556A61]">{n.message}</p>
                          </button>
                        ))
                      )}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* User Profile + Logout */}
            <div className="flex items-center gap-2.5 pl-1 border-l border-[#E4E9E0]">
              <button
                onClick={() => navigate('/settings')}
                className="flex items-center gap-2 rounded-xl hover:bg-cream-100 p-1 pr-2 transition"
              >
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-forest-800 text-xs font-bold text-gold-400">
                  {(user?.full_name || 'F').charAt(0).toUpperCase()}
                </div>
                <div className="hidden md:block text-left leading-tight">
                  <div className="text-xs font-bold text-forest-900 max-w-[120px] truncate">{user?.full_name}</div>
                  <div className="text-[10.5px] text-[#64786F] capitalize">{user?.role}</div>
                </div>
              </button>
              <button
                onClick={handleLogout}
                title={t('logout')}
                className="rounded-xl p-2 text-[#5A6D64] hover:bg-red-50 hover:text-red-700 transition"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        </header>

        {/* Page Outlet */}
        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
