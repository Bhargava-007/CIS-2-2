import { expect, test } from "@playwright/test";

test("register, create listing, bid, outbid, and browse ended state", async ({ browser }) => {
  const unique = Date.now();
  const sellerEmail = `seller-${unique}@example.com`;
  const bidder1Email = `bidder1-${unique}@example.com`;
  const bidder2Email = `bidder2-${unique}@example.com`;
  const lotTitle = `E2E Seiko Chronograph ${unique}`;

  // 1. Seller registers and creates a listing
  const sellerContext = await browser.newContext();
  const sellerPage = await sellerContext.newPage();

  await sellerPage.goto("/register");
  await sellerPage.getByLabel("Full name").fill("Aarav Seller");
  await sellerPage.getByLabel("Email").fill(sellerEmail);
  await sellerPage.getByLabel("Password").fill("strong-password-123");
  await sellerPage.getByRole("button", { name: "Register" }).click();
  await expect(sellerPage).toHaveURL("/");

  await sellerPage.getByRole("link", { name: "Sell" }).click();
  await expect(sellerPage).toHaveURL("/sell");

  await sellerPage.getByLabel("Title").fill(lotTitle);
  await sellerPage
    .getByLabel("Description")
    .fill("Mechanical chronograph in crisp working order for end-to-end verification.");
  await sellerPage.getByLabel("Starting price (INR)").fill("10000");
  await sellerPage.getByLabel("Minimum increment (INR)").fill("500");
  await sellerPage.getByLabel("Duration (hours)").fill("24");
  await sellerPage.getByRole("button", { name: "Review listing" }).click();
  await sellerPage.getByRole("button", { name: "Publish lot" }).click();

  await expect(sellerPage).toHaveURL(/\/auctions\//);
  const auctionUrl = sellerPage.url();
  await expect(sellerPage.getByRole("heading", { name: lotTitle })).toBeVisible();

  // 2. First bidder registers and places opening bid
  const bidder1Context = await browser.newContext();
  const bidder1Page = await bidder1Context.newPage();

  await bidder1Page.goto("/register");
  await bidder1Page.getByLabel("Full name").fill("Meera Bidder");
  await bidder1Page.getByLabel("Email").fill(bidder1Email);
  await bidder1Page.getByLabel("Password").fill("strong-password-123");
  await bidder1Page.getByRole("button", { name: "Register" }).click();
  await expect(bidder1Page).toHaveURL("/");

  await bidder1Page.goto(auctionUrl);
  await bidder1Page.getByRole("button", { name: "Place bid" }).click();
  await expect(bidder1Page.getByText("You are the highest bidder")).toBeVisible();

  // 3. Second bidder registers and outbids first bidder
  const bidder2Context = await browser.newContext();
  const bidder2Page = await bidder2Context.newPage();

  await bidder2Page.goto("/register");
  await bidder2Page.getByLabel("Full name").fill("Rohan Bidder");
  await bidder2Page.getByLabel("Email").fill(bidder2Email);
  await bidder2Page.getByLabel("Password").fill("strong-password-123");
  await bidder2Page.getByRole("button", { name: "Register" }).click();
  await expect(bidder2Page).toHaveURL("/");

  await bidder2Page.goto(auctionUrl);
  await bidder2Page.getByRole("button", { name: "Place bid" }).click();
  await expect(bidder2Page.getByText("You are the highest bidder")).toBeVisible();

  // 4. First bidder reloads and sees outbid state
  await bidder1Page.reload();
  await expect(bidder1Page.getByText("You were outbid")).toBeVisible();

  // 5. Verify ended auction view on Browse -> Ended lots
  await bidder1Page.goto("/?status=ended");
  const endedCard = bidder1Page.locator("main a", { hasText: "Ended" }).first();
  await expect(endedCard).toBeVisible();
  await endedCard.click();
  await expect(bidder1Page.getByText(/Won by|Ended without a sale/)).toBeVisible();

  await sellerContext.close();
  await bidder1Context.close();
  await bidder2Context.close();
});
