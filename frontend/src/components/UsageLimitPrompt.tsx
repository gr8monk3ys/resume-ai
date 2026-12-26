'use client'

import { useEffect, useState } from 'react'

import { UpgradeModal } from '@/components/UpgradeModal'
import { USAGE_LIMIT_EVENT } from '@/lib/api'

import type { UsageLimitError } from '@/types'

/** Shows the upgrade prompt whenever any request is stopped by the free tier's limit. */
export function UsageLimitPrompt(): React.ReactElement | null {
  const [limit, setLimit] = useState<UsageLimitError | null>(null)

  useEffect(() => {
    const show = (event: Event): void =>
      setLimit((event as CustomEvent<UsageLimitError>).detail)
    window.addEventListener(USAGE_LIMIT_EVENT, show)
    return () => window.removeEventListener(USAGE_LIMIT_EVENT, show)
  }, [])

  if (!limit) return null

  return (
    <UpgradeModal
      feature={limit.feature.replaceAll('_', ' ')}
      limit={limit.limit}
      used={limit.used}
      resetAt={limit.resets_at ?? null}
      onClose={() => setLimit(null)}
    />
  )
}
