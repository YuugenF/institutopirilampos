import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const base = process.argv[2] || 'http://127.0.0.1:8765'
const root = resolve(import.meta.dirname, '..')
const out = resolve(root, '.qa/local')
await mkdir(out, { recursive: true })
const requireModule = createRequire(import.meta.url)
const { chromium } = requireModule(process.env.PIRILAMPOS_PLAYWRIGHT || 'playwright-core')
const browser = await chromium.launch({
  executablePath: process.env.PIRILAMPOS_BROWSER || undefined,
  channel: process.env.PIRILAMPOS_BROWSER ? undefined : 'msedge',
  args: ['--disable-background-networking'],
})
const context = await browser.newContext({ viewport: { width: 1440, height: 950 } })
const report = { pages: {}, responsive: {}, interactions: {} }

async function open(page, path) {
  const response = await page.goto(base + path, { waitUntil: 'load', timeout: 15000 })
  assert.equal(response.status(), 200, path)
}

async function test(name, run) {
  const page = await context.newPage()
  page.setDefaultTimeout(8000)
  try {
    await run(page)
    report.interactions[name] = 'ok'
  } catch (error) {
    report.interactions[name] = { error: error.message }
  } finally {
    await page.close()
    await writeFile(resolve(out, 'report.json'), JSON.stringify(report, null, 2))
  }
}

function observe(page) {
  const errors = new Set()
  page.on('pageerror', error => errors.add(error.message))
  page.on('console', message => {
    if (message.type() === 'error') errors.add(message.text())
  })
  page.on('response', response => {
    if (response.url().startsWith(base) && response.status() >= 400) {
      errors.add(`HTTP ${response.status()} ${response.url().slice(base.length)}`)
    }
  })
  return errors
}

