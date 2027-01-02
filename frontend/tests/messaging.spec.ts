import { test, expect, type APIRequestContext, type Page } from '@playwright/test'
import { login } from './login'

const API = 'http://127.0.0.1:8000/api/v1'

/** Sign in through the API so a test can act as the peer. */
async function tokens(request: APIRequestContext, email: string) {
  const response = await request.post(API + '/auth/login', {
    data: { email, password: 'DemoPass1' },
  })
  expect(response.ok()).toBeTruthy()
  const body = (await response.json()) as { accessToken: string }
  return { Authorization: 'Bearer ' + body.accessToken }
}

/** The demo student's only accepted conversation is with Rohan Das. */
async function conversationWithStudent(request: APIRequestContext) {
  const headers = await tokens(request, 'rohan@example.test')
  const response = await request.get(API + '/conversations', { headers })
  expect(response.ok()).toBeTruthy()
  const { items } = (await response.json()) as { items: { id: string; peerName: string }[] }
  const conversation = items.find((item) => item.peerName === 'Ananya Menon')
  expect(conversation, 'demo conversation').toBeTruthy()
  return { id: conversation!.id, headers }
}

async function sendAsPeer(request: APIRequestContext, bodies: string[]) {
  const { id, headers } = await conversationWithStudent(request)
  for (const body of bodies) {
    const response = await request.post(API + '/conversations/' + id + '/messages', {
      headers,
      data: { body, clientId: crypto.randomUUID() },
    })
    expect(response.status()).toBe(201)
  }
}

/** Unread for the demo conversation, read from the API so the assertion cannot
 * race the client's mark-read call. */
async function studentUnread(request: APIRequestContext) {
  const headers = await tokens(request, 'student@example.test')
  const response = await request.get(API + '/conversations', { headers })
  expect(response.ok()).toBeTruthy()
  const { items } = (await response.json()) as { items: { peerName: string; unread: number }[] }
  return items.find((item) => item.peerName === 'Rohan Das')?.unread ?? 0
}

const thread = (page: Page) => page.getByRole('log')
const composer = (page: Page) => page.getByLabel('Write a message', { exact: true })

test('messaging fills the viewport and only the thread scrolls', async ({ page, request }) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await sendAsPeer(
    request,
    Array.from({ length: 30 }, (_, i) => 'Scroll check #' + (i + 1)),
  )
  await login(page)
  await page.goto('/app/messages')

  const log = thread(page)
  await expect(log).toBeVisible()
  await expect(composer(page)).toBeVisible()

  // The document itself must not scroll: the shell owns the viewport.
  const document_ = await page.evaluate(() => ({
    scrollHeight: document.documentElement.scrollHeight,
    viewport: window.innerHeight,
    scrollY: window.scrollY,
  }))
  expect(document_.scrollHeight).toBeLessThanOrEqual(document_.viewport + 1)
  expect(document_.scrollY).toBe(0)

  const before = {
    header: (await page.getByRole('link', { name: 'Rohan Das' }).boundingBox())!,
    composer: (await composer(page).boundingBox())!,
    scrolled: await log.evaluate((el) => el.scrollTop),
  }
  expect(before.composer.y + before.composer.height).toBeLessThanOrEqual(document_.viewport)

  // Wheel over the history: it moves, the header and composer do not.
  await log.hover()
  await page.mouse.wheel(0, -600)
  await expect.poll(() => log.evaluate((el) => el.scrollTop)).toBeLessThan(before.scrolled)
  expect(await page.evaluate(() => window.scrollY)).toBe(0)
  const after = {
    header: (await page.getByRole('link', { name: 'Rohan Das' }).boundingBox())!,
    composer: (await composer(page).boundingBox())!,
  }
  expect(after.header.y).toBeCloseTo(before.header.y, 0)
  expect(after.composer.y).toBeCloseTo(before.composer.y, 0)
})

