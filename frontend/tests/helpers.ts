import { test as base, expect } from '@playwright/test'
import type { Page } from '@playwright/test'
import path from 'node:path'
import fs from 'node:fs'
import { randomUUID } from 'node:crypto'
export const api = process.env.VISITFLOW_E2E_API_URL!
export const artifacts = process.env.VISITFLOW_E2E_ARTIFACTS || path.resolve('test-results')
export const test = base.extend<{ monitor: void; authenticated: boolean }>({
  authenticated: [true, { option: true }],
  monitor: [async ({ page, request, context, authenticated }, use, info) => {
    const errors: string[] = []
    const all: string[] = []
    page.on('pageerror', error => errors.push(error.message))
    page.on('console', message => {
      if (message.type() === 'warning' || message.type() === 'error') all.push(message.type() + ': ' + message.text())
      if (message.type() === 'error') {
        const handledConflict = message.text().includes('409') || message.text().includes('401') || (info.title.includes('authentication') && message.text().includes('404'))
        const intentionalOutage = info.title.includes('unavailable') && message.text().includes('net::ERR_FAILED')
        if (!handledConflict && !intentionalOutage) errors.push(message.text())
      }
    })
    if (authenticated) {
      const response = await request.post(api + '/api/auth/register', { data: {
        name: 'Browser verification account', email: 'browser-' + randomUUID() + '@example.com',
        password: 'Isolated browser password ' + randomUUID(),
      } })
      expect(response.status()).toBe(201)
      await context.addCookies((await request.storageState()).cookies)
      const token = await request.post(api + '/api/auth/mcp-token')
      expect(token.status()).toBe(201)
      process.env.MCP_TOKEN = (await token.json()).token
    }
    await use()
    await info.attach('browser-console', { body: JSON.stringify(all, null, 2), contentType: 'application/json' })
    // The config/runner guard guarantees that this is only disposable test data.
    for (const resource of ['visits', 'followups', 'leads']) {
      const response = await request.get(api + '/api/' + resource + '?page_size=100')
      if (response.ok()) for (const item of (await response.json()).items) await request.delete(api + '/api/' + resource + '/' + item.id)
    }
    expect(errors, 'Unexpected browser errors').toEqual([])
  }, { auto: true }],
})
export { expect }
export async function screenshot(page: Page, name: string) {
  fs.mkdirSync(artifacts, { recursive: true })
  await page.screenshot({ path: path.join(artifacts, name + '.png'), fullPage: true })
}
export async function noOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), 'Viewport has horizontal overflow').toBe(true)
}
