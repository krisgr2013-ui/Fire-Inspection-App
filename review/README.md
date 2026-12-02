# Gold Standard Service Hub website and stability review

December 2, 2026 · Release 29.8.90, revision 80

The highest-impact defect affected customers and inventory. When the service limited responses to 250 rows, the browser accepted the first 250 as the entire collection. A technician or dispatcher could search for a real record and get an empty result. The corrected browser loaded every record in that test and found the last site and product in a 30,000-record workspace.

The app fixes and a repeatable browser regression test are on this review branch. The public-site fixes are packaged from the HTML served by the production site. The production Worker still serves the earlier build. A maximum concurrent-user count has yet to be established.

## Issues and fixes

| Priority | Issue | Change and verification |
| --- | --- | --- |
| High | Customers, sites and products could disappear from search when the API returned short pages. Offset-based reads could also skip a record when someone deleted an earlier row. | Read forward using the last record ID, keeping the company, collection and search filter on every request. A 250-row service returned all 1,500 records in each collection. A deletion between pages preserved the remaining records. A failed page produced an error and the filtered retry succeeded. |
| High | Opening inventory built a table row for every product. Large warehouses also rendered all truck and warehouse items in the field. | Office inventory starts with 150 rows. Field stock uses separate batches for each list. Search and totals still use the full collection. At 3,000 products, the inventory view fell from 57,053 HTML elements to 2,906, about 95% fewer. |
| High | The app could show “Synced” before saved company settings and pricing arrived. During that interval a user could see starter values. | The indicator now waits for the business settings and role-appropriate pricing, along with the record collections. A delayed response kept the indicator at “Connecting.” Once it changed to “Synced,” the saved company and tier were present. |
| Medium | Resetting appearance saved the defaults, then draft recovery repopulated the open editor with the previous values. | Reset discards its old form draft. Explicitly dismissing a personal or document design form also clears that draft. Save, reopen, cancel, reset, and reload were checked. A simulated storage-full error preserved unsaved inputs for retry. |
| Medium | Field site lookup offered no way to browse past the first 40 matches. Browser history could also leave the old screen displayed while a search input had focus. | Field lookup retains the first 40 results and adds “Show more.” A focused search field now releases focus when navigation changes views. Paging, last-site search and browser Back passed. |
| Medium | Public templates used different type and navigation sizes. Some mobile navigation and inline links were hard to find. | A shared responsive stylesheet sets the public type scale. The public patch also restores narrow-screen navigation, underlines inline links and corrects pricing and sample-job destinations. All 108 Chromium page and viewport combinations passed. |
| Medium | Walkthrough visitors lacked direct pricing and trial exits. A collapsed calculator option could leave a switching cost hard to see. | Added exit links and an itemized cost that stays visible in the estimate. The public patch also aligns the setup FAQ with its search markup and uses the existing branded support address. Mailbox delivery was outside the test. |

## Public website

The live inventory covered all 24 sitemap URLs, the root alias, legal and privacy pages, the brochure, and three app entry URLs. All 31 requested routes returned HTTP 200 after redirects. The public HTML review covered 26 distinct pages and the root alias.

| Check | Observed result |
| --- | --- |
| Responsive typography | 27 documents at 320, 390, 768 and 1,280 CSS pixels in Chromium. The corrected pages used the same system font family, 16 px body type and consistent sizes for equivalent heading roles. The largest headings range from 42 to 76 px on the landing and pricing pages. No horizontal page overflow was detected. |
| Cross-browser behavior | Seven representative routes at two widths in Firefox and WebKit, 14 passes per engine. Checks included the FAQ, video selector, pricing example and walkthrough search/reset. These runs used Linux browser engines. |
| Landing and demos | All nine FAQs toggled from the keyboard. Chromium played the landing hero and all 28 video choices. All 29 sources advanced playback and produced a video frame. Seven sample jobs expanded. The library found matching walkthroughs, showed its empty state and restored all 27 entries on reset. Three caption choices and six chapter links were exercised. |
| Pricing | Fourteen live cases covered the example, crew-size boundaries, billing cycles, equal costs, zero cost, switching costs and invalid inputs. In the corrected estimate, six technicians at $350 per month showed $3,252 annual savings on monthly billing. |
| Consent and account entry | Legal language switched to Spanish and back. Declining optional analytics persisted after reload. Four fresh mobile sign-up visits reached the form, including one throttled visit. Live form visibility took 5.03–7.22 seconds in these runs. Account creation, real email delivery and payments require separate verification. |
| Accessibility | Automated checks on live desktop and mobile pages flagged inline-link styling on seven distinct pages. Corrected home, pricing, systems demo and blog templates passed the selected axe WCAG checks at both test widths. Screen-reader testing and physical devices remain outstanding. |

## Signed-in workspace and scale

The tests ran the real browser app and Supabase client against an isolated service containing synthetic records. The service reproduced pagination, settings storage and controlled failures. It also accepted the synthetic customer and product writes. This measures frontend behavior. Production SQL execution, permissions, realtime fan-out, infrastructure latency and billing integrations require their own environment.

