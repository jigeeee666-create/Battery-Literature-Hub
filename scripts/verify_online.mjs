import { chromium } from 'playwright-core'
import fs from 'node:fs/promises'
import path from 'node:path'

const root = path.resolve(import.meta.dirname, '..')
const out = path.join(root, 'verification')
await fs.mkdir(out, { recursive: true })
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
const errors = []
const badResponses = []
const failedRequests = []
page.on('console', message => { if (message.type() === 'error') errors.push(message.text()) })
page.on('pageerror', error => errors.push(error.stack || error.message))
page.on('response', response => { if (response.status() >= 400) badResponses.push(`${response.status()} ${response.url()}`) })
page.on('requestfailed', request => failedRequests.push(`${request.url()} ${request.failure()?.errorText}`))
await page.goto('https://jigeeee666-create.github.io/Battery-Literature-Hub/', { waitUntil: 'networkidle' })
await page.waitForTimeout(1500)
const result = {
  title: await page.title(),
  text: (await page.locator('body').innerText()).slice(0, 2500),
  cards: await page.locator('.paper-card').count(),
  errors,
  badResponses,
  failedRequests,
}
await page.screenshot({ path: path.join(out, 'online.png'), fullPage: true })
console.log(JSON.stringify(result, null, 2))
await browser.close()
if (!result.cards || errors.length || badResponses.length || failedRequests.length) process.exitCode = 1
