import { expect, test } from "@playwright/test";

// Minimal valid 1x1 PNG bytes for upload testing
const TINY_PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
  "base64",
);

test("register a new account and sign out", async ({ page }) => {
  const email = `e2e-reg-${Date.now()}@example.com`;
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Kavya Tester");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("strong-password-123");
  await page.getByRole("main").getByRole("button", { name: "Register" }).click();

  await expect(page).toHaveURL("/");
  await expect(page.getByRole("button", { name: "Kavya Tester" })).toBeVisible();
});

test("login with seeded account", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill("aarav@gavel.local");
  await page.getByLabel("Password").fill("gavel-demo-password-123");
  await page.getByRole("main").getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL("/");
  await expect(page.getByRole("button", { name: "Aarav Kulkarni" })).toBeVisible();
});

test("create listing with uploaded image", async ({ page }) => {
  const unique = Date.now();
  const title = `E2E Uploaded Camera ${unique}`;

  await page.goto("/login");
  await page.getByLabel("Email").fill("meera@gavel.local");
  await page.getByLabel("Password").fill("gavel-demo-password-123");
  await page.getByRole("main").getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL("/");

  await page.getByRole("link", { name: "Sell" }).click();
  await expect(page).toHaveURL("/sell");

  const fileInput = page.locator('input[type="file"]');
  await fileInput.setInputFiles({
    name: "camera.png",
    mimeType: "image/png",
    buffer: TINY_PNG,
  });
  await expect(page.getByAltText("Listing preview")).toBeVisible();

  await page.getByLabel("Title").fill(title);
  await page
    .getByLabel("Description")
    .fill("Rangefinder body with uploaded photograph verified by Playwright.");
  await page.getByLabel("Starting price (INR)").fill("15000");
  await page.getByLabel("Minimum increment (INR)").fill("500");
  await page.getByLabel("Duration (hours)").fill("24");
  await page.getByRole("button", { name: "Review listing" }).click();
  await page.getByRole("button", { name: "Publish lot" }).click();

  await expect(page).toHaveURL(/\/auctions\//);
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
  await expect(page.getByAltText(title)).toBeVisible();
});

test("second user bids, live polling updates price without refresh, and first user sees outbid", async ({
  browser,
}) => {
  const unique = Date.now();
  const lotTitle = `E2E Live Poll Lot ${unique}`;

  const sellerCtx = await browser.newContext();
  const sellerPage = await sellerCtx.newPage();
  await sellerPage.goto("/register");
  await sellerPage.getByLabel("Full name").fill("Seller Poll");
  await sellerPage.getByLabel("Email").fill(`seller-poll-${unique}@example.com`);
  await sellerPage.getByLabel("Password").fill("strong-password-123");
  await sellerPage.getByRole("main").getByRole("button", { name: "Register" }).click();
  await expect(sellerPage).toHaveURL("/");

  await sellerPage.getByRole("link", { name: "Sell" }).click();
  await sellerPage.getByLabel("Title").fill(lotTitle);
  await sellerPage
    .getByLabel("Description")
    .fill("Auction lot created to verify live 2-second polling updates.");
  await sellerPage.getByLabel("Starting price (INR)").fill("20000");
  await sellerPage.getByLabel("Minimum increment (INR)").fill("1000");
  await sellerPage.getByLabel("Duration (hours)").fill("24");
  await sellerPage.getByRole("button", { name: "Review listing" }).click();
  await sellerPage.getByRole("button", { name: "Publish lot" }).click();
  await expect(sellerPage).toHaveURL(/\/auctions\//);
  const auctionUrl = sellerPage.url();

  // Bidder 1 places opening bid
  const bidder1Ctx = await browser.newContext();
  const bidder1Page = await bidder1Ctx.newPage();
  await bidder1Page.goto("/register");
  await bidder1Page.getByLabel("Full name").fill("Bidder One");
  await bidder1Page.getByLabel("Email").fill(`b1-${unique}@example.com`);
  await bidder1Page.getByLabel("Password").fill("strong-password-123");
  await bidder1Page.getByRole("main").getByRole("button", { name: "Register" }).click();
  await expect(bidder1Page).toHaveURL("/");

  await bidder1Page.goto(auctionUrl);
  await bidder1Page.getByRole("button", { name: "Place bid" }).click();
  await expect(bidder1Page.getByText("You are the highest bidder")).toBeVisible();

  // Bidder 2 places higher bid
  const bidder2Ctx = await browser.newContext();
  const bidder2Page = await bidder2Ctx.newPage();
  await bidder2Page.goto("/register");
  await bidder2Page.getByLabel("Full name").fill("Bidder Two");
  await bidder2Page.getByLabel("Email").fill(`b2-${unique}@example.com`);
  await bidder2Page.getByLabel("Password").fill("strong-password-123");
  await bidder2Page.getByRole("main").getByRole("button", { name: "Register" }).click();
  await expect(bidder2Page).toHaveURL("/");

  await bidder2Page.goto(auctionUrl);
  await bidder2Page.getByRole("button", { name: "Place bid" }).click();
  await expect(bidder2Page.getByText("You are the highest bidder")).toBeVisible();

  // Bidder 1 sees updated price & outbid state WITHOUT refreshing
  await expect(bidder1Page.getByText("₹21,000").first()).toBeVisible({ timeout: 8000 });
  await expect(bidder1Page.getByText("You were outbid")).toBeVisible({ timeout: 8000 });

  await sellerCtx.close();
  await bidder1Ctx.close();
  await bidder2Ctx.close();
});

test("ended auction view shows winner or unsold status", async ({ page }) => {
  await page.goto("/?status=ended");
  const endedCard = page.locator("main a", { hasText: "Ended" }).first();
  await expect(endedCard).toBeVisible();
  await endedCard.click();
  await expect(page.getByText(/Won by|Ended without a sale/)).toBeVisible();
});
