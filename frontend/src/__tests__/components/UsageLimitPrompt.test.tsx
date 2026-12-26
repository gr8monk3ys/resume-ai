import { act, render, screen } from '@testing-library/react'
import { expect, it } from 'vitest'

import { UsageLimitPrompt } from '@/components/UsageLimitPrompt'
import { USAGE_LIMIT_EVENT } from '@/lib/api'

it('offers the upgrade when a request hits the free tier limit', () => {
  render(<UsageLimitPrompt />)
  expect(screen.queryByText(/reached your limit/i)).toBeNull()

  act(() => {
    window.dispatchEvent(
      new CustomEvent(USAGE_LIMIT_EVENT, {
        detail: { error: 'free_tier_limit_reached', feature: 'ai_generation', limit: 3, used: 3 },
      })
    )
  })

  expect(screen.getByText(/reached your limit/i)).toBeInTheDocument()
  expect(screen.getByText('3/3')).toBeInTheDocument()
})
