import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Layout from '../components/Layout'
import api from '../services/api'
import type { ApiEnvelope } from '../services/api'

type Dashboard = {
  total_score: number
  rank: number | null
  accuracy: number
  solved_count: number
  remaining_seconds: number | null
  contest: { title: string } | null
}

export default function DashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null)

  useEffect(() => {
    api.get<ApiEnvelope<Dashboard>>('/api/dashboard').then((r) => {
      if (r.data.success) setData(r.data.data)
    })
  }, [])

  const mins = data?.remaining_seconds != null ? Math.floor(data.remaining_seconds / 60) : null

  return (
    <Layout>
      <h1 className="text-2xl mb-4">Dashboard</h1>
      {!data ? (
        <p className="text-zinc-400">Loading…</p>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Stat label="Score" value={String(data.total_score)} />
          <Stat label="Rank" value={data.rank != null ? String(data.rank) : '—'} />
          <Stat label="Accuracy" value={`${(data.accuracy * 100).toFixed(1)}%`} />
          <Stat label="Timer (min)" value={mins != null ? String(mins) : '—'} />
          <Stat label="Solved" value={String(data.solved_count)} />
          <Stat label="Contest" value={data.contest?.title || 'None'} />
        </div>
      )}
      <div className="mt-8 flex gap-4 text-sm">
        <Link className="underline" to="/rounds">
          Select round
        </Link>
        <Link className="underline" to="/leaderboard">
          Leaderboard
        </Link>
      </div>
    </Layout>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="border border-zinc-800 rounded p-4 bg-zinc-900/40">
      <div className="text-zinc-500 text-xs uppercase tracking-wide">{label}</div>
      <div className="text-xl mt-1">{value}</div>
    </div>
  )
}
