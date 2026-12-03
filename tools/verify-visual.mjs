import { createHash } from 'node:crypto'
import { createRequire } from 'node:module'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const base = process.argv[2] || 'http://127.0.0.1:8765'
const origin = 'https://institutopirilampos.org.br'
const root = resolve(import.meta.dirname, '..')
const output = resolve(root, '.qa/local')
const requireModule = createRequire(import.meta.url)
const { chromium } = requireModule(process.env.PIRILAMPOS_PLAYWRIGHT || 'playwright-core')
const browser = await chromium.launch({
  executablePath: process.env.PIRILAMPOS_BROWSER || undefined,
  channel: process.env.PIRILAMPOS_BROWSER ? undefined : 'msedge',
  args: ['--disable-background-networking'],
})
const viewport = { width: 1280, height: 800 }
const local = await browser.newContext({ viewport, serviceWorkers: 'block' })
const reference = await browser.newContext({ viewport, serviceWorkers: 'block' })
const readJson = async file => JSON.parse(await readFile(resolve(root, file), 'utf8'))
const { pages } = await readJson('src/content/routes.json')
const resources = new Map()
const statuses = await readJson('src/content/assets.json')
const report = process.argv.includes('--retry') ? await readJson('.qa/local/visual.json') : {}
const snapshots = Object.entries(pages).filter(([path]) =>
  !report[path] || report[path].error || report[path].percentage > 2)
for (const [manifest, folder] of [
  ['assets.json','assets'], ['runtime.json','runtime'], ['extra-assets.json','extra'], ['alternates.json','alternates'],
]) {
  const rows = await readJson('audit/' + manifest)
  for (const row of Array.isArray(rows) ? rows : Object.values(rows)) {
    if (row.status !== 200) continue
    const url = new URL(row.url)
    const path = url.pathname
    const value = { file: rawFile(row.url, folder), type: row.type }
    resources.set(path + url.search, value)
    if (!resources.has(path)) resources.set(path, value)
  }
}

function rawFile(url, group) {
  return resolve(root, 'audit', group, createHash('sha256').update(url).digest('hex').slice(0, 24))
}

await reference.route('**/*', async route => {
  const request = route.request()
  const url = new URL(request.url())
  if (url.origin !== origin || request.method() !== 'GET') return route.abort()
  const path = url.pathname + url.search
  if (request.isNavigationRequest() && pages[path]) {
    const body = await readFile(rawFile(pages[path].source, 'pages'))
    return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body })
  }
  const saved = resources.get(path) || resources.get(url.pathname)
  if (saved) {
    return route.fulfill({ status: 200, contentType: saved.type, body: await readFile(saved.file) })
  }
  return route.fulfill({ status: statuses.unavailable[url.pathname] || 404, body: '' })
})
await local.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort())

async function capture(page, url) {
  await page.goto(url, { waitUntil: 'load', timeout: 15000 })
  await page.evaluate(() => document.fonts.ready)
  const nav = page.locator('header .elementor-nav-menu--main .sub-arrow').first()
  if (await page.locator('header .elementor-nav-menu--main').count()) {
    await nav.waitFor({ state: 'attached', timeout: 4000 }).catch(() => {})
  }
  const gallery = page.locator('.e-gallery-image').first()
  if (await gallery.count()) {
    await page.waitForFunction(() => {
      const item = document.querySelector('.e-gallery-image')
      return getComputedStyle(item).backgroundImage !== 'none'
    }, undefined, { timeout: 4000 }).catch(() => {})
  }
  if (await page.locator('.mf-form-wrapper').count()) {
    await page.locator('form.metform-form-content').waitFor({ timeout: 5000 }).catch(() => {})
  }
  const image = await page.screenshot({
    animations: 'disabled', caret: 'hide', style: 'iframe { visibility: hidden !important }',
  })
  const geometry = await page.evaluate(() =>
    ['header', 'h1', 'main, .elementor-location-single, .elementor-location-archive, .mf-form-wrapper', 'footer']
      .map(selector => {
        const rect = document.querySelector(selector)?.getBoundingClientRect()
        return rect ? [rect.x, rect.y, rect.width, rect.height].map(value => Math.round(value)) : null
      }))
  return { image, geometry }
}

async function difference(page, first, second) {
  if (first.equals(second)) return 0
  return page.evaluate(async ([left, right]) => {
    async function rgba(png) {
      const bytes = Uint8Array.from(atob(png), char => char.charCodeAt(0))
      const bitmap = await createImageBitmap(new Blob([bytes], { type: 'image/png' }))
      const canvas = new OffscreenCanvas(bitmap.width, bitmap.height)
      const context = canvas.getContext('2d', { willReadFrequently: true })
      context.drawImage(bitmap, 0, 0)
      bitmap.close()
      return context.getImageData(0, 0, canvas.width, canvas.height).data
    }
    const [a, b] = await Promise.all([rgba(left), rgba(right)])
    let different = 0
    for (let pos = 0; pos < a.length; pos += 4) {
      if (Math.max(Math.abs(a[pos] - b[pos]), Math.abs(a[pos + 1] - b[pos + 1]), Math.abs(a[pos + 2] - b[pos + 2])) > 14) {
        different += 1
      }
    }
    return Math.round(10000 * different / (a.length / 4)) / 100
  }, [first.toString('base64'), second.toString('base64')])
}

let cursor = 0
await mkdir(output, { recursive: true })
try {
  await Promise.all(Array.from({ length: 4 }, async () => {
    const source = await reference.newPage()
    const reproduced = await local.newPage()
    try {
      while (cursor < snapshots.length) {
        const [path] = snapshots[cursor++]
        try {
          const captures = await Promise.allSettled([capture(source, origin + path), capture(reproduced, base + path)])
          const failures = captures.filter(result => result.status === 'rejected')
          if (failures.length) throw failures[0].reason
          const [first, second] = captures.map(result => result.value)
          const percentage = await difference(reproduced, first.image, second.image)
          report[path] = { percentage, recorded: first.geometry, local: second.geometry }
          if (percentage > 2) {
            const name = createHash('sha256').update(path).digest('hex').slice(0, 12)
            await writeFile(resolve(output, name + '-reference.png'), first.image)
            await writeFile(resolve(output, name + '-local.png'), second.image)
          }
        } catch (error) {
          report[path] = { error: error.message }
        }
        if (Object.keys(report).length % 25 === 0) console.log(Object.keys(report).length + ' comparações')
      }
    } finally {
      await source.close()
      await reproduced.close()
    }
  }))
} finally {
  await writeFile(resolve(output, 'visual.json'), JSON.stringify(report, null, 2))
  await browser.close()
}
console.log(JSON.stringify({
  pairs: Object.keys(report).length,
  identical: Object.values(report).filter(row => row.percentage === 0).length,
  near: Object.values(report).filter(row => row.percentage > 0 && row.percentage <= 2).length,
  different: Object.entries(report).filter(([, row]) => row.percentage > 2).map(([path, row]) => [path, row.percentage]),
  errors: Object.entries(report).filter(([, row]) => row.error),
}, null, 2))
