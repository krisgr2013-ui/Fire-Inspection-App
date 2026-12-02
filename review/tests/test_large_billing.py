"""Exercise real billing screens with a loopback preview and an isolated Supabase fixture.

Run python3 setup_app.py first. Install Playwright for Python and its Chromium
browser, then run python3 -m unittest discover -s review/tests. Set CHROMIUM_PATH
to use an existing Chromium executable.
"""

import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sys
import time
import unittest
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
COMPANY = "00000000-0000-4000-9000-000000000001"
USER = "00000000-0000-4000-8000-000000000001"
FIXTURE_HOST = "fixture.invalid"


def token_segment(value):
    return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")


class BillingTest(unittest.IsolatedAsyncioTestCase):
    async def test_search_price_and_confirmed_number(self):
        config = (ROOT / "app/config.js").read_text()
        fixture_config, matches = re.subn(
            r"supabaseUrl: '[^']+'", f"supabaseUrl: 'https://{FIXTURE_HOST}'", config
        )
        self.assertEqual(matches, 1)
        integrity = base64.b64encode(
            hashlib.sha256(fixture_config.encode()).digest()
        ).decode()
        catalogs = {name: {} for name in ("customers", "parts", "invoices")}
        for index in range(320):
            key = f"{index:04}"
            catalogs["customers"][key] = {"id": key, "name": f"Customer {key}"}
            catalogs["parts"][key] = {
                "id": key,
                "name": f"Product {key}",
                "sku": f"SKU-{key}",
                "price": 10,
            }
        person = {
            "id": USER,
            "aud": "authenticated",
            "email": "tester@example.invalid",
            "user_metadata": {"terms_version": "1.0", "full_name": "Test user"},
            "app_metadata": {"provider": "email"},
            "email_confirmed_at": "2026-01-01T00:00:00Z",
        }
        allow_create = asyncio.Event()
        requests = []
        errors = []

        async def route_request(route):
            request = route.request
            url = urlsplit(request.url)
            if url.hostname == "127.0.0.1":
                if url.path == "/config.js":
                    await route.fulfill(
                        content_type="application/javascript", body=fixture_config
                    )
                elif url.path == "/app":
                    response = await route.fetch()
                    html, count = re.subn(
                        r'(<script[^>]*src="/config.js"[^>]*integrity="sha256-)[^"]+',
                        lambda m: m[1] + integrity,
                        await response.text(),
                    )
                    self.assertEqual(count, 1)
                    await route.fulfill(response=response, body=html)
                else:
                    await route.continue_()
                return
            if url.hostname != FIXTURE_HOST:
                await route.abort()
                return
            name = url.path.rsplit("/", 1)[-1]
            params = parse_qs(url.query)
            headers = {
                "access-control-allow-origin": "*",
                "access-control-allow-methods": "GET, POST, OPTIONS, PATCH",
                "access-control-allow-headers": request.headers.get(
                    "access-control-request-headers", "*"
                ),
            }
            if request.method == "OPTIONS":
                await route.fulfill(status=204, headers=headers)
                return
            result = []
            if name == "token":
                expiry = int(time.time()) + 3600
                token = ".".join(
                    [
                        token_segment({"alg": "HS256", "typ": "JWT"}),
                        token_segment(
                            {"exp": expiry, "sub": USER, "role": "authenticated"}
                        ),
                        "fixture",
                    ]
                )
                result = {
                    "access_token": token,
                    "token_type": "bearer",
                    "expires_in": 3600,
                    "refresh_token": "fixture-refresh",
                    "user": person,
                }
            elif name == "user":
                result = person
            elif name == "bootstrap":
                result = [
                    {
                        "user_id": USER,
                        "company_id": COMPANY,
                        "role": "admin",
                        "full_name": "Test user",
                    }
                ]
            elif name == "companies":
                result = [
                    {
                        "id": COMPANY,
                        "name": "Test office",
                        "plan": "active",
                        "plan_code": "business",
                        "plan_status": "active",
                        "billing_status": "active",
                    }
                ]
            elif name == "gs_support_owner":
                result = False
            elif name == "docs" and request.method == "POST":
                value = request.post_data_json
                collection = catalogs.setdefault(value["col"], {})
                row = dict(value["data"])
                if value["col"] == "invoices":
                    await allow_create.wait()
                    row["number"] = "INV-7001"
                collection[value["id"]] = row
                result = [{"id": value["id"], "data": row}]
            elif name == "merge_doc":
                value = request.post_data_json
                catalogs[value["p_col"]][value["p_id"]].update(value["p_patch"])
                result = None
            elif name == "docs":
                collection = params.get("col", ["eq."])[0][3:]
                rows = catalogs.get(collection, {})
                ids = sorted(rows)
                cursor = params.get("id", [""])[0]
                if cursor.startswith("gt."):
                    ids = [key for key in ids if key > cursor[3:]]
                elif cursor.startswith("eq."):
                    ids = [key for key in ids if key == cursor[3:]]
                result = [{"id": key, "data": rows[key]} for key in ids[:125]]
                if collection == "parts":
                    requests.append(len(result))
            if "object" in request.headers.get("accept", "") and isinstance(
                result, list
            ):
                result = result[0] if result else None
            await route.fulfill(
                headers=headers,
                content_type="application/json",
                body=json.dumps(result),
            )

        with socket.socket() as temporary_socket:
            temporary_socket.bind(("127.0.0.1", 0))
            port = temporary_socket.getsockname()[1]
        server = await asyncio.create_subprocess_exec(
            sys.executable,
            str(ROOT / "preview.py"),
            "--port",
            str(port),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(
                    executable_path=os.environ.get("CHROMIUM_PATH")
                    or shutil.which("chromium")
                )
                context = await browser.new_context(
                    viewport={"width": 1280, "height": 900},
                    service_workers="block",
                    reduced_motion="reduce",
                )
                await context.route("**/*", route_request)
                await context.route_web_socket("**/*", lambda route: None)
                page = await context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                await page.goto(
                    f"http://127.0.0.1:{port}/app?signin=1",
                    wait_until="domcontentloaded",
                )
                auth = page.locator('#auth form[data-auth="signin"]')
                await auth.locator('[name="email"]').fill(person["email"])
                await auth.locator('[name="password"]').fill("fixture-password")
                await auth.get_by_role("button", name="Sign in", exact=True).click()
                await page.wait_for_function(
                    "window.GSAccountActionsReady?.() && SYNC === 'on'"
                )
                guide = page.locator("dialog.page-tutorial[open]")

                async def dismiss_guide():
                    await guide.locator("[data-lesson-auto]").uncheck()
                    await guide.locator("[data-lesson-close]").click()

                await page.add_locator_handler(guide, dismiss_guide)
                await page.evaluate("location.hash = 'billing'")
                await page.locator(
                    '#view [data-act="newDoc"][data-a="invoices"]'
                ).click()
                modal = page.locator("#modal-root")
                customer = modal.locator('[data-record-picker="document-customer"]')
                catalog = modal.locator('[data-record-picker="document-part"]')
                self.assertEqual(await customer.locator("option").count(), 151)
                self.assertEqual(await catalog.locator("option").count(), 151)
                self.assertIn(
                    "Draft awaiting sync",
                    await modal.locator(".modal-h h2").inner_text(),
                )
                draft = await page.evaluate(
                    "invoiceDocument('invoices',Object.values(S.invoices)[0])"
                )
                self.assertIn("Draft awaiting sync", draft)
                self.assertNotIn("INV-5001", draft)
                await customer.locator('input[type="search"]').fill("Customer 0319")
                await customer.locator("select").select_option("0319")
                await catalog.locator('[data-record-step="1"]').click()
                self.assertEqual(
                    await catalog.locator("[data-record-range]").inner_text(),
                    "151–300 / 320",
                )
                await catalog.locator('input[type="search"]').fill("SKU-0319")
                await catalog.locator("select").select_option("0319")
                quantity = modal.locator('#lines [data-line="1"][data-f="qty"]')
                await quantity.fill("2")
                allow_create.set()
                await page.wait_for_function(
                    "document.querySelector('#modal-root .modal-h h2').textContent.includes('INV-7001')"
                )
                self.assertTrue(
                    await quantity.evaluate("el => el === document.activeElement")
                )
                self.assertEqual(await quantity.input_value(), "2")
                self.assertTrue(
                    await page.evaluate(
                        "Object.values(S.invoices)[0].lines[1].partId === '0319'"
                    )
                )
                self.assertIn(125, requests)
                self.assertEqual(errors, [])
                await browser.close()
        finally:
            allow_create.set()
            if server.returncode is None:
                server.terminate()
            await server.wait()