try {
  const database = JSON.parse(await readFile(resolve(root, 'src/content/routes.json'), 'utf8'))
  const paths = Object.keys(database.pages)
  let cursor = 0
  await Promise.all(Array.from({ length: 6 }, async () => {
    const page = await context.newPage()
    const errors = observe(page)
    try {
      while (cursor < paths.length) {
        const path = paths[cursor++]
        errors.clear()
        try {
          await open(page, path)
          const details = await page.evaluate(() => ({
            title: document.title,
            headings: [...document.querySelectorAll('h1')].map(tag => tag.textContent.trim()),
            broken: [...document.images].filter(img => img.currentSrc && img.complete && !img.naturalWidth)
              .map(img => img.currentSrc),
          }))
          assert.equal(details.title, database.pages[path].title.replace(/\s+/g, ' ').trim())
          report.pages[path] = { ...details, errors: [...errors] }
        } catch (error) {
          report.pages[path] = { failure: error.message, errors: [...errors] }
        }
      }
    } finally {
      await page.close()
    }
  }))

  const representative = [
    ['home','/'], ['institucional','/quem-somos/'], ['galeria','/galeria_de_fotos/'],
    ['galeria-detalhe','/galeria-de-fotos/galeria-1/'], ['edital','/_editais/'], ['noticias','/noticias/'],
    ['transparencia','/transparencia/'], ['voluntario','/ser-voluntario/'],
    ['formulario','/metform-form/new-form-1725995058/'], ['imprensa','/sou-imprensa/'],
    ['doacao','/quero-doar/'], ['projeto','/projetos_sociais/'], ['busca','/?s=Pirilampos'],
    ['radio','/radio-sp/'],
  ]
  for (const [name, path] of representative) {
    const page = await context.newPage()
    const sizes = {}
    try {
      for (const width of [1440, 1280, 768, 390]) {
        await page.setViewportSize({ width, height: width === 390 ? 844 : 950 })
        await open(page, path)
        await page.evaluate(() => document.fonts.ready)
        if (await page.locator('.mf-form-wrapper').count()) {
          await page.locator('form.metform-form-content').waitFor({ timeout: 5000 })
        }
        if (await page.locator('.e-gallery-image').count()) {
          await page.waitForFunction(() => {
            const image = document.querySelector('.e-gallery-image')
            return getComputedStyle(image).backgroundImage !== 'none'
          }, undefined, { timeout: 5000 })
        }
        sizes[width] = await page.evaluate(() => {
          const media = [...document.images].filter(img => img.getBoundingClientRect().top < innerHeight)
          return {
            width: document.documentElement.scrollWidth,
            brokenAboveFold: media.filter(img => img.currentSrc && img.complete && !img.naturalWidth)
              .map(img => img.currentSrc),
          }
        })
        if (width === 1440 || width === 390) {
          await page.screenshot({ path: resolve(out, name + '-' + width + '.png') })
        }
      }
      report.responsive[path] = sizes
    } finally {
      await page.close()
    }
  }

  await test('submenu desktop', async page => {
    await open(page, '/')
    const nav = page.locator('header .elementor-nav-menu--main')
    const menu = nav.getByText('Institucional', { exact: true })
    await menu.locator('.sub-arrow').waitFor()
    await menu.hover()
    const link = nav.getByRole('link', { name: 'Quem Somos', exact: true })
    if (!(await link.isVisible())) await menu.click()
    await link.click()
    await page.waitForURL(base + '/quem-somos/')
  })

  await test('menu móvel', async page => {
    await page.setViewportSize({ width: 390, height: 844 })
    await open(page, '/')
    const menu = page.locator('header .elementor-menu-toggle').first()
    await menu.click()
    assert.equal(await menu.getAttribute('aria-expanded'), 'true')
    const nav = page.locator('header nav.elementor-nav-menu--dropdown')
    await nav.getByText('Institucional', { exact: true }).click()
    await nav.getByRole('link', { name: 'Diretoria', exact: true }).click()
    await page.waitForURL(base + '/diretoria/')
  })

  await test('carrossel inicial', async page => {
    await open(page, '/')
    const slider = page.locator('.jet-listing-grid__slider .slick-initialized').first()
    await slider.waitFor()
    const dot = slider.locator('.jet-slick-dots li').nth(1)
    await dot.click()
    await slider.locator('.slick-current[data-slick-index="1"]').waitFor({ state: 'attached' })
  })

  await test('busca, paginação e termo sem resultados', async page => {
    await open(page, '/?s=educa%C3%A7%C3%A3o')
    assert.match(await page.locator('h1').innerText(), /educação/i)
    assert.ok(await page.locator('main article').count())
    await page.locator('main .nav-next a').click()
    assert.match(page.url(), /\/page\/2\/\?s=/)
    await open(page, '/?s=zz-sem-resultado-zz')
    assert.equal(await page.locator('main article').count(), 0)
  })

  await test('galeria e fechamento com Escape', async page => {
    await open(page, '/galeria-de-fotos/galeria-1/')
    await page.locator('a[data-elementor-open-lightbox="yes"]').first().click()
    const dialog = page.locator('.elementor-lightbox').first()
    await dialog.waitFor()
    await page.keyboard.press('Escape')
    await dialog.waitFor({ state: 'hidden' })
  })

  await test('vídeo da página inicial', async page => {
    await open(page, '/')
    await page.locator('.ekit-video-popup').first().click()
    await page.locator('.mfp-wrap iframe').waitFor()
    assert.match(await page.locator('.mfp-wrap iframe').getAttribute('src'), /(?:youtube|vimeo)/)
  })

  await test('contadores e seleção de episódio da rádio', async page => {
    await open(page, '/')
    const counter = page.locator('.elementor-counter-number').first()
    await counter.scrollIntoViewIfNeeded()
    await page.waitForFunction(() => document.querySelector('.elementor-counter-number')?.textContent !== '0')
    await open(page, '/radio-sp/')
    const episode = page.locator('.jet-blog-playlist__item').nth(1)
    await episode.click()
    assert.match(await episode.getAttribute('class'), /jet-blog-active/)
    await page.locator('.jet-blog-playlist__canvas iframe[src*="FodzW-6jq-E"]').waitFor({ state: 'attached' })
  })

  await test('voluntariado, validação e envio indisponível', async page => {
    await open(page, '/ser-voluntario/')
    const form = page.locator('form.metform-form-content')
    await form.waitFor()
    const submit = form.locator('button[type=submit]')
    await submit.click()
    await form.getByText('Campo Obrigatório', { exact: true }).waitFor()
    await form.locator('[name=mf-nome]').fill('Teste local de validação')
    await form.locator('[name=mf-email]').fill('invalido')
    await submit.click()
    await form.getByText('Please enter a valid Email address', { exact: true }).waitFor()
    await form.locator('[name=mf-email]').fill('teste@example.invalid')
    await form.getByText('Manhã', { exact: true }).click()
    assert.ok(await form.locator('input[type=checkbox]').first().isChecked())
    assert.equal(await form.locator('input[type=checkbox]').count(), 4)
    await submit.click()
    await form.getByText(/envio de candidaturas está indisponível/i).waitFor()
  })

  await test('404 e proteção contra envios', async page => {
    assert.equal((await page.request.get(base + '/rota-que-nao-existe/')).status(), 404)
    assert.equal((await page.request.post(base + '/ser-voluntario/')).status(), 503)
  })

  await test('e-mail público e formulário autônomo', async page => {
    await open(page, '/instituto-pirilampos-abre-vaga-para-educadora-social-em-contexto-indigena/')
    await page.locator('main a[href^="mailto:"], .elementor-location-single a[href^="mailto:"]').first().waitFor()
    await open(page, '/metform-form/new-form-1725995058/')
    await page.locator('form.metform-form-content input[name="mf-nome"]').waitFor()
  })
} finally {
  await writeFile(resolve(out, 'report.json'), JSON.stringify(report, null, 2))
  await browser.close()
}

console.log(JSON.stringify({
  pages: Object.keys(report.pages).length,
  pageFailures: Object.values(report.pages).filter(data => data.failure).length,
  responsive: Object.keys(report.responsive).length,
  interactions: report.interactions,
}, null, 2))
