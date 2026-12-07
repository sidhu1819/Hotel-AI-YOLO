import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const demoAccounts = [
  { label: 'Admin', email: 'admin@hotel.ai', password: 'admin123' },
  { label: 'Staff', email: 'staff@hotel.ai', password: 'staff123' },
]

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/" replace />

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      await login(email.trim(), password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <section className="hidden flex-col justify-between bg-linear-to-br from-emerald-950 via-slate-950 to-slate-900 p-12 lg:flex">
        <div className="flex items-center gap-2">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-emerald-500/20 text-sm font-bold text-emerald-300">
            SH
          </span>
          <span className="font-semibold text-slate-200">Smart Hotel</span>
        </div>

        <div className="max-w-md">
          <h1 className="text-4xl font-semibold leading-tight text-slate-50">
            Every table, <span className="text-emerald-400">seen in real time.</span>
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-slate-400">
            YOLO and PyTorch watch the floor through your CCTV cameras, flag dirty
            tables the moment guests leave, and route cleaning tasks to staff.
          </p>
          <ul className="mt-8 space-y-3 text-sm text-slate-400">
            {['Live occupancy from camera detections', 'Automatic dirty-table alerts', 'Cleaning confirmed by staff, not guesses'].map(
              (item) => (
                <li key={item} className="flex items-center gap-3">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                  {item}
                </li>
              ),
            )}
          </ul>
        </div>

        <p className="text-xs text-slate-600">YOLO · PyTorch · FastAPI · PostgreSQL</p>
      </section>

      <section className="flex items-center justify-center px-6 py-16">
        <div className="w-full max-w-sm">
          <h2 className="text-2xl font-semibold text-slate-100">Sign in</h2>
          <p className="mt-1 text-sm text-slate-400">Use your hotel staff account.</p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="email" className="mb-1 block text-xs font-medium text-slate-400">
                Email
              </label>
              <input
                id="email"
                type="email"
                required
                autoComplete="username"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100 outline-none focus:border-emerald-500"
                placeholder="you@hotel.ai"
              />
            </div>
            <div>
              <label htmlFor="password" className="mb-1 block text-xs font-medium text-slate-400">
                Password
              </label>
              <input
                id="password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100 outline-none focus:border-emerald-500"
                placeholder="••••••••"
              />
            </div>

            {error && (
              <p className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-emerald-500 px-3 py-2 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
            >
              {submitting ? 'Signing in…' : 'Sign in'}
            </button>
          </form>

          <div className="mt-6 rounded-lg border border-slate-800 bg-slate-900/50 p-3">
            <p className="text-[11px] uppercase tracking-wide text-slate-500">Demo accounts</p>
            <div className="mt-2 flex gap-2">
              {demoAccounts.map((account) => (
                <button
                  key={account.label}
                  type="button"
                  onClick={() => {
                    setEmail(account.email)
                    setPassword(account.password)
                  }}
                  className="flex-1 rounded-md border border-slate-700 px-2 py-1.5 text-xs text-slate-300 transition hover:border-emerald-500/60 hover:text-emerald-300"
                >
                  {account.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
