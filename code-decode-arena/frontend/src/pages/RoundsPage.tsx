import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Layout from '../components/Layout'
import api from '../services/api'
import type { ApiEnvelope } from '../services/api'

type Round = {
  id: number
  number: number
  title: string
  description: string
  max_attempts_note: string
  question_count: number
}

type QItem = {
  id: number
  number: number
  title: string
  difficulty: string
  difficulty_label: string
  points: number
}

export default function RoundsPage() {
  const [rounds, setRounds] = useState<Round[]>([])
  const [selected, setSelected] = useState<number | null>(null)
  const [questions, setQuestions] = useState<QItem[]>([])

  useEffect(() => {
    api.get<ApiEnvelope<Round[]>>('/api/rounds').then((r) => {
      if (r.data.success) setRounds(r.data.data)
    })
  }, [])

  useEffect(() => {
    if (!selected) return
    api.get<ApiEnvelope<{ items: QItem[] }>>(`/api/questions?round_id=${selected}`).then((r) => {
      if (r.data.success) setQuestions(r.data.data.items)
    })
  }, [selected])

  return (
    <Layout>
      <h1 className="text-2xl mb-4">Rounds</h1>
      <div className="grid md:grid-cols-2 gap-4">
        {rounds.map((r) => (
          <button
            key={r.id}
            onClick={() => setSelected(r.id)}
            className={`text-left border rounded p-4 ${
              selected === r.id ? 'border-zinc-400 bg-zinc-900' : 'border-zinc-800 bg-zinc-950'
            }`}
          >
            <div className="font-medium">{r.title}</div>
            <div className="text-sm text-zinc-400 mt-1">{r.description}</div>
            <div className="text-xs text-zinc-500 mt-2">{r.question_count} questions</div>
            {r.max_attempts_note && <div className="text-xs text-amber-500/80 mt-2">{r.max_attempts_note}</div>}
          </button>
        ))}
      </div>
      {selected && (
        <div className="mt-8">
          <h2 className="text-lg mb-3">Questions</h2>
          <ul className="space-y-2">
            {questions.map((q) => (
              <li key={q.id} className="border border-zinc-800 rounded px-3 py-2 flex justify-between gap-4">
                <div>
                  <span className="text-zinc-500 mr-2">#{q.number}</span>
                  <Link className="underline" to={`/questions/${q.id}`}>
                    {q.title}
                  </Link>
                  <span className="ml-2 text-xs text-zinc-500">{q.difficulty_label || q.difficulty}</span>
                </div>
                <span className="text-sm text-zinc-400">{q.points} pts</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Layout>
  )
}