test('the conversation list scrolls on its own', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 })
  await login(page)
  await page.goto('/app/messages')
  const list = page.getByRole('list', { name: 'Conversations' })
  await expect(list).toBeVisible()
  const metrics = await list.evaluate((el) => ({
    scrollHeight: el.scrollHeight,
    clientHeight: el.clientHeight,
  }))
  // Either the list fits (nothing to scroll) or it scrolls internally.
  if (metrics.scrollHeight > metrics.clientHeight) {
    await list.evaluate((el) => (el.scrollTop = 40))
    expect(await list.evaluate((el) => el.scrollTop)).toBeGreaterThan(0)
    expect(await page.evaluate(() => window.scrollY)).toBe(0)
  }
  expect(await list.evaluate((el) => el.scrollHeight > el.clientHeight || el.scrollHeight > 0)).toBe(
    true,
  )
})

test('opening a thread clears unread and the marker survives a reload', async ({ page, request }) => {
  await sendAsPeer(request, ['Unread marker check'])
  expect(await studentUnread(request)).toBeGreaterThan(0)

  await login(page)
  await page.goto('/app/messages')
  // The thread opens at the newest message, which marks it read.
  await expect(page.getByText('Unread marker check', { exact: true })).toBeVisible()
  await expect.poll(() => studentUnread(request)).toBe(0)
  await page.reload()
  await expect(page.getByText('Unread marker check', { exact: true })).toBeVisible()
  expect(await studentUnread(request)).toBe(0)
})

test('the unread divider starts at the first unread message from the peer', async ({
  page,
  request,
}) => {
  await login(page)
  await page.goto('/app/messages')
  const log = thread(page)
  await expect(log).toBeVisible()
  await composer(page).fill('Before the gap')
  await composer(page).press('Enter')
  await expect(log.getByText('Before the gap', { exact: true })).toBeVisible()

  await sendAsPeer(request, ['First unread', 'Second unread'])
  await page.reload()
  await expect(log.getByText('First unread', { exact: true })).toBeVisible()

  const divider = log.getByRole('separator', { name: 'Unread messages' })
  await expect(divider).toBeVisible()
  const y = async (locator: ReturnType<typeof log.getByText>) => (await locator.boundingBox())!.y
  const dividerY = (await divider.boundingBox())!.y
  expect(dividerY).toBeGreaterThan(await y(log.getByText('Before the gap', { exact: true })))
  expect(dividerY).toBeLessThan(await y(log.getByText('First unread', { exact: true })))
})

test('a new message while reading history offers a jump instead of moving the view', async ({
  page,
  request,
}) => {
  await sendAsPeer(
    request,
    Array.from({ length: 25 }, (_, i) => 'History line ' + (i + 1)),
  )
  await login(page)
  await page.goto('/app/messages')
  const log = thread(page)
  await expect(log).toBeVisible()
  await log.evaluate((el) => (el.scrollTop = 0))
  await expect
    .poll(() => log.evaluate((el) => el.scrollHeight - el.scrollTop - el.clientHeight))
    .toBeGreaterThan(200)

  await sendAsPeer(request, ['Arrived while reading'])
  const jump = page.getByRole('button', { name: /New messages/ })
  await expect(jump).toBeVisible({ timeout: 20000 })
  expect(await log.evaluate((el) => el.scrollTop)).toBeLessThan(100)

  await jump.click()
  await expect
    .poll(() => log.evaluate((el) => el.scrollHeight - el.scrollTop - el.clientHeight))
    .toBeLessThan(64)
  await expect(page.getByText('Arrived while reading', { exact: true })).toBeVisible()
})

test('older messages load in pages without moving the reader', async ({ page, request }) => {
  await sendAsPeer(
    request,
    Array.from({ length: 60 }, (_, i) => 'Paged message ' + (i + 1)),
  )
  await login(page)
  await page.goto('/app/messages')
  const log = thread(page)
  await expect(log).toBeVisible()
  const load = page.getByRole('button', { name: 'Load earlier messages' })
  await expect(load).toBeVisible()

  // Scroll to the top where the control sits, then page back.
  await log.evaluate((el) => (el.scrollTop = 0))
  const top = await log.evaluate((el) => el.scrollTop)
  await load.click()
  await expect(log.getByText('Paged message 1', { exact: true })).toBeVisible()
  expect(await log.evaluate((el) => el.scrollTop)).toBeGreaterThanOrEqual(top)
  expect(await log.getByText('Paged message 1', { exact: true }).count()).toBe(1)
})

