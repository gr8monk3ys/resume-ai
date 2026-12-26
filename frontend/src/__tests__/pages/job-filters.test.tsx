import { render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'

import JobFiltersPageClient from '@/app/(app-shell)/jobs/filters/JobFiltersPageClient'

vi.mock('@/lib/auth', () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false, user: { id: 1, username: 'demo' } }),
}))

afterEach(() => vi.restoreAllMocks())

it('lists the saved filters the backend returns', async () => {
  global.fetch = vi.fn<typeof fetch>((input) => {
    const url = input instanceof Request ? input.url : input.toString()
    const items = url.endsWith('/companies')
      ? [{ id: 1, company_name: 'Acme Corp', filter_type: 'blacklist', reason: null, created_at: '2026-12-26T00:00:00' }]
      : []
    return Promise.resolve(new Response(JSON.stringify({ items, total: items.length })))
  })

  render(<JobFiltersPageClient />)

  expect(await screen.findByText('Acme Corp')).toBeInTheDocument()
})
