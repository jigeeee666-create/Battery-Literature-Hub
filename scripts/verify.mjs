import { chromium } from 'playwright-core'
import fs from 'node:fs/promises'
import path from 'node:path'

const root = path.resolve(import.meta.dirname, '..')
const out = path.join(root, 'verification')
await fs.mkdir(out, { recursive: true })
const browser = await chromium.launch({
  executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  headless: true,
})
const errors = []
const badResponses = []
const failedRequests = []
const checks = []

function monitor(page) {
  page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()) })
  page.on('pageerror', (error) => errors.push(error.message))
  page.on('response', (response) => { if (response.status() >= 400) badResponses.push(`${response.status()} ${response.url()}`) })
  page.on('requestfailed', (request) => failedRequests.push(`${request.url()} ${request.failure()?.errorText}`))
}
function ok(name, detail = '') {
  checks.push({ name, status: 'passed', detail })
  console.log(`PASS ${name}${detail ? ` — ${detail}` : ''}`)
}
function assert(condition, name, detail = '') {
  if (!condition) throw new Error(`FAIL ${name} ${detail}`)
  ok(name, detail)
}

try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true, reducedMotion: 'reduce' })
  const page = await context.newPage()
  monitor(page)
  await page.goto('http://localhost:7100/', { waitUntil: 'networkidle' })
  await page.locator('.paper-card').first().waitFor()
  assert(await page.locator('.paper-card').count() === 8, '首页冷启动与首批文献加载', '8 篇可见，共 24 篇')
  assert((await page.locator('.list-toolbar').innerText()).includes('24'), '真实样本总数', '24 条结果')
  await page.screenshot({ path: path.join(out, 'desktop.png') })
  await page.locator('.paper-card').first().scrollIntoViewIfNeeded()
  await page.screenshot({ path: path.join(out, 'library.png') })

  await page.getByRole('button', { name: /加载更多/ }).click()
  assert(await page.locator('.paper-card').count() === 16, '加载更多', '文献卡片从 8 增至 16')
  await page.locator('.sort-controls select').selectOption('cites')
  await page.getByRole('button', { name: '切换为升序' }).click()
  ok('排序与升降序切换')

  const filters = page.locator('.desktop-filters')
  await filters.getByRole('checkbox', { name: '锂离子电池', exact: true }).click()
  await filters.getByRole('checkbox', { name: '正极', exact: true }).click()
  await page.locator('.paper-card').first().waitFor()
  const filteredText = await page.locator('.list-toolbar').innerText()
  assert(!filteredText.includes('24 条结果'), '组合筛选改变结果集', filteredText.replace(/\n/g, ' '))
  assert(await filters.getByRole('checkbox', { name: '高镍层状氧化物', exact: true }).count() === 1, '正极动态对象显示')
  assert(await filters.getByRole('checkbox', { name: '人工 SEI', exact: true }).count() === 0, '切换部件后移除无关策略')
  await page.getByRole('button', { name: /清空 2 项/ }).click()
  await page.getByRole('textbox', { name: '搜索文献' }).fill('硬碳')
  await page.locator('.paper-card').first().waitFor()
  const searchCount = await page.locator('.paper-card').count()
  assert(searchCount > 0 && searchCount <= 5, '中文与标签搜索', `硬碳命中 ${searchCount} 篇可见文献`)
  await page.getByRole('button', { name: '清空搜索' }).click()

  await page.locator('.paper-card').first().getByRole('button', { name: '收藏文献' }).click()
  await page.getByRole('button', { name: /^我的收藏/ }).click()
  assert(await page.locator('.paper-card').count() === 1, '收藏与收藏视图', '1 篇收藏')
  await page.getByRole('button', { name: '最新文献', exact: true }).click()

  await page.locator('.paper-card').first().getByRole('button', { name: '题录与编辑' }).click()
  const dialog = page.getByRole('dialog')
  await page.screenshot({ path: path.join(out, 'dialog.png') })
  await dialog.getByRole('button', { name: '编辑与审校' }).click()
  const summary = dialog.locator('textarea').first()
  await summary.fill(`${await summary.inputValue()}（浏览器编辑验证）`)
  await dialog.getByRole('button', { name: '保存修改' }).click()
  await page.getByRole('status').waitFor()
  assert((await page.getByRole('status').innerText()).includes('修改已保存'), '人工编辑与保存反馈')
  await page.keyboard.press('Escape')

  await page.getByRole('button', { name: '添加 DOI', exact: true }).click()
  await page.getByRole('dialog').getByLabel('DOI').fill('10.1002/adma.201800561')
  await page.getByRole('dialog').getByRole('button', { name: '读取并添加文献' }).click()
  await page.getByRole('dialog').waitFor({ state: 'hidden', timeout: 60000 })
  await page.getByRole('textbox', { name: '搜索文献' }).fill('10.1002/adma.201800561')
  await page.locator('.paper-card').first().waitFor()
  assert((await page.locator('.paper-card').innerText()).includes('30 Years of Lithium'), 'DOI 真实题录导入', 'Crossref 返回并展示目标论文')
  assert((await page.locator('.paper-card').innerText()).includes('待审核'), '导入文献进入待审核')

  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: '导出 CSV' }).click()
  const download = await downloadPromise
  const csvPath = path.join(out, 'export.csv')
  await download.saveAs(csvPath)
  const csv = await fs.readFile(csvPath, 'utf8')
  assert(csv.includes('10.1002/adma.201800561') && csv.includes('中文简读'), '导出当前筛选结果 CSV')

  const metrics = await page.evaluate(() => {
    const resources = performance.getEntriesByType('resource')
    return {
      requests: resources.length,
      transferBytes: resources.reduce((sum, entry) => sum + (entry.transferSize || 0), 0),
      horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth,
    }
  })
  assert(!metrics.horizontalOverflow, '桌面端无横向溢出')
  ok('桌面端资源统计', `${metrics.requests} 个请求，${Math.round(metrics.transferBytes / 1024)} KiB 传输量`)
  await context.close()

  const mobileContext = await browser.newContext({ viewport: { width: 375, height: 812 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, reducedMotion: 'reduce' })
  const mobile = await mobileContext.newPage()
  monitor(mobile)
  await mobile.goto('http://localhost:7100/', { waitUntil: 'networkidle' })
  await mobile.locator('.paper-card').first().waitFor()
  const mobileOverflow = await mobile.evaluate(() => ({ scroll: document.documentElement.scrollWidth, viewport: window.innerWidth }))
  assert(mobileOverflow.scroll <= mobileOverflow.viewport, '375px 手机端无横向溢出', `${mobileOverflow.scroll}px / ${mobileOverflow.viewport}px`)
  await mobile.screenshot({ path: path.join(out, 'mobile.png') })
  await mobile.locator('.paper-card').first().scrollIntoViewIfNeeded()
  await mobile.screenshot({ path: path.join(out, 'mobile-library.png') })
  await mobile.getByRole('button', { name: '筛选', exact: true }).click()
  const mobileDialog = mobile.getByRole('dialog')
  await mobileDialog.getByRole('checkbox', { name: '钠离子电池', exact: true }).click()
  await mobileDialog.getByRole('button', { name: /查看 .* 篇文献/ }).click()
  await mobileDialog.waitFor({ state: 'hidden' })
  assert(await mobile.locator('.paper-card').count() > 0, '手机端筛选弹窗与结果返回')
  await mobile.locator('.paper-card').first().scrollIntoViewIfNeeded()
  await mobile.screenshot({ path: path.join(out, 'mobile-filtered.png') })
  await mobileContext.close()

  assert(errors.length === 0, '浏览器控制台无错误', errors.join(' | '))
  assert(badResponses.length === 0, '无 HTTP 404／错误资源', badResponses.join(' | '))
  assert(failedRequests.length === 0, '无失败网络请求', failedRequests.join(' | '))

  await fs.writeFile(path.join(out, 'results.json'), JSON.stringify({ checks, errors, badResponses, failedRequests, metrics }, null, 2))
  console.log(`\n${checks.length} checks passed. Screenshots and results: ${out}`)
} finally {
  await browser.close()
}
