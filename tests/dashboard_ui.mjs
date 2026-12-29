// Drives the built dashboard in the installed Chrome. Usage: node dashboard_ui.mjs <url> <screenshot folder>, expected values on stdin.
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'

const { chromium } = createRequire(new URL('../dashboard/package.json', import.meta.url))('playwright-core')
const [url, shots] = process.argv.slice(2)
const want = JSON.parse(readFileSync(0, 'utf8'))
const browser = await chromium.launch({ channel: 'chrome' })
const problems = []
const check = (what, expected, found) => {
  if (JSON.stringify(expected) !== JSON.stringify(found))
    problems.push(`${what}: expected ${JSON.stringify(expected)}, found ${JSON.stringify(found)}`)
}

async function open(hash) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } })
  page.setDefaultTimeout(5000)
  page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) problems.push(`${hash}: console: ${m.text()}`) })
  page.on('pageerror', (e) => problems.push(`${hash}: ${e.message}`))
  await page.goto(`${url}/${hash}`)
  await page.locator('h1').waitFor()
  await page.evaluate(() => document.fonts.ready)
  return page
}
const values = (page) => page.locator('[data-metric]').evaluateAll((cards) =>
  Object.fromEntries(cards.map((c) => [c.dataset.metric, c.querySelector('[data-value]').textContent])))
const statuses = (page) => page.locator('[data-metric]').evaluateAll((cards) =>
  Object.fromEntries(cards.map((c) => [c.dataset.metric, c.querySelector('[data-slot=badge]')?.textContent ?? null])))
const pick = async (page, label, option) => {
  await page.getByLabel(label, { exact: true }).click()
  await page.getByRole('option', { name: option, exact: true }).click()
  await page.getByRole('listbox').waitFor({ state: 'detached' })
}
const filterButton = (page) => page.getByRole('button', { name: /^Filters/ })
const openFilters = async (page) => {
  if ((await filterButton(page).getAttribute('aria-expanded')) !== 'true') await filterButton(page).click()
}
const closeFilters = async (page) => {
  await page.keyboard.press('Escape')
  await page.getByRole('dialog').waitFor({ state: 'detached' })
}
const pickFilter = async (page, label, option) => {
  await openFilters(page)
  await pick(page, label, option)
}
const pickers = async (page) => [await page.getByLabel('Month', { exact: true }).textContent(), await page.getByLabel('Year', { exact: true }).textContent()]
const offered = async (page, label) => {
  await page.getByLabel(label, { exact: true }).click()
  const all = await page.getByRole('option').allTextContents()
  await page.keyboard.press('Escape')
  await page.getByRole('listbox').waitFor({ state: 'detached' })
  return [all.length, all[0], all.at(-1)]
}
// Waits for the heading, because the page changes just after the address does.
const at = async (page, heading, what) => {
  const h1 = page.locator('h1')
  await h1.filter({ hasText: heading }).waitFor().catch(async () => check(what, heading, await h1.textContent()))
}
async function layout(page, name) {
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
  if (wide > 0) problems.push(`${name}: ${wide}px wider than the window`)
  const clipped = await page.evaluate(() => [...document.querySelectorAll('main *, header *')]
    .filter((e) => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX === 'hidden' && !e.matches('.sr-only'))
    .map((e) => e.textContent.slice(0, 40)))
  check(`${name}: clipped text`, [], clipped)
  const outside = await page.evaluate(() => [...document.querySelectorAll('svg.recharts-surface')].flatMap((s) => {
    const box = s.getBoundingClientRect()
    return [...s.querySelectorAll('text')].filter((t) => {
      const b = t.getBoundingClientRect()
      return b.left < box.left - 1 || b.right > box.right + 1 || b.top < box.top - 1 || b.bottom > box.bottom + 1
    }).map((t) => t.textContent)
  }))
  check(`${name}: chart labels outside their chart`, [], outside)
  const titles = await page.locator('[aria-label="Last 12 months"] h2').evaluateAll((h) => h.map((e) => Math.round(e.parentElement.getBoundingClientRect().height)))
  check(`${name}: breakdown titles and dates stay on one line`, true, titles.every((h) => h < 30))
  check(`${name}: footer`, 'Synthetic data. Targets are made up.', await page.locator('footer').textContent())
  const tops = await page.evaluate(() => [...document.querySelectorAll('[aria-label="Headline numbers"] [data-main] [data-value]')]
    .map((e) => { const b = e.getBoundingClientRect(); return Math.round(b.top + b.height / 2) }))
  check(`${name}: main headline values line up`, true, new Set(tops).size <= 1)
  await page.screenshot({ path: `${shots}/${name}.png`, fullPage: true, animations: 'disabled' })
}

