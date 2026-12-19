import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { ArrowRight, ChevronDown, ChevronUp } from 'lucide-react'
import AgroLogo from '../../components/Logo'
import { ErrorBanner } from '../../components/UIHelpers'
import { useAuth } from '../../contexts/AuthContext'
import { extractErrorMessage } from '../../services/api'

const schema = z.object({
  full_name: z.string().min(2, 'Enter your name'),
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(6, 'At least 6 characters'),
  mobile_number: z.string().optional(),
  state: z.string().optional(),
  district: z.string().optional(),
  village: z.string().optional(),
  preferred_language: z.enum(['en', 'hi', 'bn']).optional(),
  farm_size_acres: z.coerce.number().positive().optional(),
  primary_crops_text: z.string().optional(),
})

export default function RegisterPage() {
  const { register: registerAccount } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [showMore, setShowMore] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      state: 'West Bengal',
      district: 'Darjeeling',
      preferred_language: 'en',
      farm_size_acres: 2.5,
      primary_crops_text: 'Tomato, Potato',
      mobile_number: '',
      village: '',
    },
  })

  const onSubmit = async (vals) => {
    setError('')
    setSubmitting(true)
    try {
      const crops = (vals.primary_crops_text || 'Tomato')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
      await registerAccount({
        full_name: vals.full_name,
        email: vals.email,
        password: vals.password,
        mobile_number: vals.mobile_number?.trim() || '9000000000',
        state: vals.state?.trim() || 'West Bengal',
        district: vals.district?.trim() || 'Darjeeling',
        village: vals.village?.trim() || '',
        preferred_language: vals.preferred_language || 'en',
        farm_size_acres: vals.farm_size_acres || 2.5,
        primary_crops: crops.length ? crops : ['Tomato'],
      })
      navigate('/dashboard')
    } catch (err) {
      setError(extractErrorMessage(err, 'Registration failed.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-cream-100 flex items-center justify-center p-4 sm:p-8">
      <div className="w-full max-w-md agro-card p-6 sm:p-8 space-y-5">
        <div className="flex flex-col items-center gap-2 text-center">
          <AgroLogo />
          <h1 className="text-2xl font-extrabold tracking-tight text-forest-900 mt-1">Create Account</h1>
          <p className="text-xs text-[#586D63]">Sign up in seconds — add farm details anytime later.</p>
        </div>

        <ErrorBanner message={error} />

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5">
          <div>
            <label className="agro-label">Full Name</label>
            <input {...register('full_name')} placeholder="Ramesh Mondal" className="agro-input" />
            {errors.full_name && <p className="mt-1 text-xs text-red-600">{errors.full_name.message}</p>}
          </div>

          <div>
            <label className="agro-label">Email</label>
            <input type="email" {...register('email')} placeholder="name@example.com" className="agro-input" />
            {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
          </div>

          <div>
            <label className="agro-label">Password</label>
            <input type="password" {...register('password')} placeholder="Min. 6 characters" className="agro-input" />
            {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
          </div>

          <button
            type="button"
            onClick={() => setShowMore((v) => !v)}
            className="w-full flex items-center justify-between rounded-xl border border-[#E0E6DC] bg-cream-50 px-3.5 py-2 text-xs font-semibold text-forest-800 hover:bg-cream-100 transition"
          >
            <span>Add farm & location details (optional)</span>
            {showMore ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>

          {showMore && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
              <div>
                <label className="agro-label">Mobile</label>
                <input {...register('mobile_number')} placeholder="9832012345" className="agro-input" />
              </div>
              <div>
                <label className="agro-label">Language</label>
                <select {...register('preferred_language')} className="agro-input">
                  <option value="en">English</option>
                  <option value="hi">Hindi (हिन्दी)</option>
                  <option value="bn">Bengali (বাংলা)</option>
                </select>
              </div>
              <div>
                <label className="agro-label">State</label>
                <select {...register('state')} className="agro-input">
                  {['West Bengal', 'Jharkhand', 'Bihar', 'Maharashtra', 'Delhi', 'Karnataka', 'Punjab', 'Uttar Pradesh'].map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="agro-label">District</label>
                <input {...register('district')} placeholder="Darjeeling" className="agro-input" />
              </div>
              <div>
                <label className="agro-label">Farm Size (Acres)</label>
                <input type="number" step="0.1" {...register('farm_size_acres')} className="agro-input" />
              </div>
              <div>
                <label className="agro-label">Primary Crops</label>
                <input {...register('primary_crops_text')} placeholder="Tomato, Potato" className="agro-input" />
              </div>
            </div>
          )}

          <button type="submit" disabled={submitting} className="agro-btn-emerald w-full py-3 mt-1">
            {submitting ? 'Creating Account...' : 'Sign Up'}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>

        <p className="text-center text-sm text-[#586D63]">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-emeraldBrand-600 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  )
}
