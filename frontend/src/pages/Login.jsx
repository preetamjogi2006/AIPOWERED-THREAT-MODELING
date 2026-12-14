import React, { useState, useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import {
  Shield, Eye, EyeOff, Loader, Mail, UserPlus, ArrowLeft, CheckCircle2, XCircle
} from 'lucide-react'
import api from '../services/api.js'

function checkPasswordRules(pw) {
  return {
    length: pw.length >= 8,
    upper: /[A-Z]/.test(pw),
    lower: /[a-z]/.test(pw),
    number: /\d/.test(pw),
    special: /[^A-Za-z0-9]/.test(pw),
  }
}

export function PasswordChecklist({ password }) {
  const rules = checkPasswordRules(password)
  const items = [
    ['length', 'At least 8 characters'],
    ['upper', 'One uppercase letter'],
    ['lower', 'One lowercase letter'],
    ['number', 'One number'],
    ['special', 'One special character'],
  ]
  return (
    <ul className="mt-2 space-y-1 text-xs">
      {items.map(([key, label]) => (
        <li key={key} className={`flex items-center gap-1.5 ${rules[key] ? 'text-emerald-400' : 'text-txt-secondary'}`}>
          {rules[key] ? <CheckCircle2 size={12} /> : <XCircle size={12} className="opacity-50" />}
          <span>{label}</span>
        </li>
      ))}
    </ul>
  )
}

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  // 'login' | 'forgot' | 'signup'
  const [mode, setMode] = useState('login')

  // Login state
  const [form, setForm] = useState({ username: '', password: '' })
  const [rememberMe, setRememberMe] = useState(true)
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  // Forgot password state
  const [forgotEmail, setForgotEmail] = useState('')
  const [forgotLoading, setForgotLoading] = useState(false)
  const [forgotSuccess, setForgotSuccess] = useState('')
  const [forgotError, setForgotError] = useState('')

  // Sign up state
  const [signup, setSignup] = useState({
    full_name: '',
    email: '',
    username: '',
    password: '',
    confirm_password: '',
    role: 'cctv_owner',
    agree_terms: false,
  })
  const [showSignupPass, setShowSignupPass] = useState(false)
  const [showConfirmPass, setShowConfirmPass] = useState(false)
  const [signupLoading, setSignupLoading] = useState(false)
  const [signupError, setSignupError] = useState('')

  useEffect(() => {
    if (searchParams.get('expired') === '1') {
      setNotice('Your session has expired. Please sign in again.')
    }
  }, [searchParams])

  function switchMode(next) {
    setMode(next)
    setError('')
    setNotice('')
    setForgotError('')
    setForgotSuccess('')
    setSignupError('')
  }

  async function handleLogin(e) {
    e.preventDefault()
    setError('')
    setNotice('')
    if (!form.username.trim() || !form.password) {
      setError('Please enter both username/email and password.')
      return
    }
    setLoading(true)
    try {
      const params = new URLSearchParams()
      params.append('username', form.username.trim())
      params.append('password', form.password)
      params.append('remember_me', String(rememberMe))
      const res = await api.post('/auth/token', params, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      })
      login(res.data.user, res.data.access_token, rememberMe)
      navigate('/')
    } catch (err) {
      if (!err.response || err.response.status >= 500) {
        setError('Cannot connect to backend server (http://127.0.0.1:8000). Make sure Python backend and MySQL are running.')
      } else {
        setError(err.response?.data?.detail || 'Invalid username or password.')
      }
    } finally {
      setLoading(false)
    }
  }

  async function handleForgot(e) {
    e.preventDefault()
    setForgotError('')
    setForgotSuccess('')
    const email = forgotEmail.trim()
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setForgotError('Please enter a valid registered email address.')
      return
    }
    setForgotLoading(true)
    try {
      const res = await api.post('/auth/forgot-password', { email })
      let msg = res.data.message
      if (res.data.smtp_configured === false) {
        msg += ' (Note: SMTP email delivery is not configured in backend .env yet.)'
      }
      setForgotSuccess(msg)
    } catch (err) {
      setForgotError(err.response?.data?.detail || 'Unable to process password reset request.')
    } finally {
      setForgotLoading(false)
    }
  }

  async function handleSignup(e) {
    e.preventDefault()
    setSignupError('')

    if (signup.full_name.trim().length < 2) {
      setSignupError('Full name must be at least 2 characters.')
      return
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(signup.email.trim())) {
      setSignupError('Please enter a valid email address.')
      return
    }
    if (signup.username.trim().length < 3 || !/^[A-Za-z0-9_.-]+$/.test(signup.username.trim())) {
      setSignupError('Username must be at least 3 characters (letters, numbers, _, ., -).')
      return
    }
    const rules = checkPasswordRules(signup.password)
    if (!Object.values(rules).every(Boolean)) {
      setSignupError('Password does not meet all security requirements.')
      return
    }
    if (signup.password !== signup.confirm_password) {
      setSignupError('Passwords do not match.')
      return
    }
    if (signup.role === 'central_authority_admin') {
      setSignupError('Self-registration as Central Authority Admin requires administrator approval. Please select CCTV Owner / Security Operator.')
      return
    }
    if (!signup.agree_terms) {
      setSignupError('You must agree to the Terms and Conditions to create an account.')
      return
    }

    setSignupLoading(true)
    try {
      await api.post('/auth/register', {
        full_name: signup.full_name.trim(),
        email: signup.email.trim(),
        username: signup.username.trim(),
        password: signup.password,
        role: signup.role,
      })
      switchMode('login')
      setNotice('Account created successfully. Please sign in with your credentials.')
    } catch (err) {
      setSignupError(err.response?.data?.detail || 'Registration failed. Please check your details.')
    } finally {
      setSignupLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-navy-900 text-txt-primary flex items-center justify-center p-4 relative">
      {/* Subtle cyber grid */}
      <div
        className="fixed inset-0 opacity-[0.06] pointer-events-none"
        style={{
          backgroundImage:
            'linear-gradient(var(--color-cyan-primary) 1px, transparent 1px), linear-gradient(90deg, var(--color-cyan-primary) 1px, transparent 1px)',
          backgroundSize: '40px 40px',
        }}
      />

      <div className="relative w-full max-w-md my-6">
        {/* Header */}
        <div className="text-center mb-7">
          <div className="inline-flex items-center justify-center w-16 h-16 sm:w-20 sm:h-20 rounded-2xl bg-cyber-cyan/10 border border-cyber-cyan/40 shadow-lg mb-4">
            <Shield size={36} className="text-cyber-cyan" />
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-cyber-heading tracking-tight">SecuraEmbed</h1>
          <p className="text-txt-secondary text-sm mt-1">AI-Powered CCTV Security Monitoring</p>
        </div>

        {/* LOGIN VIEW */}
        {mode === 'login' && (
          <div className="card">
            <h2 className="text-lg font-bold text-cyber-heading mb-5">System Access</h2>

            {notice && (
              <div className="bg-cyber-cyan/10 border border-cyber-cyan/40 text-cyber-cyan text-sm px-4 py-3 rounded-lg mb-4">
                {notice}
              </div>
            )}
            {error && <div className="error-box mb-4">{error}</div>}

            <form onSubmit={handleLogin} className="space-y-4" noValidate>
              <div>
                <label className="label" htmlFor="login-username">Username or Email</label>
                <input
                  id="login-username"
                  className="input"
                  type="text"
                  placeholder="Enter username or email"
                  value={form.username}
                  onChange={(e) => setForm({ ...form, username: e.target.value })}
                  required
                  autoComplete="username"
                />
              </div>

              <div>
                <label className="label" htmlFor="login-password">Password</label>
                <div className="relative">
                  <input
                    id="login-password"
                    className="input pr-10"
                    type={showPass ? 'text' : 'password'}
                    placeholder="••••••••••"
                    value={form.password}
                    onChange={(e) => setForm({ ...form, password: e.target.value })}
                    required
                    autoComplete="current-password"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPass(!showPass)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-txt-secondary hover:text-cyber-cyan transition-colors"
                    aria-label={showPass ? 'Hide password' : 'Show password'}
                  >
                    {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between text-xs pt-1">
                <label className="flex items-center gap-2 text-txt-secondary cursor-pointer select-none hover:text-txt-primary">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="rounded border-navy-600 bg-navy-800 accent-cyber-cyan"
                  />
                  <span>Remember me</span>
                </label>
                <button
                  type="button"
                  onClick={() => switchMode('forgot')}
                  className="text-cyber-cyan hover:text-cyber-heading hover:underline font-medium"
                >
                  Forgot Password?
                </button>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="btn-primary w-full flex items-center justify-center gap-2 mt-2"
              >
                {loading ? <Loader size={16} className="animate-spin" /> : <Shield size={16} />}
                {loading ? 'Authenticating...' : 'Secure Login'}
              </button>
            </form>

            <div className="mt-5 pt-4 border-t border-navy-600 text-center text-xs text-txt-secondary">
              Don&apos;t have an account?{' '}
              <button
                type="button"
                onClick={() => switchMode('signup')}
                className="text-cyber-cyan hover:text-cyber-heading font-semibold hover:underline"
              >
                Create Account
              </button>
            </div>
          </div>
        )}

        {/* FORGOT PASSWORD VIEW */}
        {mode === 'forgot' && (
          <div className="card">
            <button
              type="button"
              onClick={() => switchMode('login')}
              className="inline-flex items-center gap-1.5 text-xs text-txt-secondary hover:text-cyber-cyan mb-4 transition-colors"
            >
              <ArrowLeft size={14} />Back to Login
            </button>

            <h2 className="text-lg font-bold text-cyber-heading mb-2 flex items-center gap-2">
              <Mail size={18} className="text-cyber-cyan" />Forgot Password
            </h2>
            <p className="text-txt-secondary text-xs mb-5">
              Enter your registered email address and we will send you a time-limited password reset link.
            </p>

            {forgotError && <div className="error-box mb-4">{forgotError}</div>}
            {forgotSuccess && (
              <div className="bg-emerald-950/60 border border-emerald-700 text-emerald-300 text-sm px-4 py-3 rounded-lg mb-4">
                {forgotSuccess}
              </div>
            )}

            <form onSubmit={handleForgot} className="space-y-4" noValidate>
              <div>
                <label className="label" htmlFor="forgot-email">Registered Email Address</label>
                <input
                  id="forgot-email"
                  className="input"
                  type="email"
                  placeholder="you@example.com"
                  value={forgotEmail}
                  onChange={(e) => setForgotEmail(e.target.value)}
                  required
                  autoComplete="email"
                />
              </div>

              <button
                type="submit"
                disabled={forgotLoading}
                className="btn-primary w-full flex items-center justify-center gap-2"
              >
                {forgotLoading ? <Loader size={16} className="animate-spin" /> : <Mail size={16} />}
                {forgotLoading ? 'Sending Reset Link...' : 'Send Reset Link'}
              </button>
            </form>
          </div>
        )}

        {/* SIGN UP VIEW */}
        {mode === 'signup' && (
          <div className="card">
            <button
              type="button"
              onClick={() => switchMode('login')}
              className="inline-flex items-center gap-1.5 text-xs text-txt-secondary hover:text-cyber-cyan mb-4 transition-colors"
            >
              <ArrowLeft size={14} />Back to Login
            </button>

            <h2 className="text-lg font-bold text-cyber-heading mb-1 flex items-center gap-2">
              <UserPlus size={18} className="text-cyber-cyan" />Create Account
            </h2>
            <p className="text-txt-secondary text-xs mb-5">
              Register as a CCTV Owner / Security Operator
            </p>

            {signupError && <div className="error-box mb-4">{signupError}</div>}

            <form onSubmit={handleSignup} className="space-y-3.5" noValidate>
              <div>
                <label className="label">Full Name *</label>
                <input
                  className="input"
                  type="text"
                  placeholder="John Doe"
                  value={signup.full_name}
                  onChange={(e) => setSignup({ ...signup, full_name: e.target.value })}
                  required
                />
              </div>

              <div>
                <label className="label">Email Address *</label>
                <input
                  className="input"
                  type="email"
                  placeholder="john@example.com"
                  value={signup.email}
                  onChange={(e) => setSignup({ ...signup, email: e.target.value })}
                  required
                />
              </div>

              <div>
                <label className="label">Username *</label>
                <input
                  className="input"
                  type="text"
                  placeholder="johndoe"
                  value={signup.username}
                  onChange={(e) => setSignup({ ...signup, username: e.target.value })}
                  required
                />
              </div>

              <div>
                <label className="label">Account Role *</label>
                <select
                  className="input"
                  value={signup.role}
                  onChange={(e) => setSignup({ ...signup, role: e.target.value })}
                >
                  <option value="cctv_owner">CCTV Owner / Security Operator</option>
                  <option value="central_authority_admin">Central Authority Admin (Requires Approval)</option>
                </select>
                {signup.role === 'central_authority_admin' && (
                  <p className="text-xs text-err-text mt-1">
                    Central Authority Admin accounts cannot be self-registered without administrator approval.
                  </p>
                )}
              </div>

              <div>
                <label className="label">Password *</label>
                <div className="relative">
                  <input
                    className="input pr-10"
                    type={showSignupPass ? 'text' : 'password'}
                    placeholder="Create a strong password"
                    value={signup.password}
                    onChange={(e) => setSignup({ ...signup, password: e.target.value })}
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowSignupPass(!showSignupPass)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-txt-secondary hover:text-cyber-cyan"
                  >
                    {showSignupPass ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
                <PasswordChecklist password={signup.password} />
              </div>

              <div>
                <label className="label">Confirm Password *</label>
                <div className="relative">
                  <input
                    className="input pr-10"
                    type={showConfirmPass ? 'text' : 'password'}
                    placeholder="Re-enter password"
                    value={signup.confirm_password}
                    onChange={(e) => setSignup({ ...signup, confirm_password: e.target.value })}
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirmPass(!showConfirmPass)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-txt-secondary hover:text-cyber-cyan"
                  >
                    {showConfirmPass ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              <label className="flex items-start gap-2 text-xs text-txt-secondary cursor-pointer pt-1">
                <input
                  type="checkbox"
                  checked={signup.agree_terms}
                  onChange={(e) => setSignup({ ...signup, agree_terms: e.target.checked })}
                  className="mt-0.5 rounded border-navy-600 bg-navy-800 accent-cyber-cyan"
                />
                <span>
                  I agree to the <span className="text-cyber-cyan">Terms and Conditions</span> and authorized CCTV monitoring policy.
                </span>
              </label>

              <button
                type="submit"
                disabled={signupLoading}
                className="btn-primary w-full flex items-center justify-center gap-2 mt-2"
              >
                {signupLoading ? <Loader size={16} className="animate-spin" /> : <UserPlus size={16} />}
                {signupLoading ? 'Creating Account...' : 'Create Account'}
              </button>
            </form>
          </div>
        )}

        <p className="text-center text-txt-secondary text-xs mt-6">
          Authorized Access Only · SecuraEmbed v1.0
        </p>
      </div>
    </div>
  )
}
