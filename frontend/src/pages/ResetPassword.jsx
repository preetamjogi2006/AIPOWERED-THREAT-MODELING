import React, { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Shield, Eye, EyeOff, Loader, KeyRound, ArrowLeft } from 'lucide-react'
import api from '../services/api.js'
import { PasswordChecklist } from './Login.jsx'

export default function ResetPassword() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token') || ''

  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setSuccess('')

    if (!token) {
      setError('Missing or invalid password reset token.')
      return
    }
    if (password !== confirm) {
      setError('Passwords do not match.')
      return
    }

    setLoading(true)
    try {
      const res = await api.post('/auth/reset-password', {
        token,
        new_password: password,
      })
      setSuccess(res.data.message)
    } catch (err) {
      setError(err.response?.data?.detail || 'Password reset failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-navy-900 text-txt-primary flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-7">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-cyber-cyan/10 border border-cyber-cyan/40 mb-4">
            <Shield size={34} className="text-cyber-cyan" />
          </div>
          <h1 className="text-2xl font-bold text-cyber-heading">SecuraEmbed</h1>
          <p className="text-txt-secondary text-sm mt-1">Reset Your Password</p>
        </div>

        <div className="card">
          <Link to="/login" className="inline-flex items-center gap-1.5 text-xs text-txt-secondary hover:text-cyber-cyan mb-4">
            <ArrowLeft size={14} />Back to Login
          </Link>

          <h2 className="text-lg font-bold text-cyber-heading mb-4 flex items-center gap-2">
            <KeyRound size={18} className="text-cyber-cyan" />Set New Password
          </h2>

          {error && <div className="error-box mb-4">{error}</div>}
          {success && (
            <div className="bg-emerald-950/60 border border-emerald-700 text-emerald-300 text-sm px-4 py-3 rounded-lg mb-4">
              {success}{' '}
              <Link to="/login" className="underline font-semibold text-cyber-cyan">Go to Login</Link>
            </div>
          )}

          {!success && (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="label">New Password</label>
                <div className="relative">
                  <input
                    className="input pr-10"
                    type={showPass ? 'text' : 'password'}
                    placeholder="Enter new strong password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPass(!showPass)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-txt-secondary hover:text-cyber-cyan"
                  >
                    {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
                <PasswordChecklist password={password} />
              </div>

              <div>
                <label className="label">Confirm New Password</label>
                <input
                  className="input"
                  type="password"
                  placeholder="Confirm new password"
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                  required
                />
              </div>

              <button type="submit" disabled={loading} className="btn-primary w-full flex items-center justify-center gap-2">
                {loading ? <Loader size={16} className="animate-spin" /> : <KeyRound size={16} />}
                {loading ? 'Resetting...' : 'Reset Password'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
