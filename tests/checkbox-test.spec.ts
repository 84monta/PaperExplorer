import { test, expect } from '@playwright/test';

test('checkbox selection test', async ({ page }) => {
  await page.goto('http://localhost:3001/');

  // Click the '詳細' button to show search sources
  await page.getByRole('button', { name: '詳細' }).click();

  // Uncheck all sources first, then check only arXiv
  const pubmedCheckbox = page.getByLabel('PubMed');
  if (await pubmedCheckbox.isChecked()) {
    await pubmedCheckbox.uncheck();
  }

  const arxivCheckbox = page.getByLabel('arXiv');
  if (!await arxivCheckbox.isChecked()) {
    await arxivCheckbox.check();
  }

  // Type 'quantum' into the search box
  await page.getByPlaceholder('キーワードを入力してください（例：machine learning, neural network）').fill('quantum');

  // Click the '検索' button
  await page.getByRole('button', { name: '検索' }).click();

  // Wait for the results to load
  await page.waitForSelector('text=件の論文が見つかりました');

  const paperCheckboxes = await page.getByRole('checkbox').all();

  // Ensure there are at least two papers to test
  expect(paperCheckboxes.length).toBeGreaterThanOrEqual(2);

  // Click the first paper's checkbox (first checkbox is the "select all" header)
  await paperCheckboxes[1].check();
  
  // Expect the first paper's checkbox to be checked
  await expect(paperCheckboxes[1]).toBeChecked();

  // Expect the second paper's checkbox to NOT be checked
  await expect(paperCheckboxes[2]).not.toBeChecked();

  // Now, click the "select all" checkbox
  await paperCheckboxes[0].check();
  await expect(paperCheckboxes[1]).toBeChecked();
  await expect(paperCheckboxes[2]).toBeChecked();
});