import { chromium } from 'playwright';

const results = [];
function log(label, pass, detail = '') {
  const status = pass ? 'PASS' : 'FAIL';
  const msg = `[${status}] ${label}${detail ? ': ' + detail : ''}`;
  console.log(msg);
  results.push({ label, pass, detail });
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });

  // Collect console errors (exclude network resource errors - backend not running is expected)
  const jsErrors = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      const text = msg.text();
      // Exclude "Failed to load resource" - those are network errors from backend being down
      if (!text.includes('Failed to load resource')) {
        jsErrors.push(text);
      }
    }
  });

  // Navigate
  try {
    await page.goto('http://localhost:4175', { waitUntil: 'networkidle', timeout: 15000 });
    log('Page load', true);
  } catch (e) {
    log('Page load', false, e.message);
    await browser.close();
    process.exit(1);
  }

  // 1. Header content
  const headerText = await page.locator('header').first().textContent().catch(() => '');
  log('Header exists', headerText.length > 0);
  log('Header - ConcurrencyAgent text', headerText.includes('ConcurrencyAgent'), `"${headerText.slice(0, 80)}"`);
  log('Header - subtitle', headerText.includes('LLM-Guided Concurrency Bug Detection'), `"${headerText.slice(0, 120)}"`);

  // Check for SVG icons in header (Cpu + WifiOff)
  const headerSvgs = await page.locator('header svg').count();
  log('Header - SVG icons (Cpu, WifiOff)', headerSvgs >= 2, `found ${headerSvgs} SVGs`);

  // 2. Sidebar visible
  const sidebar = await page.locator('aside, [class*="sidebar"], [class*="Sidebar"], nav').first();
  const sidebarVisible = await sidebar.isVisible().catch(() => false);
  log('Sidebar visible', sidebarVisible);

  // 3. Code viewer placeholder text
  const placeholderText = 'Select a benchmark file from the sidebar';
  const placeholderVisible = await page.getByText(placeholderText).first().isVisible().catch(() => false);
  log('Code viewer placeholder', placeholderVisible, `"${placeholderText}"`);

  // 4. Activity feed placeholder text
  const activityText = 'Run a pipeline to see activity here';
  const activityVisible = await page.getByText(activityText).first().isVisible().catch(() => false);
  log('Activity feed placeholder', activityVisible, `"${activityText}"`);

  // 5. Session history - "No runs yet"
  const noRunsVisible = await page.getByText('No runs yet').first().isVisible().catch(() => false);
  log('Session history - No runs yet', noRunsVisible);

  // 6. Three-panel layout check via bounding boxes
  const bodyWidth = await page.evaluate(() => document.body.offsetWidth);
  // Sidebar should be on the left (narrow), code area in center (wide), activity on right
  const sidebarBox = await sidebar.boundingBox().catch(() => null);
  const hasSidebar = sidebarBox && sidebarBox.x < bodyWidth * 0.3;
  log('Layout - sidebar on left', !!hasSidebar, sidebarBox ? `x=${sidebarBox.x}, width=${sidebarBox.width}` : 'no bbox');

  // 7. Toolbar elements visible (Detect dropdown, Run Detect button)
  const runBtnVisible = await page.getByText('Run Detect').first().isVisible().catch(() => false);
  log('Toolbar - Run Detect button', runBtnVisible);

  const detectDropdownVisible = await page.getByText('Detect').first().isVisible().catch(() => false);
  log('Toolbar - Detect mode selector', detectDropdownVisible);

  // 8. Bottom tabs
  const llmPromptTab = await page.getByText('LLM Prompt').first().isVisible().catch(() => false);
  const sessionRunsTab = await page.getByText('Session Runs').first().isVisible().catch(() => false);
  log('Bottom tabs - LLM Prompt', llmPromptTab);
  log('Bottom tabs - Session Runs', sessionRunsTab);

  // 9. No JS console errors (excluding network resource errors)
  log('No JS console errors', jsErrors.length === 0, jsErrors.length > 0 ? `errors: ${jsErrors.join('; ')}` : 'clean');

  // 10. Full-page screenshot
  const screenshotPath = 'G:/Projects/parallel-and-concurrent-programming/project/frontend/layout-validation.png';
  await page.screenshot({ path: screenshotPath, fullPage: true });
  log('Screenshot saved', true, screenshotPath);

  await browser.close();

  // Summary
  console.log('\n--- SUMMARY ---');
  const passed = results.filter(r => r.pass).length;
  const failed = results.filter(r => !r.pass).length;
  console.log(`Passed: ${passed}, Failed: ${failed}, Total: ${results.length}`);

  if (failed > 0) {
    console.log('\nFailed checks:');
    results.filter(r => !r.pass).forEach(r => console.log(`  - ${r.label}: ${r.detail}`));
    process.exit(1);
  }
})();
