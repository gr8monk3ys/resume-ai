import { describe, it, expect, vi, beforeEach, afterEach, assert } from 'vitest'

import {
  aiApi,
  authApi,
  ApiError,
  billingApi,
  filtersApi,
  onboardingApi,
  USAGE_LIMIT_EVENT,
} from '@/lib/api'

describe('authApi.deleteAccount', () => {
  const fetchMock = vi.fn<typeof fetch>()

  beforeEach(() => {
    fetchMock.mockReset()
    global.fetch = fetchMock
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('sends a DELETE request to /api/auth/account with the password and credentials', async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ message: 'Account deleted successfully' }), { status: 200 })
    )

    await authApi.deleteAccount('correct-password')

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const call = fetchMock.mock.calls.at(0)
    assert(call !== undefined)
    const [url, options] = call
    assert(options !== undefined)

    expect(url).toBe('http://localhost:8000/api/auth/account')
    expect(options.method).toBe('DELETE')
    expect(options.credentials).toBe('include')
    assert(typeof options.body === 'string')
    expect(JSON.parse(options.body)).toEqual({ password: 'correct-password' })
  })

  it('throws an ApiError when the password is incorrect', async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: 'Password is incorrect' }), { status: 400 })
    )

    await expect(authApi.deleteAccount('wrong-password')).rejects.toThrow(ApiError)
  })
})

describe('requests and replies match the backend', () => {
  const fetchMock = vi.fn<typeof fetch>()

  beforeEach(() => {
    fetchMock.mockReset()
    global.fetch = fetchMock
  })

  function reply(body: unknown, init: ResponseInit = {}): void {
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(body), init))
  }

  function sentBody(): unknown {
    const body = fetchMock.mock.calls.at(0)?.[1]?.body
    assert(typeof body === 'string')
    return JSON.parse(body)
  }

  it('unwraps the filter lists', async () => {
    reply({ items: [{ id: 1, company_name: 'Acme' }], total: 1 })
    expect(await filtersApi.getCompanyFilters()).toEqual([{ id: 1, company_name: 'Acme' }])
    reply({ items: [], total: 0 })
    expect(await filtersApi.getKeywordFilters()).toEqual([])
    reply({ items: [], total: 0 })
    expect(await filtersApi.listQuestionTemplates()).toEqual([])
  })

  it('sends the resume and job description with a question', async () => {
    reply({ answer: 'Yes', tips: null })
    await aiApi.answerQuestion('Why us?', { resumeContent: 'CV', jobDescription: 'JD' })
    expect(sentBody()).toEqual({ question: 'Why us?', resume_content: 'CV', job_description: 'JD' })
  })

  it('saves that onboarding was completed', async () => {
    reply({ onboarding_completed: true, onboarding_dismissed: false, onboarding_step: 0 })
    await onboardingApi.update({ onboarding_completed: true })
    expect(sentBody()).toEqual({ completed: true })
  })

  it('asks for a plan and does not retry while billing is off', async () => {
    reply({ detail: 'Upgrades are not available yet.' }, { status: 503 })
    await expect(billingApi.createCheckout('pro_annual')).rejects.toThrow(
      'Upgrades are not available yet.'
    )
    expect(sentBody()).toEqual({ plan: 'pro_annual' })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('announces a free tier limit once and says what happened', async () => {
    const onLimit = vi.fn()
    window.addEventListener(USAGE_LIMIT_EVENT, onLimit)
    reply(
      { detail: { error: 'free_tier_limit_reached', feature: 'ai_generation', limit: 3, used: 3, message: 'Limit hit' } },
      { status: 429 }
    )
    await expect(aiApi.answerQuestion('Q')).rejects.toThrow('Limit hit')
    window.removeEventListener(USAGE_LIMIT_EVENT, onLimit)
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(onLimit).toHaveBeenCalledTimes(1)
  })
})
