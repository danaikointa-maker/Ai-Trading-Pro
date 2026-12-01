import test from 'node:test'
import assert from 'node:assert/strict'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { createSSRApp } from 'vue'
import { renderToString } from '@vue/server-renderer'
import { createServer } from 'vite'

const ROOT = fileURLToPath(new URL('..', import.meta.url))

test('Lens panel renders collapsed, read-only, and announces its empty state', async () => {
  const vite = await createServer({
    root: ROOT,
    configFile: resolve(ROOT, 'vite.config.js'),
    appType: 'custom',
    logLevel: 'silent',
    server: { middlewareMode: true },
  })

  const previousWindow = globalThis.window
  const previousLocalStorage = globalThis.localStorage
  globalThis.localStorage = {
    getItem: () => null,
    setItem: () => {},
    removeItem: () => {},
  }
  globalThis.window = { addEventListener: () => {} }

  try {
    const { default: TradingViewLensPanel } = await vite.ssrLoadModule(
      '/src/components/TradingViewLensPanel.vue',
    )
    const html = await renderToString(createSSRApp(TradingViewLensPanel))
    const details = html.match(/<details\b[^>]*>/)?.[0] || ''

    assert.match(details, /aria-label="TradingView Lens ข้อมูลประกอบแบบอ่านอย่างเดียว"/)
    assert.doesNotMatch(details, /\sopen(?:=|\s|>)/)
    assert.match(html, /<summary/)
    assert.match(html, /อ่านอย่างเดียว/)
    assert.match(html, /role="status" aria-live="polite"/)
    assert.match(html, /role="status"[^>]*>ยังไม่มี packet ที่ผ่านการตรวจรับ/)
    assert.match(html, /aria-hidden="true"[^>]*>⌄/)
  } finally {
    if (previousWindow === undefined) delete globalThis.window
    else globalThis.window = previousWindow
    if (previousLocalStorage === undefined) delete globalThis.localStorage
    else globalThis.localStorage = previousLocalStorage
    await vite.close()
  }
})
