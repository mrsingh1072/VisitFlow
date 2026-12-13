import { test, expect, api, noOverflow, screenshot } from './helpers'
import { spawnSync } from 'node:child_process'
import path from 'node:path'

// IST must remain correct even when the browser/system timezone is different.
test.use({ timezoneId: 'America/Los_Angeles' })
function mcp(name: string, args: Record<string, unknown> = {}) {
  const result = spawnSync(process.env.VISITFLOW_E2E_PYTHON!,
    [path.resolve('../backend/tests/integration/mcp_http_bridge.py')],
    { input: JSON.stringify({ name, arguments: args }), encoding: 'utf8', timeout: 20000,
      windowsHide: true, env: process.env })
  if (result.error || result.status !== 0) throw new Error(result.stderr || String(result.error))
  return JSON.parse(result.stdout)
}
const leadFields = { name: 'MCP shared enquiry', phone: '+919876543210',
  email: 'shared@example.com', budget: '5000000.25', property_type: 'Apartment',
  preferred_location: 'Vijayawada', bedrooms: 3, source: 'Integration', notes: 'Shared saved fields' }
const visitFields = { property_name: 'Shared visit', property_location: 'Guntur',
  visit_date: '2099-01-01', visit_time: '00:05:30', notes: 'IST wall clock' }
const followFields = { title: 'Shared follow-up', due_date: '2027-01-01T00:05:30+05:30', notes: 'Preserve seconds' }