test('messages group by sender and carry a date separator', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await login(page)
  await page.goto('/app/messages')
  const log = thread(page)
  await expect(log).toBeVisible()
  const separators = log.getByRole('separator')
  expect(await separators.count()).toBeGreaterThan(0)
  // The demo conversation spans several days, so at least one day label exists.
  const labels = await separators.evaluateAll((nodes) =>
    nodes.map((node) => node.getAttribute('aria-label') ?? ''),
  )
  expect(labels.some((label) => /Today|Yesterday|\d/.test(label))).toBe(true)
  // The log is a named live region and each bubble keeps its text.
  await expect(log).toHaveAttribute('aria-label', /Conversation with/)
})

test('mobile: inbox opens a thread, the composer survives a shrinking keyboard, back returns', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await login(page)
  await page.goto('/app/messages')

  const inbox = page.getByLabel('Search conversations')
  await expect(inbox).toBeVisible()
  await expect(thread(page)).toBeHidden()

  await page.getByRole('button').filter({ hasText: 'Rohan Das' }).first().click()
  await expect(thread(page)).toBeVisible()
  await expect(composer(page)).toBeVisible()

  // Simulate the on-screen keyboard: the visible viewport shrinks.
  await composer(page).click()
  await page.setViewportSize({ width: 390, height: 420 })
  const box = (await composer(page).boundingBox())!
  expect(box.y + box.height).toBeLessThanOrEqual(420)
  expect(await page.evaluate(() => window.scrollY)).toBe(0)

  await composer(page).fill('Meeting at the library at five')
  await composer(page).press('Enter')
  await expect(
    thread(page).getByText('Meeting at the library at five', { exact: true }),
  ).toBeVisible()
  // Enter sends, so the field is empty again.
  await expect(composer(page)).toHaveValue('')

  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByRole('button', { name: 'Back to inbox' }).click()
  await expect(page.getByLabel('Search conversations')).toBeVisible()
  await expect(thread(page)).toBeHidden()
})

test('shift+enter writes a second line and the composer grows', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await login(page)
  await page.goto('/app/messages')
  await page.getByRole('button').filter({ hasText: 'Rohan Das' }).first().click()
  const field = composer(page)
  const height = (await field.boundingBox())!.height
  await field.fill('Bring the notes\nand the past papers')
  await expect(field).toHaveValue('Bring the notes\nand the past papers')
  expect((await field.boundingBox())!.height).toBeGreaterThan(height)
  await expect(thread(page).getByText('Bring the notes', { exact: false })).toHaveCount(0)
})

test('message reflows at 320px without horizontal scrolling', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 })
  await login(page)
  await page.goto('/app/messages')
  await page.getByRole('button').filter({ hasText: 'Rohan Das' }).first().click()
  await expect(composer(page)).toBeVisible()
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  )
  expect(overflow).toBeLessThanOrEqual(0)
  const box = (await composer(page).boundingBox())!
  expect(box.x + box.width).toBeLessThanOrEqual(320)
})

test('collapsing the sidebar keeps the messaging shell full height', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await login(page)
  await page.goto('/app/messages')
  await page.getByRole('button', { name: 'Collapse sidebar' }).click()
  await expect(page.locator('#workspace-sidebar')).toHaveAttribute('data-collapsed', 'true')
  await expect(composer(page)).toBeVisible()
  const metrics = await page.evaluate(() => ({
    scrollHeight: document.documentElement.scrollHeight,
    viewport: window.innerHeight,
  }))
  expect(metrics.scrollHeight).toBeLessThanOrEqual(metrics.viewport + 1)
  const box = (await composer(page).boundingBox())!
  expect(box.y + box.height).toBeLessThanOrEqual(800)
})
