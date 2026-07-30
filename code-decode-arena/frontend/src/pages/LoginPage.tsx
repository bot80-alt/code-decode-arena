import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import Layout from '../components/Layout'

export default function LoginPage() {
  const { login } = useAuth()
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      await login(email, password)
      nav('/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    }
  }

  return (
    <Layout>
      <div className="max-w-md mx-auto mt-16">
        <h1 className="text-2xl mb-4">Login</h1>
        <form onSubmit={onSubmit} className="flex flex-col gap-3">
          <input
            className="bg-zinc-900 border border-zinc-700 rounded px-3 py-2"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <input
            type="password"
            className="bg-zinc-900 border border-zinc-700 rounded px-3 py-2"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          {error && <p className="text-red-400 text-sm">{error}</p>}
          <button className="bg-zinc-100 text-zinc-900 rounded py-2 font-medium">Sign in</button>
        </form>
        <p className="mt-4 text-sm text-zinc-400">
          No account? <Link to="/register">Register</Link>
        </p>
      </div>
    </Layout>
  )
}
