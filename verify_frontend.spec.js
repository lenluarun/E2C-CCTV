const { test, expect } = require('@playwright/test');
const path = require('path');

test.describe('Sentinel Integrated Frontend', () => {
  const fileUrl = `file://${path.resolve('integrated_frontend.html')}`;

  test.beforeEach(async ({ page }) => {
    await page.goto(fileUrl);
  });

  test('should load the page and display Sentinel branding', async ({ page }) => {
    await expect(page.locator('.brand-title')).toContainText('SENTINEL RECON & SURVEILLANCE SUITE');
  });

  test('should switch between Live and Image modes', async ({ page }) => {
    // Default is Live
    await expect(page.locator('#liveSourceControls')).toBeVisible();
    await expect(page.locator('#imageSourceControls')).not.toBeVisible();

    // Switch to Image
    await page.click('#modeImageBtn');
    await expect(page.locator('#imageSourceControls')).toBeVisible();
    await expect(page.locator('#liveSourceControls')).not.toBeVisible();
  });

  test('should enable run button when image and query are provided', async ({ page }) => {
    await page.click('#modeImageBtn');

    // Set query
    await page.fill('#queryInput', 'person');

    // Trigger file upload with valid 1x1 GIF
    await page.setInputFiles('#imageInput', {
      name: 'test.gif',
      mimeType: 'image/gif',
      buffer: Buffer.from('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7', 'base64'),
    });

    await expect(page.locator('#runBtn')).not.toBeDisabled();
  });

  test('should open and close modals', async ({ page }) => {
    // Camera Modal
    await page.click('button:has-text("+ Add Camera")');
    await expect(page.locator('#cameraModal')).toBeVisible();
    await page.locator('#cameraModal .panel-title button').click();
    await expect(page.locator('#cameraModal')).not.toBeVisible();
  });
});