const tests = {
  async overview() {
    const page = await open('')
    check('overview: opening values', want.overview, await values(page))
    check('overview: opening statuses', want.statuses, await statuses(page))
    const targets = await page.locator('[data-target]').allTextContents()
    check('overview: targets', want.targets, targets)
    check('overview: changes from last year', want.changes, await page.locator('[data-change]').allTextContents())
    check('overview: target lines', 6, await page.locator('.recharts-reference-line-line').count())
    await layout(page, 'overview')
    for (const [metric, heading] of Object.entries(want.pageOf)) {
      await page.locator(`[data-metric=${metric}]`).click()
      await at(page, heading, `overview: ${metric} card opens`)
      await page.goBack()
      await at(page, 'Overview, March 2024', `back from ${metric}`)
    }
  },

  async noData() {
    const page = await open('#/overview?month=2024-04')
    const v = await values(page)
    check('April 2024: supplier cards', ['No data', 'No data'], [v.supplierOnTime, v.spend])
    check('April 2024: revenue', want.aprilRevenue, v.revenue)
    check('April 2024: dials', { onTimeShipping: true, supplierOnTime: false }, await page.locator('[data-dial]').evaluateAll((dials) =>
      Object.fromEntries(dials.map((d) => [d.closest('[data-metric]').dataset.metric, !!d.querySelector('[data-arc]')]))))
    await layout(page, 'overview-april-2024')
    await page.getByRole('link', { name: 'Suppliers', exact: true }).click()
    await page.getByRole('heading', { level: 1, name: 'Suppliers' }).waitFor()
    check('suppliers April 2024: cards', Array(4).fill('No data'), Object.values(await values(page)))
    check('suppliers April 2024: breakdown tables and bars', 0, await page.locator('table, [data-bar]').count())
    await layout(page, 'suppliers-april-2024')
  },

  async months() {
    const page = await open('')
    await pick(page, 'Year', '2023')
    check('March 2023: overview', want.lastYear, await values(page))
    const boxes = []
    for (const name of ['Overview', 'Sales & margin', 'Orders & shipping', 'Suppliers']) {
      await page.getByRole('link', { name, exact: true }).click()
      await page.getByRole('heading', { level: 1, name }).waitFor()
      check(`${name}: month carries over`, ['March', '2023'], await pickers(page))
      check(`${name}: current menu item`, name, await page.locator('nav [aria-current=page]').textContent())
      const seen = await values(page)
      for (const [k, v] of Object.entries(seen)) if (k in want.lastYear) check(`${name}: ${k} matches the Overview`, want.lastYear[k], v)
      boxes.push(await page.evaluate(() => ['nav', '[data-slot=select-trigger]'].map((s) => {
        const b = document.querySelector(s).getBoundingClientRect()
        return [Math.round(b.left), Math.round(b.top)]
      })))
    }
    boxes.forEach((b) => check('menu and month picker stay in place', boxes[0], b))
    check('months offered in 2023', [12, 'January', 'December'], await offered(page, 'Month'))
    check('years offered', [2, '2023', '2024'], await offered(page, 'Year'))
    await pick(page, 'Month', 'November')
    await pick(page, 'Year', '2024')
    check('November 2023 to 2024: lands on August', ['August', '2024'], await pickers(page))
    await at(page, 'Suppliers, August 2024', 'November 2023 to 2024: page')
    check('months offered in 2024', [8, 'January', 'August'], await offered(page, 'Month'))
  },

  async keyboard() {
    const page = await open('')
    const until = async (test, key = 'Tab') => {
      for (let i = 0; i < 20; i++) {
        await page.keyboard.press(key)
        if (await page.evaluate(test)) return true
      }
      return false
    }
    check('keyboard: reaches the month picker', true, await until(() => document.activeElement.role === 'combobox'))
    await page.keyboard.press('Enter')
    await page.waitForFunction(() => document.activeElement.role === 'option')
    await page.keyboard.press('ArrowUp')
    await page.waitForFunction(() => document.activeElement.textContent === 'February')
    await page.keyboard.press('Enter')
    await at(page, 'Overview, February 2024', 'keyboard: month changed')
    await page.waitForFunction(() => document.activeElement.role === 'combobox')
    check('keyboard: reaches a card', true, await until(() => !!document.activeElement.closest('[data-metric]')))
    await page.keyboard.press('Enter')
    await page.getByRole('heading', { level: 1, name: 'Sales & margin, February 2024' }).waitFor()
    check('keyboard: focus moves to the new page', 'H1', await page.evaluate(() => document.activeElement.tagName))
    check('keyboard: reaches the filter button', true, await until(() => document.activeElement.ariaLabel === 'Filters', 'Shift+Tab'))
    await page.keyboard.press('Enter')
    await page.waitForFunction(() => document.activeElement.ariaLabel === 'Category')
    await page.keyboard.press('Enter')
    await page.waitForFunction(() => document.activeElement.role === 'option')
    await page.keyboard.press('ArrowDown')
    await page.waitForFunction(() => document.activeElement.role === 'option' && document.activeElement.textContent !== 'All categories')
    await page.keyboard.press('Enter')
    await page.waitForFunction(() => document.activeElement.ariaLabel === 'Category')
    await closeFilters(page)
    await page.waitForFunction(() => document.activeElement.ariaLabel === 'Filters, 1 on')
    const ring = () => page.locator('[data-metric=revenue]').evaluate((e) => getComputedStyle(e).boxShadow)
    const unfocused = await ring()
    check('keyboard: reaches a trend chart', true, await until(() => document.activeElement.matches('.recharts-surface')))
    check('keyboard: a focused trend chart is outlined', false, unfocused === (await ring()))
    await page.keyboard.press('ArrowRight')
    const tip = page.locator('.recharts-tooltip-wrapper').filter({ hasText: /20\d\d.*k/ })
    check('keyboard: trend chart shows its values', true, await tip.waitFor().then(() => true, () => false))
    await until(() => document.activeElement.matches('.recharts-surface')) // the second trend
    await page.keyboard.press('Tab')
    check('keyboard: next stop is the product table, not the bar chart', 'region', await page.evaluate(() => document.activeElement.role))
  },
}

