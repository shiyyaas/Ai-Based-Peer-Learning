import type { Page } from '@playwright/test'
export async function login(page: Page, role = 'student') {
  await page.goto('/login')
  await page.getByLabel('Email', { exact: true }).fill(role + '@example.test')
  await page.getByLabel('Password', { exact: true }).fill('DemoPass1')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await page.waitForURL(role === 'admin' ? '**/admin' : '**/app')
}
