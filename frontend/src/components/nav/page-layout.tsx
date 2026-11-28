import type { ReactNode } from 'react'

interface PageLayoutProps {
  children: ReactNode
}

export function PageLayout({ children }: PageLayoutProps) {
  return (
    <div className="flex-1 overflow-y-auto">
      <div className="max-w-[960px] mx-auto px-5 py-6">
        {children}
      </div>
    </div>
  )
}
