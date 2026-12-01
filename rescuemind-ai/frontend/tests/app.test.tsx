import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import axe from 'axe-core'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, vi } from 'vitest'
import App from '../src/App'
import { NAV } from '../src/layouts/AppLayout'
import { AuthProvider } from '../src/services/auth'
import { LangProvider } from '../src/services/i18n'

const EVENT = { id: 'e1', name: 'Test event', data_label: 'simulated', weather: {}, zones: [], facilities: [], resources: { boats: 2 } }

beforeEach(() => {
  sessionStorage.clear()
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    const body = url.includes('/api/events') ? [EVENT] : url.includes('/health') ? { status: 'ok', integrations: { gemini: 'not_configured' } } : []
    return new Response(JSON.stringify(body), { status: 200 })
  }))
})
const renderApp = (path = '/') => render(<MemoryRouter initialEntries={[path]}><LangProvider><AuthProvider><App /></AuthProvider></LangProvider></MemoryRouter>)

test('login then dashboard shows all 11 navigation pages', async () => {
  renderApp()
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  await waitFor(() => expect(screen.getByRole('heading', { name: 'Overview' })).toBeInTheDocument())
  const nav = screen.getByRole('navigation', { name: 'Main' })
  expect(NAV).toHaveLength(11)
  for (const n of NAV) expect(nav).toHaveTextContent(n.label)
  expect(await screen.findByText('Test event', { selector: 'p' })).toBeInTheDocument()
})

test('API errors are shown, not swallowed', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: 'role VIEWER lacks analyze' }), { status: 403 })))
  renderApp()
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  await waitFor(() => expect(screen.getAllByRole('alert').length).toBeGreaterThan(0))
})

test('login form has no axe violations', async () => {
  const { container } = renderApp()
  const r = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } }) // jsdom cannot compute contrast
  expect(r.violations).toEqual([])
})