| Test | Result |
| --- | --- |
| 1,500 customers, sites and products apiece, capped at 250 per response | Before the fix each collection stopped at 250. After the fix each contained 1,500 records, and searches found the last product and site address. |
| 10,000 customers, 10,000 sites and 10,000 products | All 30,000 loaded. Initial inventory contained 150 rows. “Show more” reached 300. SKU and customer-by-address searches found the last record. |
| Twelve independent logins against one shared test dataset | All twelve searched for the last item, read an 800-product collection in 125-row responses, and saved a distinct customer. All twelve customer records remained in the shared fixture. No uncaught page errors occurred. |
| Signed-in views and records | All 20 registered screens opened across office and technician roles. The app created a product, customer and first service site and retained the selected customer tier after reload. Truck and warehouse lists expanded independently. |
| Personal appearance | Exercised 18 palettes, 17 typeface choices, three text sizes, three display modes, 19 background styles, nine motions, 19 color overrides and the card, border, spacing and column controls. All six bundled font families loaded with external requests blocked. The 320 px profile and design editors and five workspace screens fit at the extra-large text setting. |
| Personalization and documents | Verified profile photo upload/removal, three screen modes, dashboard widget visibility and order, feature and website pins, and home layout edit/cancel/save. The document designer previewed four layouts, four fonts and eight palettes, then retained the saved custom color after reload. |
| Company setup | Business name, default price tier, size adjustment, service window, code reference and equipment catalog survived save and reload. A second tab waited for the active workspace window to close, then resumed with the user's saved font. |

## Scheduling, billing and inventory

| Issue or workflow | Change and verification |
| --- | --- |
| A large billing form rendered over 20,000 options before the first edit. | With 10,000 customers and 10,000 products, a new quote built two selects of 10,001 options each. The revised job, site, quote and invoice selectors show 150 choices per page and search the full list. The revised quote opened with 151 options per select, including its prompt. Keyboard-accessible controls cover the full list. Filtering preserves an already selected record. The billing editor fit a 320 px viewport. |
| Selecting a catalog item could leave the new line invisible while focus remained in the editor. | The document now shows the new line and places focus on its quantity. A quote and invoice each retained their customer, catalog item, quantity, tax and expected $116.55 total. |
| A billing editor could keep showing its provisional number while a user was typing. A download during the first save could carry that temporary number. | New quotes and invoices now display a pending draft label. Draft downloads remain available, and sending waits for the assigned number. The open editor updates the number without moving focus. Two isolated clients initially proposed the same invoice number. With simulated server confirmation, each displayed its own final number. The regression test also checked the download content and preserved a partially edited quantity. |
| Scheduling and inventory | In the 30,000-record workspace, a dispatcher located the final customer, searched that customer's sites by address, selected a technician and scheduled a visit. The job, recurring agreement, quote, invoice and stock adjustment survived reload. Two independent clients also submitted separate +1 stock operations against the same item. The isolated service moved from three to five. |

**Database safeguards.** Read-only inspection confirmed that production assigns job, quote and invoice numbers on insert and enforces uniqueness by company and document type. The stock update routine locks the target row and accepts an operation identifier. These safeguards also exist in QA. The catalog check and isolated concurrency tests covered different parts of the workflow. Production records were untouched.

**Repeatable regression.** From a fresh checkout, run `python3 setup_app.py`, then install Playwright for Python and its Chromium browser. Run `python3 -m unittest discover -s review/tests`. The test launches a loopback preview, uses synthetic records and blocks external browser requests. It covers pagination below the requested page size, last-record search, catalog pricing controls, provisional exports and number confirmation while typing.

## Production capacity and release

**Deployed QA checks.** Cloudflare’s `gold-standard-qa` Worker uses a separate, healthy Supabase project. Twelve simultaneous GETs to its sign-in entry, sign-up entry and release manifest all returned HTTP 200. QA serves browser release 29.8.89, while production serves 29.8.90. QA has nine indexes on the documents table and production has twelve. Align these environments before using QA to predict production behavior.

**Database paging.** Both environments already have the composite primary key on company, collection and record ID that the corrected query needs. On the QA database, a transaction-local table held 30,000 synthetic customers, 30,000 sites and 30,000 products. PostgreSQL used an index scan to retrieve a 1,000-product page beyond product 28,000 in 0.598 ms of execution time in one warm run. This measures the query inside PostgreSQL. Browser transfer, API policies, concurrent writes and cold storage add separate costs. The temporary table expired at commit.

**Next capacity upgrade.** The app still downloads entire collections for a signed-in workspace. Limiting the visible rows reduces rendering cost. Network transfer, startup memory and client-side sorting still grow with the tenant. Prioritize server-side customer and product search, indexed by company and collection, with paged results and on-demand detail reads. Preserve the working offline search experience for field crews.

**Capacity verification.** Use the QA Worker and database after matching the release, limits, policies and indexes to production. Seed representative row sizes, jobs, equipment and photo histories. Ramp to the expected peak number of simultaneous office and field users, then above it. Track p95 and p99 search/save latency, initial sync time, database connections and query times, Worker errors, reconnects and offline replay. Check for missing, duplicated and overwritten records. Choose a supported user count from the measured pass point.

**Existing traffic.** Earlier in this audit, Worker Analytics reported 8,497 invocations, zero execution errors and 81 client or response-stream disconnects for November 26 through December 1 UTC. Those totals do not establish peak concurrent users or database capacity.

**Remaining coverage.** A target peak and authenticated QA load-test accounts were unavailable. Payment processing, email delivery, tenant enforcement, real multi-device stock contention, disaster recovery, full offline field reports and real-time updates under load remain open. Production-specific testing also needs the complete release source and its asset manifest.

**Handoff.** Run `python3 setup_app.py` in a fresh checkout of this branch for the patched browser app. The public ZIP includes the corrected documents, two content-hashed assets, a patch against the served pages, hashes and verification results. Integrate the public changes into the full release templates and rebuild the app’s asset hashes and service-worker manifest through the existing production pipeline. The named pricing ZIP was unavailable. GitHub main predates this release.

[Public website fix package](public-website-fixes.zip) · [Route inventory](page-inventory.csv) · [Browser verification results](verification.zip)
