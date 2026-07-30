import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import Editor from '@monaco-editor/react'
import Layout from '../components/Layout'
import api from '../services/api'
import type { ApiEnvelope } from '../services/api'
import { BOILERPLATE } from '../utils/boilerplate'

type Question = {
  id: number
  title: string
  difficulty_label: string
  scenario: string
  problem_statement: string
  input_description: string
  constraints_text: string
  rules_text: string
  expected_output_format: string
  input_format: string | null
  time_limit_ms: number
  memory_limit_mb: number
  points: number
  visible_test_cases: Array<{
    id: number
    name: string
    input_data: string
    expected_output: string
  }>
}

export default function ChallengePage() {
  const { id } = useParams()
  const [q, setQ] = useState<Question | null>(null)
  const [lang, setLang] = useState<'python' | 'cpp' | 'java'>('python')
  const [code, setCode] = useState(BOILERPLATE.python)
  const [result, setResult] = useState<Record<string, unknown> | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get<ApiEnvelope<Question>>(`/api/questions/${id}`).then((r) => {
      if (r.data.success) setQ(r.data.data)
    })
  }, [id])

  const changeLang = (l: 'python' | 'cpp' | 'java') => {
    setLang(l)
    setCode(BOILERPLATE[l])
  }

  const runOrSubmit = async (mode: 'run' | 'submit') => {
    if (!q) return
    setBusy(true)
    setError('')
    setResult(null)
    try {
      const res = await api.post<ApiEnvelope<Record<string, unknown>>>(`/api/submissions/${mode}`, {
        question_id: q.id,
        language: lang,
        source_code: code,
      })
      if (!res.data.success) throw new Error(res.data.error?.message || 'Failed')
      setResult(res.data.data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Error')
    } finally {
      setBusy(false)
    }
  }

  if (!q) {
    return (
      <Layout>
        <p className="text-zinc-400">Loading question…</p>
      </Layout>
    )
  }

  return (
    <Layout>
      <div className="flex flex-col lg:flex-row gap-4 h-[calc(100vh-7rem)]">
        <section className="lg:w-1/2 overflow-y-auto border border-zinc-800 rounded p-4 bg-zinc-950 space-y-4 text-sm">
          <div>
            <h1 className="text-xl font-medium">{q.title}</h1>
            <p className="text-zinc-500 text-xs mt-1">
              {q.difficulty_label} · {q.points} pts · {q.time_limit_ms}ms / {q.memory_limit_mb}MB
            </p>
          </div>
          <Block title="Scenario" body={q.scenario} />
          <Block title="Problem Statement" body={q.problem_statement} />
          {q.input_description && <Block title="Input" body={q.input_description} />}
          <Block title="Constraints" body={q.constraints_text} />
          <Block title="Rules" body={q.rules_text} />
          <Block title="Expected Output Format" body={q.expected_output_format} />
          <Block
            title="Input Format (admin-configurable)"
            body={q.input_format || 'Not specified in official PDF — configure via Admin.'}
          />
          {q.visible_test_cases?.length > 0 && (
            <div>
              <h2 className="text-zinc-400 uppercase text-xs tracking-wide mb-1">Visible tests</h2>
              {q.visible_test_cases.map((tc) => (
                <pre key={tc.id} className="bg-zinc-900 p-2 rounded mb-2 whitespace-pre-wrap text-xs">
                  {tc.name || `Sample ${tc.id}`}:{'\n'}IN:{'\n'}
                  {tc.input_data}
                  {'\n'}OUT:{'\n'}
                  {tc.expected_output}
                </pre>
              ))}
            </div>
          )}
        </section>

        <section className="lg:w-1/2 flex flex-col gap-2 min-h-[420px]">
          <div className="flex items-center gap-2">
            <select
              className="bg-zinc-900 border border-zinc-700 rounded px-2 py-1 text-sm"
              value={lang}
              onChange={(e) => changeLang(e.target.value as 'python' | 'cpp' | 'java')}
            >
              <option value="python">Python</option>
              <option value="cpp">C++</option>
              <option value="java">Java</option>
            </select>
            <button
              disabled={busy}
              onClick={() => runOrSubmit('run')}
              className="px-3 py-1 rounded bg-zinc-700 text-sm disabled:opacity-50"
            >
              Run
            </button>
            <button
              disabled={busy}
              onClick={() => runOrSubmit('submit')}
              className="px-3 py-1 rounded bg-emerald-700 text-sm disabled:opacity-50"
            >
              Submit
            </button>
          </div>
          <div className="flex-1 border border-zinc-800 rounded overflow-hidden min-h-[280px]">
            <Editor
              height="100%"
              theme="vs-dark"
              language={lang === 'cpp' ? 'cpp' : lang}
              value={code}
              onChange={(v) => setCode(v || '')}
              options={{ minimap: { enabled: false }, fontSize: 13 }}
            />
          </div>
          <div className="border border-zinc-800 rounded p-3 bg-zinc-950 text-xs max-h-40 overflow-auto">
            <div className="text-zinc-500 mb-1">Results</div>
            {error && <p className="text-red-400">{error}</p>}
            {result && (
              <pre className="whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
            )}
            {!error && !result && <p className="text-zinc-600">Run or submit to see verdicts.</p>}
          </div>
        </section>
      </div>
    </Layout>
  )
}

function Block({ title, body }: { title: string; body: string }) {
  if (!body) return null
  return (
    <div>
      <h2 className="text-zinc-400 uppercase text-xs tracking-wide mb-1">{title}</h2>
      <pre className="whitespace-pre-wrap font-sans text-zinc-200 leading-relaxed">{body}</pre>
    </div>
  )
}
