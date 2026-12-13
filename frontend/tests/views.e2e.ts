import { test, expect, screenshot, noOverflow } from './helpers'
test('all routes and responsive layouts work without horizontal overflow', async ({ page }, info) => {
  const widths = info.project.name === 'desktop' ? [1440, 1024, 768] : [375, 320]
  const routes: [string, string][] = [['/', 'Your business, at a glance.'], ['/leads', 'Leads'], ['/visits', 'Site Visits'], ['/follow-ups', 'Follow-ups'], ['/settings', 'Settings']]
  for (const width of widths) {
    await page.setViewportSize({ width, height: 1000 })
    for (const [route, title] of routes) {
      await page.goto(route)
      await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible()
      await expect(page.locator('.skeleton-list')).toHaveCount(0)
      if (route === '/settings') await expect(page.getByText('API available', { exact: true })).toBeVisible()
      await noOverflow(page)
    }
  }
  await page.goto('/dashboard')
  await expect(page).toHaveURL(/\/$/)
  await expect(page.getByRole('heading', { name: 'Your business, at a glance.' })).toBeVisible()
  await page.goto('/missing-page')
  await expect(page.getByRole('heading', { name: 'This page has moved off the map' })).toBeVisible()
  if (info.project.name === 'mobile') {
    await page.setViewportSize({ width: 375, height: 812 })
    await page.getByRole('button', { name: 'Open navigation' }).click()
    const navigation = page.getByRole('dialog', { name: 'Mobile navigation' })
    await expect(navigation).toBeVisible()
    await navigation.getByRole('link', { name: 'Settings', exact: true }).click()
    await expect(navigation).not.toBeVisible()
    await expect(page.getByRole('heading', { name: 'Settings', exact: true })).toBeVisible()
    await page.getByRole('button', { name: 'Open navigation' }).click()
    await page.keyboard.press('Escape')
    await expect(navigation).not.toBeVisible()
  }
  await page.setViewportSize({ width: info.project.name === 'desktop' ? 1440 : 375, height: 1000 })
  await page.goto('/settings')
  await expect(page.getByRole('heading', { name: 'Browser verification account', exact: true })).toBeVisible()
  await screenshot(page, 'settings-' + info.project.name)
})
test('loading and unavailable-backend states recover from actual requests', async ({ page }, info) => {
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  let first = true
  await page.route('**/api/dashboard/stats', async route => {
    if (first) { first = false; await gate; await route.abort('failed') }
    else await route.continue()
  })
  await page.goto('/', { waitUntil: 'domcontentloaded' })
  try {
    await expect(page.getByRole('status', { name: 'Loading dashboard' })).toBeVisible()
    await screenshot(page, 'loading-' + info.project.name)
  } finally { release() }
  await expect(page.getByRole('alert')).toContainText('Unable to reach the backend')
  await screenshot(page, 'error-' + info.project.name)
  await page.getByRole('button', { name: 'Try again', exact: true }).click()
  await expect(page.locator('.kpi-card').filter({ hasText: 'Total leads' }).locator('strong')).toHaveText('0')
  await expect(page.getByRole('alert')).toHaveCount(0)
})
test('saving is disabled and success waits for backend confirmation', async ({ page }) => {
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  let posts = 0
  await page.route('**/api/leads', async route => {
    if (route.request().method() === 'POST') { posts += 1; await gate }
    await route.continue()
  })
  await page.goto('/leads?new=1')
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Full name').fill('Pending request browser check')
  await dialog.getByLabel('Phone number').fill('9876543210')
  await dialog.getByLabel('Property type').fill('Apartment')
  await dialog.getByLabel('Preferred location').fill('Guntur')
  try {
    await dialog.getByRole('button', { name: 'Create lead', exact: true }).click()
    await expect(dialog.getByRole('button', { name: 'Saving…', exact: true })).toBeDisabled()
    await expect(dialog.getByRole('button', { name: 'Close dialog' })).toBeDisabled()
    await page.keyboard.press('Escape')
    await expect(dialog).toBeVisible()
    await expect(page.getByText('Lead created successfully.', { exact: true })).toHaveCount(0)
    expect(await dialog.evaluate(element => element.contains(document.activeElement))).toBe(true)
  } finally { release() }
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.getByText('Lead created successfully.', { exact: true })).toBeVisible()
  expect(posts).toBe(1)
})
