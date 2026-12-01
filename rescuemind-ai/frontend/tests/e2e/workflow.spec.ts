import { expect, test } from '@playwright/test'
// Requires the backend running with AUTH_MODE=dev and SEED_DEMO=true (see README).
test('predict -> agents -> approve', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await page.getByRole('link', { name: 'Disaster Prediction' }).click()
  await page.getByRole('button', { name: 'Calculate risk' }).click()
  await expect(page.getByText(/\/100/).first()).toBeVisible()
  await page.getByRole('link', { name: 'AI Agent Command Center' }).click()
  await page.getByRole('button', { name: 'Run agent analysis' }).click()
  await expect(page.getByRole('list', { name: 'Decision timeline' })).toBeVisible()
  await page.getByRole('link', { name: 'Rescue Planning' }).click()
  await page.getByRole('button', { name: 'Approve plan' }).click()
  await expect(page.getByText('Plan status: APPROVED')).toBeVisible()
})
