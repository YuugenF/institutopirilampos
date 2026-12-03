import { createRequire } from 'node:module'
import { mkdir, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const requireModule = createRequire(import.meta.url)
const { chromium } = requireModule(process.env.PIRILAMPOS_PLAYWRIGHT || 'playwright-core')
const browser = await chromium.launch({
  executablePath: process.env.PIRILAMPOS_BROWSER || undefined,
  channel: process.env.PIRILAMPOS_BROWSER ? undefined : 'msedge',
  args: ['--disable-background-networking'],
})
const origin = 'https://institutopirilampos.org.br'
const out = resolve(import.meta.dirname, '../.qa/reference')
await mkdir(out, { recursive: true })
const tasks = [
  ['/galeria-de-fotos/galeria-1/', 'a[data-elementor-open-lightbox="yes"]'],
  ['/', '.ekit-video-popup'],
  ['/eixos-estrategicos/incentivo-a-reciclagem/', 'a[data-elementor-open-lightbox="yes"]'],
  ['/projetos_sociais/', null],
  ['/radio-sp/', null],
  ['/quero-doar/', null],
  ['/eixos_estrategicos/', null],
  ['/diretoria/', null],
]
const report = {}
try {
  for (const [path, trigger] of tasks) {
    const page = await browser.newPage({ viewport: { width: 1440, height: 950 } })
    const resources = new Set()
    const errors = []
    page.on('response', response => {
      if (response.url().startsWith(origin) && response.status() < 400) resources.add(response.url())
    })
    page.on('pageerror', error => errors.push(error.message))
    try {
      const response = await page.goto(origin + path, { waitUntil: 'load', timeout: 20000 })
      if (trigger) {
        const target = page.locator(trigger).first()
        if (await target.count()) {
          await target.click({ timeout: 5000 })
          await page.locator('.elementor-lightbox, .mfp-wrap').first().waitFor({ timeout: 5000 })
        }
      }
      const details = await page.evaluate(() => ({
        title: document.title,
        gallery: document.querySelectorAll('.e-gallery-image').length,
        dialog: [...document.querySelectorAll('.elementor-lightbox, .mfp-wrap')].map(v => v.className),
        frames: [...document.querySelectorAll('iframe')].map(el => el.src),
        sliders: document.querySelectorAll('.slick-initialized,.swiper-initialized').length,
      }))
      report[path] = { status: response.status(), ...details, resources: [...resources], errors }
      if (path !== '/') await page.screenshot({ path: resolve(out, path.replaceAll('/', '_') + '.png') })
    } catch (error) {
      report[path] = { error: error.message, resources: [...resources], errors }
    } finally {
      await page.close()
      await writeFile(resolve(out, 'interaction.json'), JSON.stringify(report, null, 2))
    }
  }
} finally {
  await browser.close()
}
