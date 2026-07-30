import { useEffect, useState } from 'react'
import Layout from '../components/Layout'
import api from '../services/api'
import type { ApiEnvelope } from '../services/api'

type Row = {
  rank: number | null
  name: string
  total_score: number
  solved_count: number
  accuracy: number
}

export default function LeaderboardPage() {
  const [rows, setRows] = useState<Row[]>([])

  useEffect(() => {
    api.get<ApiEnvelope<{ items: Row[] }>>('/api/leaderboard').then((r) => {
      if (r.data.success) setRows(r.data.data.items)
    })
  }, [])

  return (
    <Layout>
      <h1 className="text-2xl mb-4">Leaderboard</h1>
      <table className="w-full text-sm border-collapse">
        <thead>
          <tr className="text-left text-zinc-500 border-b border-zinc-800">
            <th className="py-2">Rank</th>
            <th>Name</th>
            <th>Score</th>
            <th>Solved</th>
            <th>Accuracy</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-zinc-900">
              <td className="py-2">{r.rank ?? '—'}</td>
              <td>{r.name}</td>
              <td>{r.total_score}</td>
              <td>{r.solved_count}</td>
              <td>{(r.accuracy * 100).toFixed(1)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length === 0 && <p className="text-zinc-500 mt-4">No entries yet.</p>}
    </Layout>
  )
}
