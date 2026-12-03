import { createRequire } from 'node:module'
import { mkdir, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const requireModule = createRequire(import.meta.url)
const { chromium } = requireModule(process.env.PIRILAMPOS_PLAYWRIGHT || 'playwright-core')
const browser = await chromium.launch({
  executablePath: process.env.PIRILAMPOS_BROWSER || undefined,
  channel: process.env.PIRILAMPOS_BROWSER ? undefined : 'msedge',
  args: ['--no-first-run', '--disable-background-networking'],
})
const origin = 'https://institutopirilampos.org.br'
const out = resolve(import.meta.dirname, '../.qa/reference')
await mkdir(out, { recursive: true })

try {
  const entries = [
    ['home', '/'], ['institucional', '/quem-somos/'], ['galeria', '/galeria_de_fotos/'],
    ['edital', '/_editais/'], ['noticias', '/noticias/'], ['transparencia', '/transparencia/'],
    ['imprensa', '/sou-imprensa/'], ['voluntario', '/ser-voluntario/'],
    ['formulario', '/metform-form/new-form-1725995058/'], ['busca', '/?s=Pirilampos'],
  ]
  const report = {}
  for (const [name, path] of entries) {
    const page = await browser.newPage({ viewport: { width: 1440, height: 950 } })
    const resources = new Set()
    const errors = []
    page.on('response', response => {
      if (response.url().startsWith(origin) && response.status() < 400) resources.add(response.url())
    })
    page.on('pageerror', error => errors.push(error.message))
    try {
      const response = await page.goto(origin + path, { waitUntil: 'load', timeout: 30000 })
      await page.locator('header').first().waitFor({ timeout: 5000 }).catch(() => {})
      await page.evaluate(() => document.fonts.ready)
      const details = await page.evaluate(() => ({
        title: document.title,
        palette: getComputedStyle(document.body).cssText,
        nav: [...document.querySelectorAll('header nav a')].map(a => [a.textContent.trim(), a.getAttribute('href')]),
        forms: [...document.forms].map(form => ({
          action: form.action, method: form.method, role: form.getAttribute('role'),
          fields: [...form.elements].map(({ name, type, required }) => ({ name, type, required })),
        })),
        frames: [...document.querySelectorAll('iframe')].map(el => el.src),
        sliders: document.querySelectorAll('.slick-initialized,.swiper-initialized').length,
        styles: ['body','h1','h2','header','main','footer','.elementor-button'].map(selector => {
          const element = document.querySelector(selector)
          if (!element) return { selector }
          const style = getComputedStyle(element)
          return { selector, color: style.color, background: style.backgroundColor, font: style.fontFamily,
            size: style.fontSize, width: element.getBoundingClientRect().width, border: style.borderRadius }
        }),
      }))
      if (name === 'busca') await writeFile(resolve(out, 'search.html'), await page.content())
      report[name] = { status: response.status(), url: page.url(), ...details, resources: [...resources], errors }
      await page.screenshot({ path: resolve(out, name + '.png'), timeout: 12000 })
      if (name === 'home' || name === 'institucional') {
        await page.setViewportSize({ width: 390, height: 844 })
        await page.screenshot({ path: resolve(out, name + '-mobile.png'), timeout: 12000 })
      }
    } catch (error) {
      report[name] = { ...report[name], error: error.message, resources: [...resources], errors }
    } finally {
      await page.close()
      await writeFile(resolve(out, 'inspection.json'), JSON.stringify(report, null, 2))
    }
  }
} finally {
  await browser.close()
}
