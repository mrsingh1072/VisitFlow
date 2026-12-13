import { test, expect, api, screenshot } from './helpers'
import { spawnSync } from 'node:child_process'
import path from 'node:path'

function stdio(name: string, args: Record<string, unknown> = {}) {
  const result = spawnSync(process.env.VISITFLOW_E2E_PYTHON!,
    [path.resolve('../backend/tests/integration/stdio_browser_bridge.py')],
    { input: JSON.stringify({ name, arguments: args }), encoding: 'utf8', timeout: 20000,
      windowsHide: true, env: process.env })
  if (result.error || result.status !== 0) throw new Error(result.stderr || String(result.error))
  return JSON.parse(result.stdout)
}
// These are automated tool calls, not Claude natural-language test claims.
test('Desktop stdio command persists lead, visit and follow-up visible in actual frontend', async ({ page, request }, info) => {
  test.setTimeout(120000)
  const lead = stdio('create_lead', { name: 'Rahul Sharma stdio ' + info.project.name, phone: '9876543210',
    property_type: 'Apartment', preferred_location: 'Vijayawada', bedrooms: 2,
    budget: '5000000.00', status: 'Interested' })
  expect((await (await request.get(api + '/api/leads/' + lead.id)).json())).toEqual(lead)
  await page.goto('/leads')
  await expect(page.getByRole('link', { name: lead.name, exact: true })).toBeVisible()
  expect(stdio('list_leads', { status: 'Interested', preferred_location: 'Vijayawada' }).items).toEqual([lead])
  const changed = stdio('update_lead', { lead_id: lead.id, status: 'Contacted' })
  await page.reload()
  await expect(page.locator('tbody tr').filter({ hasText: lead.name }).locator('.badge')).toHaveText('Contacted')
  expect((await (await request.get(api + '/api/leads/' + lead.id)).json())).toEqual(changed)
  const visit = stdio('schedule_visit', { lead_id: lead.id, property_name: 'Stdio verification property',
    property_location: 'Vijayawada', visit_date: '2099-01-12', visit_time: '11:00' })
  expect((await (await request.get(api + '/api/visits/' + visit.id)).json())).toEqual(visit)
  await page.goto('/')
  await expect(page.locator('.kpi-card').filter({ hasText: 'Upcoming visits' }).locator('strong')).toHaveText('1')
  await expect(page.locator('a.agenda-item[href="/visits?visit=' + visit.id + '"]')).toContainText('Stdio verification property')
  const follow = stdio('create_followup', { lead_id: lead.id, title: 'Stdio call about property options',
    due_date: '2099-01-13T10:00:00+05:30' })
  expect(follow.due_date).toBe('2099-01-13T04:30:00Z')
  expect((await (await request.get(api + '/api/followups/' + follow.id)).json())).toEqual(follow)
  expect(stdio('list_followups', { lead_id: lead.id }).items).toEqual([follow])
  await page.goto('/follow-ups')
  await expect(page.locator('tbody tr').filter({ hasText: follow.title })).toContainText('10:00 am IST')
  await page.reload()
  await expect(page.locator('tbody tr').filter({ hasText: follow.title })).toContainText('13 Jan 2099')
  await screenshot(page, 'phase6-stdio-followup-' + info.project.name)
})
