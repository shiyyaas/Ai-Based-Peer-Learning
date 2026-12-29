import { test, expect } from '@playwright/test'
import { login } from './login'
const routes = [
  '/',
  '/login',
  '/register',
  '/recover',
  '/app',
  '/app/onboarding',
  '/app/profile',
  '/app/peers',
  '/app/peers/maya',
  '/app/requests',
  '/app/messages',
  '/app/settings',
  '/app/education',
  '/app/education/preferences',
  '/app/education/institutions/bridge',
  '/app/education/programmes/cs',
  '/app/education/saved',
  '/privacy',
  '/admin',
  '/admin/catalogue',
  '/admin/catalogue/ai',
  '/admin/reports',
]
for (const width of [360, 768, 1280, 1440])
  test('22 routes at ' + width, async ({ page }) => {
    const errors: string[] = []
    page.on('pageerror', (err) => errors.push(err.message))
    page.on('response', (response) => {
      if (response.status() >= 400) errors.push(response.url())
    })
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(msg.text())
    })
    await page.setViewportSize({ width, height: 1024 })
    for (const [i, path] of routes.entries()) {
      if (i === 4 || i === 18) await login(page, i === 4 ? 'student' : 'admin')
      await page.goto(path)
      await expect(page.locator('h1')).toBeVisible()
      await page.evaluate(() => document.fonts.ready)
      await page.evaluate(() => Promise.all([...document.images].map((im) => im.decode())))
      expect(page.url()).toContain(path)
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
      expect.soft(overflow, path).toBeLessThanOrEqual(0)
      if (width === 1280)
        await page.screenshot({ path: 'test-results/views/' + i + '.png', fullPage: true })
    }
    expect(errors).toEqual([])
  })
