import Layout from '../components/Layout'

export default function InstructionsPage() {
  return (
    <Layout>
      <h1 className="text-2xl mb-4">Instructions</h1>
      <ol className="list-decimal pl-5 space-y-2 text-zinc-300 max-w-2xl">
        <li>Log in and open the Dashboard for score, rank, accuracy, and remaining time.</li>
        <li>Read these instructions, then select a Round.</li>
        <li>Open a question, read the industry scenario, problem statement, constraints, and rules.</li>
        <li>Choose Python, C++, or Java. Write your solution in the editor.</li>
        <li>Run against visible sample tests (when configured by admins).</li>
        <li>Submit for hidden tests and scoring. Contest timer is enforced by the server.</li>
        <li>Check the leaderboard, then continue to the next question.</li>
      </ol>
      <p className="mt-6 text-sm text-zinc-500 max-w-2xl">
        Round 2 (Hard): per the official PDF, you may choose 1–2 of the 5 hard questions in a timed hard challenge.
      </p>
    </Layout>
  )
}
