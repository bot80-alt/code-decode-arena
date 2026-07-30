import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

export default function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth()
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `px-3 py-2 text-sm ${isActive ? 'text-white' : 'text-zinc-400 hover:text-zinc-200'}`

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-zinc-800 bg-zinc-950/80 px-4 py-3 flex items-center justify-between gap-4">
        <Link to="/" className="font-semibold tracking-wide text-zinc-100">
          Code Decode Arena
        </Link>
        <nav className="flex flex-wrap items-center gap-1">
          {user && (
            <>
              <NavLink to="/dashboard" className={linkClass}>
                Dashboard
              </NavLink>
              <NavLink to="/instructions" className={linkClass}>
                Instructions
              </NavLink>
              <NavLink to="/rounds" className={linkClass}>
                Rounds
              </NavLink>
              <NavLink to="/leaderboard" className={linkClass}>
                Leaderboard
              </NavLink>
              {user.role === 'admin' && (
                <NavLink to="/admin" className={linkClass}>
                  Admin
                </NavLink>
              )}
            </>
          )}
        </nav>
        <div className="text-sm text-zinc-400 flex items-center gap-3">
          {user ? (
            <>
              <span>{user.name}</span>
              <button onClick={() => logout()} className="text-zinc-300 hover:text-white">
                Logout
              </button>
            </>
          ) : (
            <NavLink to="/login" className={linkClass}>
              Login
            </NavLink>
          )}
        </div>
      </header>
      <main className="flex-1 p-4 max-w-7xl w-full mx-auto">{children}</main>
    </div>
  )
}
