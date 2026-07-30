import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import Layout from '../components/Layout'
import api from '../services/api'
import type { ApiEnvelope } from '../services/api'

type Q = {
  id: number
  title: string
  input_format: string | null
  test_cases: Array<{ id: number; name: string; is_hidden: boolean }>
}

export default function AdminPage() {
  const [questions, setQuestions] = useState<Q[]>([])
  const [selected, setSelected] = useState<number | null>(null)
  const [inputFormat, setInputFormat] = useState('')
  const [tcName, setTcName] = useState('sample')
  const [tcIn, setTcIn] = useState('')
  const [tcOut, setTcOut] = useState('')
  const [hidden, setHidden] = useState(false)
  const [msg, setMsg] = useState('')

  const load = () => {
    api.get<ApiEnvelope<{ items: Q[] }>>('/api/admin/questions').then((r) => {
      if (r.data.success) setQuestions(r.data.data.items)
    })
  }

  useEffect(() => {
    load()
  }, [])

  useEffect(() => {
    const q = questions.find((x) => x.id === selected)
    setInputFormat(q?.input_format || '')
  }, [selected, questions])

  const saveFormat = async (e: FormEvent) => {
    e.preventDefault()
    if (!selected) return
    await api.patch(`/api/admin/questions/${selected}`, { input_format: inputFormat })
    setMsg('Input format saved')
    load()
  }

  const addTc = async (e: FormEvent) => {
    e.preventDefault()
    if (!selected) return
    await api.post(`/api/admin/questions/${selected}/test-cases`, {
      name: tcName,
      input_data: tcIn,
      expected_output: tcOut,
      is_hidden: hidden,
      is_sample: !hidden,
    })
    setMsg('Test case added')
    setTcIn('')
    setTcOut('')
    load()
  }

  return (
    <Layout>
      <h1 className="text-2xl mb-4">Admin</h1>
      <p className="text-sm text-zinc-500 mb-4">
        Configure input formats and test cases. Official PDF text is never altered here.
      </p>
      {msg && <p className="text-emerald-400 text-sm mb-2">{msg}</p>}
      <div className="grid md:grid-cols-2 gap-6">
        <ul className="space-y-1 max-h-[70vh] overflow-auto text-sm">
          {questions.map((q) => (
            <li key={q.id}>
              <button
                className={`w-full text-left px-2 py-1 rounded ${selected === q.id ? 'bg-zinc-800' : 'hover:bg-zinc-900'}`}
                onClick={() => setSelected(q.id)}
              >
                #{q.id} {q.title}{' '}
                <span className="text-zinc-500">({q.test_cases?.length || 0} tests)</span>
              </button>
            </li>
          ))}
        </ul>
        {selected && (
          <div className="space-y-6">
            <form onSubmit={saveFormat} className="space-y-2">
              <h2 className="font-medium">Input format</h2>
              <textarea
                className="w-full h-28 bg-zinc-900 border border-zinc-700 rounded p-2 text-sm"
                value={inputFormat}
                onChange={(e) => setInputFormat(e.target.value)}
              />
              <button className="px-3 py-1 bg-zinc-200 text-zinc-900 rounded text-sm">Save</button>
            </form>
            <form onSubmit={addTc} className="space-y-2">
              <h2 className="font-medium">Add test case</h2>
              <input
                className="w-full bg-zinc-900 border border-zinc-700 rounded px-2 py-1 text-sm"
                value={tcName}
                onChange={(e) => setTcName(e.target.value)}
                placeholder="Name"
              />
              <textarea
                className="w-full h-20 bg-zinc-900 border border-zinc-700 rounded p-2 text-sm"
                value={tcIn}
                onChange={(e) => setTcIn(e.target.value)}
                placeholder="Input"
              />
              <textarea
                className="w-full h-20 bg-zinc-900 border border-zinc-700 rounded p-2 text-sm"
                value={tcOut}
                onChange={(e) => setTcOut(e.target.value)}
                placeholder="Expected output"
              />
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={hidden} onChange={(e) => setHidden(e.target.checked)} />
                Hidden
              </label>
              <button className="px-3 py-1 bg-emerald-700 rounded text-sm">Add test</button>
            </form>
          </div>
        )}
      </div>
    </Layout>
  )
}