tests.zeroRates = async () => {
  const page = await open('#/orders')
  for (const [label, option] of want.zero.filters) await pickFilter(page, label, option)
  await closeFilters(page)
  const bars = page.locator('[data-panel="Cancellation rate by country"]')
  check('no cancellations: value', ['0.0%'], await bars.locator('[data-bar-value]').allTextContents())
  check('no cancellations: bar is empty', [0], await bars.locator('[data-bar]').evaluateAll((b) => b.map((x) => x.getBoundingClientRect().width)))
  await layout(page, 'orders-zero')
}

// The filters sit behind one button in the header, so no page has an empty filter row.
tests.filterButton = async () => {
  const page = await open('')
  const cardTop = async () => Math.round((await page.locator('[data-metric]').first().boundingBox()).y)
  const navLeft = async () => Math.round((await page.locator('nav').boundingBox()).x)
  const [top, left] = [await cardTop(), await navLeft()]
  check('filters: no button on the Overview', 0, await filterButton(page).count())
  const targets = page.getByText('Targets are for the whole company, so they are hidden while a filter is on.')
  const purchases = page.getByText('Purchase order data is complete only up to March 2024.')
  for (const [key, name] of [['orders', 'Orders & shipping'], ['suppliers', 'Suppliers'], ['sales', 'Sales & margin']]) {
    await page.getByRole('link', { name, exact: true }).click()
    await at(page, name, `filters: ${key} opens`)
    check(`filters: ${key} cards start level with the Overview`, top, await cardTop())
  }
  const button = await filterButton(page).boundingBox()
  const month = await page.getByLabel('Month', { exact: true }).boundingBox()
  check('filters: button lines up with Month, on its left', [true, true, true],
    [button.y === month.y, button.height === month.height, button.x + button.width < month.x])
  check('filters: no note without a filter', 0, await targets.count())
  await pickFilter(page, 'Category', want.pages.sales.filters.find((f) => f.label === 'Category').option)
  check('filters: panel stays open after a choice', true, await page.getByRole('dialog').isVisible())
  check('filters: one on', 'Filters, 1 on', await filterButton(page).getAttribute('aria-label'))
  await page.screenshot({ path: `${shots}/sales-filter-panel.png`, animations: 'disabled' })
  await pick(page, 'Market segment', want.pages.sales.filters.find((f) => f.label === 'Market segment').option)
  await closeFilters(page)
  check('filters: two on', ['Filters, 2 on', '2'], [await filterButton(page).getAttribute('aria-label'), await filterButton(page).textContent()])
  check('filters: note while a filter is on', true, await targets.isVisible())
  check('filters: cards do not move when a filter is on', top, await cardTop())
  await pick(page, 'Month', 'February')
  await at(page, 'Sales & margin, February 2024', 'filters: month changes')
  check('filters: kept when the month changes', 'Filters, 2 on', await filterButton(page).getAttribute('aria-label'))
  await page.getByRole('link', { name: 'Orders & shipping', exact: true }).click()
  await at(page, 'Orders & shipping', 'filters: page changes')
  check('filters: cleared when the page changes', 'Filters', await filterButton(page).getAttribute('aria-label'))
  await page.goto(`${url}/#/suppliers?month=2023-09`) // September is the widest month name
  await at(page, 'Suppliers, September 2023', 'filters: September opens')
  check('filters: menu stays in place in September', left, await navLeft())
  check('filters: no purchase order note while the data is complete', 0, await purchases.count())
  await page.goto(`${url}/#/suppliers?month=2024-04`)
  await at(page, 'Suppliers, April 2024', 'filters: April opens')
  check('filters: purchase order note', true, await purchases.isVisible())
}

