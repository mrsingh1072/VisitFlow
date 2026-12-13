import { defineConfig } from '@playwright/test'
import path from 'node:path'
const baseURL = process.env.VISITFLOW_E2E_URL
const apiURL = process.env.VISITFLOW_E2E_API_URL
if (process.env.VISITFLOW_E2E_ISOLATED !== '1' || !baseURL || !apiURL ||
    ![baseURL, apiURL].every(value => ['localhost', '127.0.0.1'].includes(new URL(value).hostname))) {
  throw new Error('Use npm run test:e2e. The runner creates an isolated temporary backend; direct tests against normal data are disabled.')
}
const output = process.env.VISITFLOW_E2E_ARTIFACTS || path.resolve('test-results')
export default defineConfig({
  testDir: './tests', testMatch: '*.e2e.ts', workers: 1, fullyParallel: false,
  timeout: 90000, expect: { timeout: 10000 }, retries: 0,
  outputDir: path.join(output, 'runs'),
  reporter: [['list'], ['json', { outputFile: path.join(output, 'results.json') }]],
  use: { baseURL, actionTimeout: 10000, navigationTimeout: 20000, channel: 'chrome', headless: true, locale: 'en-IN', timezoneId: 'Asia/Kolkata',
    screenshot: 'only-on-failure', trace: 'retain-on-failure' },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1440, height: 1000 } } },
    { name: 'mobile', use: { viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true } },
  ],
})
