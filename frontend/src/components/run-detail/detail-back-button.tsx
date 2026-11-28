import { ArrowLeft } from 'lucide-react'
import { navigate } from '@/hooks/use-hash-router'

export function DetailBackButton() {
  return (
    <button
      onClick={() => navigate('/')}
      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs text-text-dim hover:text-text-primary hover:bg-surface transition-colors"
    >
      <ArrowLeft className="w-3.5 h-3.5" />
      Back to main
    </button>
  )
}