// The approved drafts, as facts, measured at 1280px wide.
tests.look = async () => {
  const page = await open('')
  const box = (selector) => page.locator(selector).boundingBox()
  const near = (what, a, b, by = 2) => { if (Math.abs(a - b) > by) problems.push(`look: ${what}: ${Math.round(a)} and ${Math.round(b)} should match`) }
  const name = page.getByText('Supply Chain Health', { exact: true })
  check('look: name', ['37.76px', '600'], await name.evaluate((e) => [getComputedStyle(e).fontSize, getComputedStyle(e).fontWeight]))
  check('look: font', true, await name.evaluate((e) => getComputedStyle(e).fontFamily.startsWith('"Red Hat Display Variable"')
    && [...document.fonts].some((f) => f.family.includes('Red Hat Display') && f.status === 'loaded')))
  check('look: page title is only for screen readers', true, (await box('h1')).width <= 1)
  const nav = await box('nav')
  near('menu centre and page centre', nav.x + nav.width / 2, 640)
  check('look: menu colours', ['rgb(27, 29, 31)', 'rgb(255, 255, 255)'], await page.evaluate(() =>
    ['nav', 'nav [aria-current=page]'].map((s) => getComputedStyle(document.querySelector(s)).backgroundColor)))
  const card = async (metric) => box(`[data-metric=${metric}]`)
  const [revenue, margin, cancel, spend, panel] = [await card('revenue'), await card('margin'), await card('cancellations'), await card('spend'), await box('[data-panel="On-time rates"]')]
  near('top of Revenue and Margin', revenue.y, margin.y)
  near('top of Revenue and On-time rates', revenue.y, panel.y)
  near('left of Revenue and Cancellation rate', revenue.x, cancel.x)
  near('top of Cancellation rate and Procurement spend', cancel.y, spend.y)
  near('bottom of On-time rates and Procurement spend', panel.y + panel.height, spend.y + spend.height)
  near('widths of Revenue and On-time rates', revenue.width, panel.width)
  check('look: On-time rates is right of Margin', true, panel.x > margin.x + margin.width)
  check('look: whole Overview fits in 860px', true, (await page.evaluate(() => document.documentElement.scrollHeight)) <= 860)
  const fills = await page.locator('[data-metric=revenue] .recharts-bar-rectangle path').evaluateAll((b) => b.map((x) => getComputedStyle(x).fill))
  check('look: only the selected month is black', [...Array(11).fill('rgb(195, 198, 202)'), 'rgb(17, 17, 17)'], fills)
  check('look: month letters', 'AMJJASONDJFM', (await page.locator('[data-metric=revenue] [data-month-letter]').allTextContents()).join(''))
  for (const [metric, value] of Object.entries(want.dials)) {
    const share = await page.locator(`[data-metric=${metric}] [data-arc]`).evaluate((c) =>
      parseFloat(getComputedStyle(c).strokeDasharray) / (2 * Math.PI * c.r.baseVal.value))
    near(`${metric} dial, % filled`, share * 100, value * 100, 0.1)
  }
  for (const [metric, months] of Object.entries(want.months)) {
    const heights = await page.locator(`[data-metric=${metric}] .recharts-bar-rectangle path`).evaluateAll((b) => b.map((x) => x.getBoundingClientRect().height))
    check(`look: ${metric} has 12 bars`, 12, heights.length)
    const top = months.indexOf(Math.max(...months))
    months.forEach((v, i) => near(`${metric} bar ${i + 1}, height in proportion to its value`, heights[i], (heights[top] * v) / months[top], 1))
  }
  const looks = () => page.evaluate(() => [...document.querySelectorAll('header *, main *')].map((e) => {
    const s = getComputedStyle(e)
    return s.color + s.backgroundColor + s.borderColor
  }).join())
  const light = await looks()
  await page.emulateMedia({ colorScheme: 'dark' })
  check('look: stays light when the computer is in dark mode', true, light === (await looks()))

  await page.goto(`${url}/#/sales`)
  await at(page, 'Sales & margin', 'look: sales opens')
  const [rev, discount, loss] = [await card('revenue'), await card('averageDiscount'), await card('lossOrders')]
  near('sales: top of Revenue and Average discount', rev.y, discount.y)
  near('sales: left of Average discount and Loss-making orders', discount.x, loss.x)
  near('sales: bottom of Revenue and Loss-making orders', rev.y + rev.height, loss.y + loss.height)
  const [bars, table] = [await box('[data-panel="Margin by category"]'), await box('[data-panel="Products by profit, lowest first"]')]
  near('sales: tops of the breakdowns', bars.y, table.y)
  check('sales: table is about twice as wide as the bars', true, Math.abs(table.width / bars.width - 2) < 0.1)
  const trend = page.locator('[data-metric=revenue] .recharts-surface')
  const area = await trend.boundingBox()
  const tip = page.locator('[data-metric=revenue] .recharts-tooltip-wrapper')
  for (const [i, x] of [area.width - 37, area.width - 6].entries()) {
    await page.mouse.move(area.x + x, area.y + area.height / 2)
    check(`sales: hover shows ${want.trend[i]}`, true, await tip.filter({ hasText: want.trend[i] }).waitFor().then(() => true, () => false))
  }
}

