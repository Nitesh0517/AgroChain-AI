import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { motion } from 'framer-motion'
import { ArrowRight, Sprout, TrendingUp, Truck, Sparkles, ShieldCheck, UserCheck, Shield } from 'lucide-react'
import AgroLogo from '../../components/Logo'
import { ErrorBanner } from '../../components/UIHelpers'
import { useAuth } from '../../contexts/AuthContext'
import { extractErrorMessage } from '../../services/api'

const schema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
})

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [quickLoading, setQuickLoading] = useState('')

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schema),
    defaultValues: { email: '', password: '' },
  })

  const onSubmit = async (values) => {
    setError('')
    setSubmitting(true)
    try {
      await login(values.email, values.password)
      navigate('/dashboard')
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not connect to server. Please check backend is running.'))
    } finally {
      setSubmitting(false)
    }
  }

  const handleInstantLogin = async (role, email, password) => {
    setError('')
    setQuickLoading(role)
    try {
      await login(email, password)
      navigate('/dashboard')
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not connect to server. Please check backend is running.'))
    } finally {
      setQuickLoading('')
    }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-12 bg-cream-100">
      {/* Left brand panel */}
      <div className="hidden lg:flex lg:col-span-6 flex-col justify-between bg-forest-900 p-12 text-white relative overflow-hidden">
        <div className="absolute -right-24 -top-24 h-80 w-80 rounded-full bg-emeraldBrand-500/15 blur-3xl" />
        <div className="absolute -left-20 bottom-10 h-72 w-72 rounded-full bg-gold-500/10 blur-3xl" />

        <div className="relative z-10">
          <AgroLogo dark />
        </div>

        <div className="relative z-10 max-w-lg space-y-6">
          <span className="inline-flex items-center gap-2 rounded-full border border-emeraldBrand-400/30 bg-emeraldBrand-500/10 px-3 py-1 text-xs font-semibold text-emeraldBrand-400">
            <Sparkles className="h-3.5 w-3.5" />
            Adaptics – Open Innovation Hackathon 2026
          </span>
          <h1 className="text-4xl font-extrabold tracking-tight leading-[1.12]">
            From Farm to Market,{' '}
            <span className="text-emeraldBrand-400">Powered by Intelligence.</span>
          </h1>
          <p className="text-sm leading-relaxed text-emerald-100/80">
            Market intelligence, ML price forecasting, visual crop quality checks, spoilage risk
            scoring, smart logistics, and a multilingual Gemini assistant — all in one platform.
          </p>

          <div className="grid grid-cols-2 gap-3 pt-2">
            {[
              { icon: TrendingUp, title: 'ML Price Forecasts', sub: 'MAE / RMSE / R² evaluated' },
              { icon: Sprout, title: 'Post-Harvest Risk', sub: 'Explainable physiology scoring' },
              { icon: Truck, title: 'Smart Logistics', sub: 'Distance & freight matching' },
              { icon: ShieldCheck, title: 'Honest Data Labels', sub: 'LIVE / CACHED / DEMO tags' },
            ].map((item) => (
              <div key={item.title} className="rounded-xl bg-white/5 border border-white/10 p-3.5">
                <item.icon className="h-4 w-4 text-gold-400 mb-2" />
                <div className="text-xs font-bold text-white">{item.title}</div>
                <div className="text-[11px] text-emerald-100/65 mt-0.5">{item.sub}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 text-xs text-emerald-100/60">
          Built by Nitesh Kumar Barnwal · Domain: Agricultural Supply Chain Management
        </div>
      </div>

      {/* Right simplified login card */}
      <div className="lg:col-span-6 flex items-center justify-center p-5 sm:p-10">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="w-full max-w-md space-y-5"
        >
          <div className="lg:hidden flex justify-center">
            <AgroLogo />
          </div>

          <div className="agro-card p-6 sm:p-8 space-y-5">
            <div className="text-center">
              <h2 className="text-2xl font-extrabold tracking-tight text-forest-900">Sign In</h2>
              <p className="mt-1 text-sm text-[#586D63]">One-click demo access or sign in with email.</p>
            </div>

            <ErrorBanner message={error} />

            {/* 1-Click Simple Demo Login */}
            <div className="space-y-2.5">
              <button
                type="button"
                disabled={Boolean(quickLoading) || submitting}
                onClick={() => handleInstantLogin('farmer', 'farmer@agrochain.ai', 'AgroUser@2026')}
                className="agro-btn-emerald w-full py-3 text-sm"
              >
                <UserCheck className="h-4 w-4" />
                {quickLoading === 'farmer' ? 'Signing in...' : 'Continue as Demo Farmer'}
              </button>
              <button
                type="button"
                disabled={Boolean(quickLoading) || submitting}
                onClick={() => handleInstantLogin('admin', 'admin@agrochain.ai', 'AgroAdmin@2026')}
                className="agro-btn-secondary w-full py-2.5 text-xs"
              >
                <Shield className="h-3.5 w-3.5 text-forest-700" />
                {quickLoading === 'admin' ? 'Signing in...' : 'Continue as Demo Admin'}
              </button>
            </div>

            <div className="relative flex items-center py-1">
              <div className="flex-grow border-t border-[#E4E9E0]" />
              <span className="mx-3 text-[11px] font-semibold uppercase tracking-wider text-[#7A8A82]">
                or email
              </span>
              <div className="flex-grow border-t border-[#E4E9E0]" />
            </div>

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5">
              <div>
                <label className="agro-label">Email</label>
                <input
                  type="email"
                  {...register('email')}
                  placeholder="name@example.com"
                  className="agro-input"
                />
                {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
              </div>

              <div>
                <label className="agro-label">Password</label>
                <input
                  type="password"
                  {...register('password')}
                  placeholder="••••••••"
                  className="agro-input"
                />
                {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
              </div>

              <button type="submit" disabled={submitting || Boolean(quickLoading)} className="agro-btn-primary w-full py-2.5">
                {submitting ? 'Signing in...' : 'Sign In'}
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>

            <p className="text-center text-sm text-[#586D63]">
              New here?{' '}
              <Link to="/register" className="font-semibold text-emeraldBrand-600 hover:underline">
                Create account
              </Link>
            </p>
          </div>
        </motion.div>
      </div>
    </div>
  )
}