test('REST, HTTP MCP, raw database and frontend agree on workflows A to G', async ({ page, request }, info) => {
  test.setTimeout(180000)
  const lead = mcp('create_lead', leadFields)
  expect((await (await request.get(api + '/api/leads/' + lead.id)).json())).toEqual(lead)
  for (const [key, value] of Object.entries(leadFields)) expect(lead[key]).toEqual(value)
  await page.goto('/leads')
  await expect(page.getByRole('link', { name: lead.name, exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'View ' + lead.name, exact: true }).click()
  await expect(page.getByRole('dialog')).toContainText('Shared saved fields')
  await expect(page.getByRole('dialog')).toContainText('Integration')
  const response = await request.post(api + '/api/leads', { data: { ...leadFields, name: 'REST shared enquiry', status: 'Contacted' } })
  expect(response.status()).toBe(201)
  const other = await response.json()
  expect(mcp('list_leads', { search: 'REST shared enquiry' }).items).toEqual([other])
  const changed = mcp('update_lead', { lead_id: lead.id, status: 'Interested', bedrooms: 4 })
  expect((await (await request.get(api + '/api/leads/' + lead.id)).json())).toEqual(changed)
  const patched = await request.patch(api + '/api/leads/' + lead.id, { data: { notes: 'Updated through REST', budget: '6500000.75' } })
  expect(patched.status()).toBe(200)
  expect(mcp('list_leads', { search: lead.name }).items).toEqual([await patched.json()])
  await page.reload()
  await expect(page.getByRole('dialog')).toContainText('Updated through REST')
  await page.getByRole('dialog').getByRole('button', { name: 'Close dialog' }).click()
  const visit = mcp('schedule_visit', { ...visitFields, lead_id: lead.id })
  expect((await (await request.get(api + '/api/visits/' + visit.id)).json())).toEqual(visit)
  await page.goto('/visits')
  const visitRow = page.locator('tbody tr').filter({ hasText: visit.property_name })
  await expect(visitRow).toContainText('1 Jan 2099')
  await expect(visitRow).toContainText(/12:05\s*am IST/i)
  await page.getByRole('button', { name: 'Edit ' + visit.property_name, exact: true }).click()
  const visitDialog = page.getByRole('dialog')
  await expect(visitDialog.getByLabel('Visit date')).toHaveValue('2099-01-01')
  await expect(visitDialog.getByLabel('Visit time (IST)')).toHaveValue('00:05:30')
  await visitDialog.getByLabel('Notes').fill('Notes-only visit edit preserves seconds')
  await visitDialog.getByRole('button', { name: 'Save changes', exact: true }).click()
  await expect(visitDialog).toHaveCount(0)
  await page.reload()
  const visitSaved = await (await request.get(api + '/api/visits/' + visit.id)).json()
  expect(visitSaved.visit_date).toBe('2099-01-01')
  expect(visitSaved.visit_time).toBe('00:05:30')
  expect(visitSaved.status).toBe('Scheduled')
  const visitPatched = await request.patch(api + '/api/visits/' + visit.id, { data: { status: 'Completed' } })
  expect(visitPatched.status()).toBe(200)
  expect(mcp('list_visits', { lead_id: lead.id }).items).toEqual([await visitPatched.json()])
  const follow = mcp('create_followup', { ...followFields, lead_id: lead.id })
  expect(follow.due_date).toBe('2026-12-31T18:35:30Z')
  expect((await (await request.get(api + '/api/followups/' + follow.id)).json())).toEqual(follow)
  const followPatched = await request.patch(api + '/api/followups/' + follow.id, { data: { status: 'Completed' } })
  expect(followPatched.status()).toBe(200)
  expect(mcp('list_followups', { lead_id: lead.id }).items).toEqual([await followPatched.json()])
  for (const status of ['New', 'Converted', 'Lost']) {
    const created = await request.post(api + '/api/leads', { data: { ...leadFields, name: 'Dashboard ' + status, status } })
    expect(created.status()).toBe(201)
  }
  const future = mcp('schedule_visit', { ...visitFields, lead_id: other.id, property_name: 'Future MCP visit' })
  mcp('update_visit', { visit_id: future.id, status: 'Rescheduled' })
  for (const status of ['Scheduled', 'Cancelled']) {
    expect((await request.post(api + '/api/visits', { data: {
      ...visitFields, lead_id: other.id, property_name: 'REST ' + status, status,
    } })).status()).toBe(201)
  }
  for (const status of ['Pending', 'Cancelled']) {
    expect((await request.post(api + '/api/followups', { data: {
      ...followFields, title: 'REST ' + status, lead_id: other.id, status,
    } })).status()).toBe(201)
  }
  const snapshot = mcp('database_snapshot')
  const stats = await (await request.get(api + '/api/dashboard/stats')).json()
  expect(Object.keys(snapshot.counts)).toHaveLength(12)
  for (const [key, value] of Object.entries(snapshot.counts)) expect(stats[key], key).toBe(value)
  expect(stats.recent_leads.map((item: { id: string }) => item.id).sort()).toEqual(snapshot.lead_ids.sort())
  await page.goto('/')
  const labels: Record<string, string> = { 'Total leads': 'total_leads', 'New leads': 'new_leads',
    'Interested leads': 'interested_leads', 'Converted leads': 'converted_leads',
    'Upcoming visits': 'upcoming_visits', 'Pending follow-ups': 'pending_followups' }
  for (const [label, key] of Object.entries(labels))
    await expect(page.locator('.kpi-card').filter({ hasText: label }).locator('strong')).toHaveText(String(stats[key]))
  await expect(page.getByRole('img', { name: /Lead status distribution/ })).toBeVisible()
  for (const upcoming of stats.upcoming_site_visits)
    await expect(page.locator('a.agenda-item[href="/visits?visit=' + upcoming.id + '"]')).toBeVisible()
  await noOverflow(page)
  await screenshot(page, 'phase5-consistency-' + info.project.name)
})

test('IST follow-up creation, reload and edit preserve intended time outside India timezone', async ({ page, request }, info) => {
  test.setTimeout(120000)
  const lead = mcp('create_lead', leadFields)
  const follow = mcp('create_followup', { ...followFields, lead_id: lead.id })
  await page.goto('/follow-ups')
  const row = page.locator('tbody tr').filter({ hasText: follow.title })
  await expect(row).toContainText('1 Jan 2027')
  await expect(row).toContainText(/12:05\s*am IST/i)
  await page.getByRole('button', { name: 'Edit ' + follow.title, exact: true }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog.getByLabel('Due date & time (IST)')).toHaveValue('2027-01-01T00:05')
  await dialog.getByLabel('Notes').fill('Notes-only edit keeps stored seconds')
  await dialog.getByRole('button', { name: 'Save changes', exact: true }).click()
  await expect(dialog).toHaveCount(0)
  const saved = await (await request.get(api + '/api/followups/' + follow.id)).json()
  expect(saved.due_date).toBe('2026-12-31T18:35:30Z')
  expect(mcp('list_followups', { lead_id: lead.id }).items).toEqual([saved])
  await page.locator('.page-actions').getByRole('button', { name: 'Create follow-up', exact: true }).click()
  await dialog.getByLabel('Search available leads').fill(lead.name)
  await dialog.getByRole('combobox', { name: 'Lead', exact: true }).selectOption(lead.id)
  const title = 'IST browser midnight ' + info.project.name
  await dialog.getByLabel('Title').fill(title)
  await dialog.getByLabel('Due date & time (IST)').fill('2099-01-01T00:10')
  const created = page.waitForResponse(r => r.url().endsWith('/api/followups') && r.request().method() === 'POST')
  await dialog.getByRole('button', { name: 'Create follow-up', exact: true }).click()
  const createdResponse = await created
  expect(createdResponse.status()).toBe(201)
  const record = await createdResponse.json()
  expect(record.due_date).toBe('2098-12-31T18:40:00Z')
  await expect(dialog).toHaveCount(0)
  await page.reload()
  const createdRow = page.locator('tbody tr').filter({ hasText: title })
  await expect(createdRow).toContainText('1 Jan 2099')
  await expect(createdRow).toContainText(/12:10\s*am IST/i)
  await page.getByRole('button', { name: 'Edit ' + title, exact: true }).click()
  await expect(dialog.getByLabel('Due date & time (IST)')).toHaveValue('2099-01-01T00:10')
  await dialog.getByLabel('Due date & time (IST)').fill('2099-01-01T23:55')
  await dialog.getByRole('button', { name: 'Save changes', exact: true }).click()
  await expect(dialog).toHaveCount(0)
  await page.reload()
  const updated = await (await request.get(api + '/api/followups/' + record.id)).json()
  expect(updated.due_date).toBe('2099-01-01T18:25:00Z')
  expect(mcp('list_followups', { lead_id: lead.id }).items.find((item: { id: string }) => item.id === record.id)).toEqual(updated)
  await expect(page.locator('tbody tr').filter({ hasText: title })).toContainText(/11:55\s*pm IST/i)
  await page.getByRole('button', { name: 'Edit ' + title, exact: true }).click()
  await expect(dialog.getByLabel('Due date & time (IST)')).toHaveValue('2099-01-01T23:55')
  await screenshot(page, 'phase5-ist-' + info.project.name)
})
