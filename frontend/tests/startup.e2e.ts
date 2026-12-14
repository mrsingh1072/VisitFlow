import { test, expect } from '@playwright/test'

test('slow session startup waits beyond the old fifteen-second timeout', async ({ page }) => {
  let calls = 0
  await page.route('**/api/auth/me', async route => {
    calls++
    await new Promise(resolve => setTimeout(resolve, 18000))
    await route.fulfill({ status: 401, json: { error: { message: 'Sign in' } } })
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Opening VisitFlow…' })).toBeVisible()
  await expect(page).toHaveURL(/\/login$/, { timeout: 25000 })
  await expect(page.getByRole('heading', { name: 'We couldn’t check your session' })).toHaveCount(0)
  expect(calls).toBe(1)
})

test('session startup retries temporary gateway errors and recovers automatically', async ({ page }) => {
  let calls = 0
  await page.route('**/api/auth/me', route => {
    calls++
    return route.fulfill({ status: calls < 3 ? 503 : 401,
      json: { error: { message: 'Service unavailable' } } })
  })
  await page.goto('/')
  await expect(page).toHaveURL(/\/login$/, { timeout: 15000 })
  expect(calls).toBe(3)
})

test('session startup handles unauthorized immediately without retrying', async ({ page }) => {
  let calls = 0
  await page.route('**/api/auth/me', route => {
    calls++
    return route.fulfill({ status: 401, json: { error: { message: 'Sign in' } } })
  })
  await page.goto('/')
  await expect(page).toHaveURL(/\/login$/)
  expect(calls).toBe(1)
})

test('persistent outage has bounded retries and a working manual recovery', async ({ page }) => {
  let calls = 0, recovered = false
  await page.route('**/api/auth/me', route => {
    calls++
    return route.fulfill({ status: recovered ? 401 : 503,
      json: { error: { message: 'Service unavailable' } } })
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'We couldn’t check your session' })).toBeVisible({ timeout: 15000 })
  expect(calls).toBe(3)
  recovered = true
  await page.getByRole('button', { name: 'Try again' }).click()
  await expect(page).toHaveURL(/\/login$/)
  expect(calls).toBe(4)
})
