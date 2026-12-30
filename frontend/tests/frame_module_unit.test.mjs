import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const FRONTEND_ROOT = path.resolve(import.meta.dirname, "..");

function readSrc(relPath) {
  return fs.readFileSync(path.join(FRONTEND_ROOT, relPath), "utf8");
}

test("Frame 1: Command Center module catalog covers all 25 business modules + 2 training portals across 9 divisions", () => {
  const apiTs = readSrc("src/lib/api.ts");
  const modMatches = [...apiTs.matchAll(/\{\s*id:\s*"([^"]+)",\s*label:\s*"([^"]+)"\s*\}/g)];
  assert.equal(modMatches.length, 27, "Expected 25 business modules + 2 training modules = 27 entries");

  const moduleIds = modMatches.map((m) => m[1]);
  assert.equal(new Set(moduleIds).size, 27, "All 27 module IDs must be unique");

  const divMatches = [...apiTs.matchAll(/modules:\s*\[([^\]]+)\]/g)];
  assert.equal(divMatches.length, 9, "Expected 9 domain workflow divisions");

  const mappedIds = divMatches.flatMap((m) =>
    [...m[1].matchAll(/"([^"]+)"/g)].map((x) => x[1])
  );
  assert.equal(mappedIds.length, 27, "All 27 modules must be mapped inside the 9 divisions");
  assert.deepEqual(new Set(mappedIds), new Set(moduleIds), "Division mapping must cover 100% of module IDs");
});

test("Frame 2: Every module ID renders cleanly in page.tsx, ModuleViews.tsx, AdminHrWorkspace.tsx, or TrainingWorkspace.tsx", () => {
  const apiTs = readSrc("src/lib/api.ts");
  const modSection = apiTs.split("export const COMMAND_CENTER_DIVISIONS")[0];
  const pageTsx = readSrc("src/app/page.tsx");
  const viewsTsx = readSrc("src/components/ModuleViews.tsx");
  const admTsx = readSrc("src/components/AdminHrWorkspace.tsx");
  const trnTsx = readSrc("src/components/TrainingWorkspace.tsx");

  const moduleIds = [...modSection.matchAll(/\{\s*id:\s*"([^"]+)",\s*label:/g)].map((m) => m[1]);
  assert.equal(moduleIds.length, 27);
  for (const id of moduleIds) {
    const handledInPage = pageTsx.includes(`"${id}"`);
    const handledInViews =
      viewsTsx.includes(`active === "${id}"`) || viewsTsx.includes(`${id}: { title:`);
    assert.ok(
      handledInPage || handledInViews,
      `Module frame '${id}' must have an explicit UI handler`
    );
  }

  // Verify ADM sub-frames & exported Finance/HR sections exist
  for (const admTab of [
    "1. Overview & Approvals",
    "2. Company Intro Writer",
    "3. Official WhatsApp Writer (EN/HI)",
    "4. Admin Tasks & Show More",
    "export function GstCalendarSection",
    "export function HiringJdSection",
    "export function OfferLettersSection",
  ]) {
    assert.ok(admTsx.includes(admTab), `AdminHrWorkspace missing frame/section: ${admTab}`);
  }

  // Verify Training sub-frames exist
  for (const trTab of ["quickstart", "workflows", "workforce", "governance", "operations"]) {
    assert.ok(trnTsx.includes(`"${trTab}"`), `Training frame missing tab: ${trTab}`);
  }
});

test("Frame 3: Navigation bar supports 10-step Back history, Refresh spinner, Logout cleanup, and mobile drawer", () => {
  const pageTsx = readSrc("src/app/page.tsx");
  assert.ok(pageTsx.includes(".slice(-10)"), "Back history must retain up to 10 steps");
  assert.ok(pageTsx.includes("goBack"), "Header must include goBack action");
  assert.ok(pageTsx.includes("isRefreshing"), "Header must expose Refresh state");
  assert.ok(pageTsx.includes("/api/v1/auth/logout"), "Sign Out must call server logout endpoint");
  assert.ok(pageTsx.includes("mobileMenuOpen"), "Layout must support mobile navigation drawer");
});

test("Frame 4: Runtime API proxy prevents hardcoded 127.0.0.1 failures across tunnels and Docker", () => {
  const apiTs = readSrc("src/lib/api.ts");
  assert.ok(
    apiTs.includes('typeof window !== "undefined" ? ""'),
    "Browser requests must use same-origin relative API URL by default"
  );

  const routeTs = readSrc("src/app/api/v1/[...path]/route.ts");
  for (const method of ["GET", "POST", "PUT", "PATCH", "DELETE"]) {
    assert.ok(routeTs.includes(`export async function ${method}`), `Proxy route missing ${method}`);
  }
  assert.ok(routeTs.includes("BACKEND_INTERNAL_URL"), "Proxy route must read runtime BACKEND_INTERNAL_URL");

  const healthTs = readSrc("src/app/health/route.ts");
  assert.ok(healthTs.includes("BACKEND_INTERNAL_URL"), "Health proxy route must read BACKEND_INTERNAL_URL");

  const nextCfg = readSrc("next.config.mjs");
  assert.ok(!nextCfg.includes("rewrites("), "next.config.mjs must not bake static rewrites at build time");
});

test("Frame 5: Static brand assets and 50Cr Enterprise subpanels exist", () => {
  assert.ok(fs.existsSync(path.join(FRONTEND_ROOT, "public/rks-logo.png")), "rks-logo.png missing");
  assert.ok(fs.existsSync(path.join(FRONTEND_ROOT, "public/favicon.png")), "favicon.png missing");

  const entTsx = readSrc("src/components/EnterpriseModules.tsx");
  for (const panel of [
    "RevenueAndMissionControlPanel",
    "EnterpriseSalesOffersAndContractsPanel",
    "DeliveryMilestonesAndCustomerSuccessPanel",
    "FourLayerMemoryAndSkillsPanel",
  ]) {
    assert.ok(entTsx.includes(`export function ${panel}`), `Missing exported panel: ${panel}`);
  }

  const pcTsx = readSrc("src/components/PaperclipModules.tsx");
  for (const pcPanel of [
    "AgentChatAndReviewsPanel",
    "EvalKernelAndToolGatewayPanel",
    "CliHarnessWorktreePanel",
    "AtomicTaskCheckoutPanel",
  ]) {
    assert.ok(pcTsx.includes(`export function ${pcPanel}`), `Missing exported Paperclip panel: ${pcPanel}`);
  }
});