// The dashboard name grows with the window without pushing the menu off centre or the cards down.
tests.name = async () => {
  const page = await open('#/sales')
  for (const [width, size] of [[1280, 37.76], [1440, 42.48], [1889, 48]]) {
    await page.setViewportSize({ width, height: 922 })
    const found = await page.evaluate(() => {
      const box = (s) => document.querySelector(s).getBoundingClientRect()
      const [name, nav, header] = [box('header > span'), box('nav'), box('header')]
      return {
        size: Math.round(parseFloat(getComputedStyle(document.querySelector('header > span')).fontSize) * 100) / 100,
        centred: Math.abs(nav.left + nav.width / 2 - document.documentElement.clientWidth / 2) <= 2,
        clearOfMenu: name.right < nav.left,
        headerHeight: Math.round(header.height),
      }
    })
    check(`name at ${width}px`, { size, centred: true, clearOfMenu: true, headerHeight: 54 }, found)
  }
}

// Card headings grow with the window and never wrap.
tests.headings = async () => {
  for (const key of ['overview', 'sales', 'orders', 'suppliers']) {
    const page = await open(`#/${key}`)
    for (const [width, size] of [[1280, '16px'], [1440, '18px'], [1920, '20px']]) {
      await page.setViewportSize({ width, height: 900 })
      const found = await page.locator('main h2').evaluateAll((all) => all.map((h) => [h.textContent, getComputedStyle(h).fontSize, h.getBoundingClientRect().height < 30]))
      check(`headings ${key} at ${width}px: size, on one line`, found.map(([text]) => [text, size, true]), found)
      await layout(page, `headings-${key}-${width}`)
    }
  }
}

