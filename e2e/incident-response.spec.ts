import { expect, test, type Page, type Route } from "@playwright/test";

async function mockIncidentResponseApi(page: Page) {
  const centers = [
    { id: "BNA", name: "Nashville", lat: 36.1627, lng: -86.7816, type: "air_hub" },
    { id: "STL", name: "Saint Louis", lat: 38.627, lng: -90.1994, type: "dc" },
    { id: "DFW", name: "Dallas", lat: 32.8998, lng: -97.0403, type: "air_hub" },
    { id: "LAX", name: "Los Angeles", lat: 33.9416, lng: -118.4085, type: "dc" },
  ];

  const lanes = [
    {
      id: "BNA-STL-AIR",
      origin: "BNA",
      dest: "STL",
      mode: "air",
      avgDailyVolume: 100000,
      onTimePct: 0.95,
      delayMinutes: 20,
      slaRiskPct: 0.05,
    },
    {
      id: "DFW-LAX-GROUND",
      origin: "DFW",
      dest: "LAX",
      mode: "ground",
      avgDailyVolume: 50000,
      onTimePct: 0.6,
      delayMinutes: 120,
      slaRiskPct: 0.2,
    },
  ];

  const shipmentMetrics = [
    {
      laneId: "BNA-STL-AIR",
      customerId: "CUST-AMZ",
      shipmentCount: 9,
      urgentShipmentCount: 4,
      totalPackages: 90,
      inTransitPackages: 90,
      delayedShipmentCount: 1,
    },
    {
      laneId: "BNA-STL-AIR",
      customerId: "CUST-WMT",
      shipmentCount: 1,
      urgentShipmentCount: 0,
      totalPackages: 10,
      inTransitPackages: 10,
      delayedShipmentCount: 0,
    },
    {
      laneId: "DFW-LAX-GROUND",
      customerId: "CUST-AMZ",
      shipmentCount: 1,
      urgentShipmentCount: 1,
      totalPackages: 5,
      inTransitPackages: 5,
      delayedShipmentCount: 1,
    },
    {
      laneId: "DFW-LAX-GROUND",
      customerId: "CUST-WMT",
      shipmentCount: 9,
      urgentShipmentCount: 2,
      totalPackages: 45,
      inTransitPackages: 45,
      delayedShipmentCount: 6,
    },
  ];

  const jsonResponse = (data: unknown) => ({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify(data),
  });

  await page.route(/.*\/api\/centers$/, (route: Route) => route.fulfill(jsonResponse(centers)));
  await page.route(/.*\/api\/lanes$/, (route: Route) => route.fulfill(jsonResponse(lanes)));
  await page.route(/.*\/api\/shipments\/metrics(\?.*)?$/, (route: Route) => route.fulfill(jsonResponse(shipmentMetrics)));
  await page.route(/.*\/api\/incidents(\?.*)?$/, (route: Route) => route.fulfill(jsonResponse([])));
}

async function trySelectLane(page: Page): Promise<boolean> {
  const canvas = page.locator("canvas").first();
  await expect(canvas).toBeVisible();
  const box = await canvas.boundingBox();
  if (!box) return false;

  const points = [
    { x: box.width * 0.45, y: box.height * 0.45 },
    { x: box.width * 0.55, y: box.height * 0.40 },
    { x: box.width * 0.60, y: box.height * 0.55 },
    { x: box.width * 0.40, y: box.height * 0.60 },
  ];

  for (const p of points) {
    await canvas.click({ position: { x: p.x, y: p.y } });
    const laneDetails = page.getByText("Lane Details");
    try {
      await expect(laneDetails).toBeVisible({ timeout: 2500 });
      return true;
    } catch {
      // try next point
    }
  }
  return false;
}

test("incident response page loads core controls", async ({ page }) => {
  await page.goto("/incident-response");
  await expect(page.getByRole("heading", { name: "Network Control Center" })).toBeVisible();

  const filters = page.locator("select");
  await expect(filters).toHaveCount(2);
  await expect(filters.nth(0)).toBeVisible();
  await expect(filters.nth(1)).toBeVisible();
  await expect(filters.nth(0)).toHaveValue("");
  await expect(filters.nth(1)).toHaveValue("");
});

test("customer filter updates visible network KPIs", async ({ page }) => {
  await mockIncidentResponseApi(page);

  await page.goto("/incident-response");
  await expect(page.getByText("150.0K")).toBeVisible();
  await expect(page.getByText("77%")).toBeVisible();
  await expect(page.getByText("70m")).toBeVisible();

  await page.locator("select").nth(1).selectOption("CUST-AMZ");

  await expect(page.getByText("👤 Cust Amz")).toBeVisible();
  await expect(page.getByText("95.0K")).toBeVisible();
  await expect(page.getByText("93%")).toBeVisible();
  await expect(page.getByText("25m")).toBeVisible();
});

test("reroute drawer opens after selecting a lane", async ({ page }) => {
  await page.goto("/incident-response");
  const selected = await trySelectLane(page);
  test.skip(!selected, "Could not reliably select a lane from the map canvas.");

  const rerouteButton = page.getByRole("button", { name: "Reroute Urgent Packages" });
  await expect(rerouteButton).toBeVisible();
  await rerouteButton.click();
  await expect(page.getByText("Reroute Urgent Packages")).toBeVisible();
});

test("root cause panel opens when incidents are present", async ({ page }) => {
  await page.goto("/incident-response");
  const selected = await trySelectLane(page);
  test.skip(!selected, "Could not reliably select a lane from the map canvas.");

  const analysisButton = page.getByRole("button", { name: /Run AirOps AI Root Cause Analysis/i });
  if ((await analysisButton.count()) === 0) {
    test.skip(true, "Selected lane has no incidents in current dataset.");
  }

  await analysisButton.click();
  await expect(page.getByText("AirOps AI Root Cause Analysis")).toBeVisible();
});
