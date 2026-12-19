import React, { createContext, useContext, useEffect, useState } from 'react'
import api from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('agrochain_user')
      return saved ? JSON.parse(saved) : null
    } catch {
      return null
    }
  })
  const [token, setToken] = useState(() => localStorage.getItem('agrochain_token'))
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('agrochain_token')))

  useEffect(() => {
    const handleUnauth = () => {
      setToken(null)
      setUser(null)
    }
    window.addEventListener('agrochain:unauthorized', handleUnauth)
    return () => window.removeEventListener('agrochain:unauthorized', handleUnauth)
  }, [])

  useEffect(() => {
    if (!token) {
      setLoading(false)
      return
    }
    let mounted = true
    api
      .get('/api/auth/me')
      .then((res) => {
        if (mounted) {
          setUser(res.data)
          localStorage.setItem('agrochain_user', JSON.stringify(res.data))
        }
      })
      .catch(() => {
        if (mounted) {
          setToken(null)
          setUser(null)
          localStorage.removeItem('agrochain_token')
          localStorage.removeItem('agrochain_user')
        }
      })
      .finally(() => {
        if (mounted) setLoading(false)
      })
    return () => {
      mounted = false
    }
  }, [token])

  const login = async (email, password) => {
    const res = await api.post('/api/auth/login', { email, password })
    localStorage.setItem('agrochain_token', res.data.access_token)
    localStorage.setItem('agrochain_user', JSON.stringify(res.data.user))
    setToken(res.data.access_token)
    setUser(res.data.user)
    return res.data.user
  }

  const register = async (payload) => {
    const res = await api.post('/api/auth/register', payload)
    localStorage.setItem('agrochain_token', res.data.access_token)
    localStorage.setItem('agrochain_user', JSON.stringify(res.data.user))
    setToken(res.data.access_token)
    setUser(res.data.user)
    return res.data.user
  }

  const logout = () => {
    localStorage.removeItem('agrochain_token')
    localStorage.removeItem('agrochain_user')
    setToken(null)
    setUser(null)
  }

  const refreshUser = async () => {
    const res = await api.get('/api/auth/me')
    setUser(res.data)
    localStorage.setItem('agrochain_user', JSON.stringify(res.data))
    return res.data
  }

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