// A wide window has no empty strips at the sides.
tests.wide = async () => {
  for (const key of ['overview', 'sales', 'orders', 'suppliers']) {
    const page = await open(`#/${key}`)
    await page.setViewportSize({ width: 1920, height: 1000 })
    const margins = () => page.evaluate(() => ['header', 'main'].flatMap((s) => {
      const b = document.querySelector(s).getBoundingClientRect()
      return [Math.round(b.left), Math.round(document.documentElement.clientWidth - b.right)]
    }))
    check(`wide ${key}: side margins`, [28, 28, 28, 28], await margins())
    // Charts redraw just after the window changes size.
    const widened = await page.waitForFunction(() => {
      const bars = [...document.querySelectorAll('.recharts-bar-rectangle path')]
      return bars.length > 0 && bars.every((b) => b.getBoundingClientRect().width > 15)
    }).then(() => true, () => false)
    check(`wide ${key}: trend bars widen with the card`, true, widened)
    await layout(page, `wide-${key}`)
  }
}

// A tall window has no empty bands inside the cards: charts, dials and tables take the spare height.
tests.fill = async () => {
  const page = await open('')
  const gaps = () => page.evaluate(() => {
    const box = (e) => e.getBoundingClientRect()
    const bad = []
    for (const card of document.querySelectorAll('main [data-metric]')) {
      const [heading, row, chart] = [...card.children].map(box)
      const svg = box(card.querySelector('.recharts-surface'))
      const found = { headingToValue: row.top - heading.bottom, valueToChart: chart.top - row.bottom, chartBeyondBars: chart.height - svg.height }
      for (const [k, v] of Object.entries(found)) if (Math.abs(v) > 20) bad.push(`${card.dataset.metric} ${k} ${Math.round(v)}px`)
    }
    return bad
  })
  for (const [width, height, dial] of [[1280, 800, 136], [1889, 922, 170], [1920, 1080, 195], [1889, 1300, 195]]) {
    await page.setViewportSize({ width, height })
    await page.waitForTimeout(400) // charts redraw just after the window changes size
    check(`fill overview ${width}x${height}: empty bands`, [], await gaps())
    const dials = await page.locator('[data-dial]').evaluateAll((d) => d.map((e) => e.getBoundingClientRect().width))
    check(`fill overview ${width}x${height}: dials at least ${dial}px wide`, true, dials.length === 2 && dials.every((w) => w >= dial - 1))
    if (height > 860) check(`fill overview ${width}x${height}: page height, so no scrolling`, height, await page.evaluate(() => document.documentElement.scrollHeight))
    await layout(page, `fill-overview-${width}x${height}`)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.waitForTimeout(400)
  check('fill overview: shrinks back with the window', true, (await page.evaluate(() => document.documentElement.scrollHeight)) <= 860)

  for (const [key, title] of [['sales', 'Products by profit, lowest first'], ['suppliers', 'Suppliers by on-time rate, lowest first']]) {
    await page.goto(`${url}/#/${key}`)
    await page.setViewportSize({ width: 1889, height: 1000 })
    const below = await page.locator(`[data-panel="${title}"]`).evaluate((p) => {
      const table = p.querySelector('[role=region]').getBoundingClientRect()
      const next = p.querySelector('[role=region]').nextElementSibling?.getBoundingClientRect().top
      return (next ?? p.getBoundingClientRect().bottom) - table.bottom
    })
    check(`fill ${key}: table reaches the bottom of its card`, true, below <= 24)
    await layout(page, `fill-${key}`)
  }
}

for (const [key, page_] of Object.entries(want.pages)) {
  tests[key] = async () => {
    const page = await open(`#/${key}`)
    check(`${key}: values`, page_.values, await values(page))
    check(`${key}: target lines`, 2, await page.locator('.recharts-reference-line-line').count())
    const rows = page.locator('tbody tr')
    if (page_.firstRow) check(`${key}: first table row`, page_.firstRow, await rows.first().locator('td').allTextContents())
    if (page_.few) {
      const few = await rows.evaluateAll((trs) => trs.filter((r) => r.textContent.includes('few orders')).length)
      check(`${key}: suppliers marked few orders`, page_.few, few)
    }
    const bars = async () => page.locator('[data-panel]').evaluateAll((panels) => Object.fromEntries(panels
      .map((p) => [p.dataset.panel, [...p.querySelectorAll('[data-bar-value]')].map((t) => t.textContent)])
      .filter(([, labels]) => labels.length)))
    check(`${key}: breakdowns`, page_.bars, await bars())
    await layout(page, key)
    for (const f of page_.filters) {
      await pickFilter(page, f.label, f.option)
      await closeFilters(page)
      check(`${key}, ${f.option}: values`, f.values, await values(page))
      check(`${key}, ${f.option}: breakdowns`, f.bars, await bars())
      if (f.rows !== undefined) check(`${key}, ${f.option}: table rows`, f.rows, await rows.count())
      check(`${key}, ${f.option}: statuses hidden`, true, Object.values(await statuses(page)).every((s) => s === null))
      check(`${key}, ${f.option}: targets hidden`, 0,
        await page.locator('[data-target], .recharts-reference-line-line').count())
      if (f === page_.filters[0]) await layout(page, `${key}-filtered`)
      await openFilters(page)
      await page.getByRole('button', { name: 'Clear filters' }).click()
      check(`${key}: values after clearing ${f.option}`, page_.values, await values(page))
      check(`${key}: targets return after clearing ${f.option}`, 2, await page.locator('[data-target]').count())
    }
  }
}

await Promise.all(Object.entries(tests).map(([name, run]) => run().catch((e) => problems.push(`${name}: ${e.message.split('\n')[0]}`))))
await browser.close()
console.log(problems.join('\n'))
