// Render slides.html to PDF: node presentation/render.js
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.resolve(__dirname, 'slides.html'), { waitUntil: 'networkidle' });
  await page.pdf({ path: path.resolve(__dirname, process.argv[2] || 'slides.pdf'),
                   width: '1280px', height: '720px', printBackground: true, preferCSSPageSize: true });
  await browser.close();
})();
