import { useEffect, useState } from 'react'
import { getHealth } from '../shared/api/client'
import type { Health } from '../shared/api/types'
import { AppShell, type WorkbenchPage } from '../shared/components/AppShell'
import { AiGatewayPage } from '../features/ai-gateway/AiGatewayPage'
import { EvaluationPage } from '../features/evaluation/EvaluationPage'
import { RetrievalPage } from '../features/retrieval/RetrievalPage'
import { AgentRuntimePage } from '../features/agent-runtime/AgentRuntimePage'

export default function App() {
  const [page, setPage] = useState<WorkbenchPage>('retrieval')
  const [health, setHealth] = useState<Health | null>(null)

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth(null))
  }, [])

  return (
    <AppShell page={page} onNavigate={setPage} health={health}>
      {page === 'retrieval' && <RetrievalPage health={health} />}
      {page === 'evaluation' && <EvaluationPage />}
      {page === 'gateway' && <AiGatewayPage />}
      {page === 'agents' && <AgentRuntimePage />}
    </AppShell>
  )
}
