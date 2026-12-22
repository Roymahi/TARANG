# TARANG — Kopargaon business network

TARANG now connects independent business accounts, their goods and stock quantities, and their locations. A retailer can find matching suppliers nearby, mark unavailable suppliers, simulate a delivery delay and compare recovery plans built from current supplier stock.

## Run

```bash
npm start
```

Open **http://localhost:5173**. This starts the Python application with demo data. Stop an old `python -m http.server` instance before restarting. `npm run dev` does the same thing. No pip/npm installation is required. Python 3.10+ and Node.js are sufficient.

For an empty business environment without known demo accounts:

```bash
npm run serve
```

This uses a separate database. Accounts can register as retailer or supplier. Registration does not verify email ownership in this prototype; use a unique email-shaped account identifier. There is no password-reset service yet.

## Try multiple users

All seeded accounts use **TarangDemo123!**. The login screen has buttons that fill these credentials without automatically logging in.

| Account | Role | Example goods |
| --- | --- | --- |
| retailer@tarang.demo | Kopargaon Hardware retailer | Bearing B7, packing boxes |
| grocer@tarang.demo | Asha Grocery retailer | Rice bags, oil bottles, sugar packs |
| market@tarang.demo | Nashik retailer | Rice bags, oil bottles |
| supplier@tarang.demo | Kopargaon Wholesale supplier | Bearings, rice, oil, sugar |
| chakan@tarang.demo | Kopargaon backup supplier | Bearings, boxes, oil |
| nashik@tarang.demo | Nashik supplier | Bearings, rice, sugar |
| mumbai@tarang.demo | Mumbai supplier | Bearings, rice, oil, boxes |

1. Sign in as Kopargaon Hardware. Choose Bearing B7, a ten-day delay and a 100 km radius.
2. Inspect suppliers on the map and in the stock list. Tick a supplier as unavailable to exclude it from recovery.
3. Run **Check & find a plan**. The default baseline has 420 items of unfilled demand. Recovery quantities come from the actual seeded suppliers, not the v1 hardcoded plans.
4. Preview alternative plans and inspect daily arrivals, sales, remaining stock and sales exposure.
5. In a **separate browser profile or private window**, sign in as Kopargaon Wholesale. Change its bearing stock or delivery time under **My available goods**.
6. In the retailer window, choose **Refresh this check**. The new supplier availability is read from the database. A forecast does not reserve or consume stock.
7. Sign in as Asha Grocery to test a different retailer, location, product and demand profile.

## Features and data model

- Session-based accounts with fixed retailer/supplier roles. One account represents one business; team members sharing the same business are not modelled yet.
- SQLite users, sessions, shared goods catalogue and per-business inventory.
- Each good has a unique SKU, stock unit and per-unit weight. Retailers and suppliers must select the same catalogue entry for matching.
- Retailer stock: quantity, selling price, typical daily sales. Remaining quantities and listed prices are visible in the authenticated business directory. Daily sales figures stay private.
- Supplier stock: quantity, supply price and delivery lead time for each good. Positive quantities are discoverable by authenticated users.
- Supplier profile: location, base delivery fee and extra fee per straight-line kilometre.
- Locations: manual coordinates, click-to-place map pin, or explicitly requested browser geolocation. Geolocation requires localhost or a secure browser context and user permission.
- Nearby supplier search: exact good match, positive availability and configurable 1–2,000 km radius. No unrelated goods or retail inventory are offered as supplier stock.
- Stock checks: delivery delay of 1–30 days, optional 30% demand increase, supplier outages and objective preference.
- Candidate plans: wait, each eligible individual supplier, and three greedy combinations (nearby, lower estimated landed cost, earlier delivery). Duplicate allocations are removed.
- JSON export of results, selected plan and calculation assumptions. The v1 standalone JSON stock import is replaced by account-owned inventory forms.

## Calculation contract

The Python backend is the source of truth for v2. Browser-supplied user IDs, stock quantities, prices or supplier quotes cannot override the authenticated retailer's stored data during a plan request.

- Opening stock + recovery arrivals − fulfilled demand = closing stock.
- Shipments arrive before that day's sales. Missed sales before a delivery cannot be recovered retroactively.
- Regular replenishment is unavailable during the selected horizon.
- Supplier availability bounds every allocated quantity. Plans do not buy more than useful demand within the horizon (rounded up to whole stock units).
- Procurement spend includes the goods themselves plus the supplier's base fee and per-km charge. It is **not** profit or the premium over normal procurement.
- Sales at risk = unfilled demand × retailer selling price. Protected sales are measured against waiting, not a guaranteed business outcome.
- Distance is Haversine straight-line distance. It is **not** road distance or travel time. Delivery times are supplier-entered commitments/estimates.
- Approximate freight emissions = shipped quantity × unit mass in tonnes × straight-line km × 0.18 kg CO₂e / tonne-km. The 0.18 factor is an illustrative configurable-in-code assumption, not a verified carrier measurement. It excludes whole-vehicle trips, return legs, handling and road detours.
- Balanced ranking weights are 30% procurement spend, 55% remaining revenue exposure, 15% estimated freight emissions, normalized across candidates. Other objectives are disclosed in the results.
- This is bounded candidate comparison, **not** a global optimization solver. No live routing, supplier verification, AI integration, payments or automatic dispatch is claimed. Formal stock requests and atomic reservations are implemented separately from planning previews.

## Map implementation

`dist/map.js` renders Web Mercator street tiles from [OpenStreetMap](https://www.openstreetmap.org/copyright), with visible attribution, pan, zoom, business pins and coordinate selection. Only visible tiles are requested, with browser caching and referrers preserved according to the [OSM tile usage policy](https://operations.osmfoundation.org/policies/tiles/). No external JavaScript library or map API key is required.

If street tiles cannot load, the interface explicitly says so and continues displaying projected location pins on a coordinate background. Supplier cards and distance-based filtering remain usable. Network availability does not change inventory calculations.

## Persistence and account isolation

- `data/demo.sqlite3`: persistent demo database, seeded only for missing demo accounts.
- `data/tarang.sqlite3`: separate non-demo database.
- User passwords are salted PBKDF2-HMAC-SHA256 hashes; sessions store only a hash of a random token and expire after 24 hours.
- HttpOnly, SameSite cookies; a custom mutation header and Origin checks; no CORS enabled.
- Auth attempts are rate limited in each running server process.
- Inventory ownership always derives from the session; request `user_id` fields cannot select another account.
- SQLite transactions, foreign keys and WAL mode support local multi-user access. Inventory changes replace a listing, not increment or decrement it.
- Business data is excluded from static serving and Git. The server only serves files under `dist/`.

This is a local multi-user prototype, not an internet-hardened deployment. Demo credentials are public. For a public deployment use the non-demo database, HTTPS, `TARANG_SECURE_COOKIE=1`, a supported production server/reverse proxy, backups, email verification and operational controls. Do not upload `dist/` alone to Sites: v2 needs the API and SQLite server. The old `.openai/hosting.json` describes only the earlier static prototype.

### Configuration

From this directory:

```bash
python3 server.py --host 127.0.0.1 --port 5173 --db /path/to/tarang.sqlite3
```

`--demo` explicitly seeds sample businesses. `HOST`, `PORT`, `TARANG_DB` and `TARANG_SECURE_COOKIE=1` are supported. Bind `--host 0.0.0.0` only when intentionally sharing the development server on a trusted local network; use the machine's LAN address from other devices.

## Verification

`npm test` runs the retained v1 engine/presentation checks, map projection checks, and v2 account, planning and HTTP-handler tests. The latter cover account isolation, session expiry/logout, persistence, parallel independent updates, SKU matching, unavailable suppliers, radius limits, inventory conservation, multi-supplier allocation, late arrivals, cookies, CSRF protections and private-file path rejection. Handler tests use in-memory HTTP streams so they run even in environments that disallow socket binding.

The existing PDF in `docs/` presents the earlier single-business Phase 1 prototype and has not been regenerated for v2. The v1 browser calculation modules remain for historical tests and that presentation generator; the current UI uses `backend/planner.py` through `/api/plan`.

## Source layout

- `server.py`: HTTP API, cookies, request protection and static serving
- `backend/store.py`: schema, accounts, validation, stock ownership and supplier discovery
- `backend/planner.py`: geographic distance, daily simulation and dynamic recovery candidates
- `dist/app.js`: retailer/supplier interfaces, inventory editing and planning
- `dist/map.js`: local mapping code and projection
- `tests/test_multiuser.py`: v2 service, calculation and HTTP-handler checks

Default registration maps now start in Kopargaon (19.885, 74.4762). Demo retailer and nearby supplier pins are illustrative locations around the town; Nashik and Mumbai listings remain regional alternatives. Existing untouched Pune-area demo locations migrate on startup without changing stock. Real accounts and manually relocated demo profiles retain their saved locations. The legacy `chakan@tarang.demo` login is retained for compatibility. Map centre reference: [Kopargaon on OpenStreetMap / Mapcarta](https://mapcarta.com/14878002).


## Nearby businesses, contacts, chat and requests

The first screen is **Nearby businesses**, centred on **Kopargaon (19.885, 74.4762)**. It includes all matching retailers and suppliers, including your business, zero-stock goods and businesses with no listings. Filter by radius, business type and good. The optional “My business location” search centre is explicitly chosen; Kopargaon is the default.

**Visible to signed-in businesses:** business name, role, address/location, email, optional phone, each good's remaining available quantity, listed price, stock unit, last update and supplier delivery days. Daily sales, credentials and sessions are not exposed. Add a phone number in **My business**; missing numbers are labelled rather than invented. Email is available even before a phone is added.

**Messages:** open a business and choose Chat. Conversations are stored in SQLite and readable only by their participants. New messages are polled every five seconds while the page is visible. Conversation lists show unread counts. Messages are limited to 2,000 characters, with cursor pagination for longer histories. There are no external email/SMS notifications or WebSocket guarantees.

**Requests:** choose a listed good and submit a quantity and optional note. A `TR-00001`-style reference, goods-price snapshot, parties, timestamps and status history are retained. Both retailers and suppliers can request stock from either type of business.

| Action | Who | Stock effect |
| --- | --- | --- |
| Send request | Requester | Pending only; stock stays available |
| Accept | Receiving business | Atomically subtracts the requested quantity from available stock; held as a reservation |
| Decline | Receiving business, while pending | No stock change |
| Cancel pending | Requester | No stock change |
| Cancel accepted | Either party | Reserved stock returns to the supplying business exactly once |
| Confirm received | Requester, after acceptance | Adds stock to the requester's inventory exactly once; status becomes received |

The server serializes acceptance and checks remaining quantity, so two simultaneous acceptances cannot reserve the same stock. Retried submissions use an idempotency key; repeated status actions do not move stock twice. Listings with accepted reservations cannot be removed until those requests are resolved. When editing stock manually, enter **available quantity excluding accepted reservations**.

On receipt, an existing inventory item's price and demand are preserved. A newly received good is created with the request's listed price and zero daily demand; the recipient should set their selling price and demand before planning. Delivery and payment are arranged in chat and are not processed automatically. Acceptance is an in-app stock commitment, not a verified legal contract or proof of payment. Physical handover is confirmed by the requester.

The planner remains a preview. Its supplier availability excludes stock already reserved through accepted requests; it does not automatically count accepted incoming goods as received.

### Try the full workflow

1. Restart with `npm start`. Sign in as **Kopargaon Hardware**.
2. Open **Nearby businesses → Kopargaon Wholesale → Goods & requests**.
3. Read the supplier's exact stock and contact details. Send a chat message and request a small bearing quantity.
4. In a separate private browser window, sign in as **Kopargaon supplier**. Open **Messages**, reply, then open **Requests** and accept.
5. Refresh the directory: available supplier stock has decreased by the accepted quantity.
6. After the demo handover, the retailer chooses **Confirm goods received**. Retailer stock increases; both parties see the history.
7. Alternatively, cancel an accepted request to verify that reserved stock is returned.

Existing databases are migrated in place on server startup (optional phone field, messages, read cursors, stock requests and event history). Existing users, credentials and stock are preserved. New directory/chat/request endpoints require authentication and use the same request protections as inventory updates.

## Regional logistics twin (v3)

The new default landing page is a role-specific **Dashboard**. The old inventory, directory, chat and stock-request workflows remain available.

### Accounts and dashboards

| Business role | Dashboard focus | Main action |
| --- | --- | --- |
| Retailer | Low-stock warnings, reserved/incoming quantities, requests | Test stock and delivery risks |
| Buyer | Incoming goods and purchase requests | Plan replenishment |
| Supplier | Listed goods and incoming requests | Update availability |
| Producer | Ready-to-dispatch goods and buyer demand | Manage ready stock |
| Warehouse | Available stock, reservations and inbound transfers | Manage warehouse goods |
| Transporter | Owned transport links and their availability | Create/edit links |

Registration now offers all six roles. Existing retailer/supplier accounts and credentials are unchanged. Additional demo accounts are `producer@tarang.demo`, `warehouse@tarang.demo`, `transporter@tarang.demo` and `buyer@tarang.demo`, using the same **TarangDemo123!** demo password. Demo mode adds a Kopargaon producer, warehouse, industrial buyer, carrier and nine example transport links. Stock and route edits are preserved across restarts.

### Transport links

Transporters can create and edit **their own** directed links between registered businesses. Other roles can inspect the regional network but cannot modify someone else's links.

A link stores origin, destination, operating distance in km, travel days, dispatch capacity in kg/day, base charge per dispatch, charge per km, fuel-cost share, freight emissions factor and availability. Each link belongs to a transporter. Disabling it removes it from future path searches; previously saved scenario snapshots retain the original model.

The map remains centred on Kopargaon. Lines show network connections and selected/disrupted links. They are **not verified road geometry or turn-by-turn routes**. Distances, travel times, rates and factors are supplied by users. A two-leg path through a warehouse models transshipment without consuming that warehouse's own stock. Its own available stock can separately act as a source for a transfer plan.

### Scenario laboratory

The guided flow is **choose goods → add a disruption → compare recovery**. Any role can inspect a receiving business's public stock and enter a hypothetical daily demand. Actual private daily sales of other businesses are never read. When inspecting your own retailer/buyer stock, the UI can prefill your saved daily sales.

Supported settings can be combined:

- Directed-link closures beginning on day 1 for a specified duration.
- Demand spikes, with a one-click +30% preset.
- Fuel-price increases affecting each link's stated fuel share, with a +20% preset.
- Extreme weather: extra travel days and a reduction in daily dispatch capacity, globally or on selected links.
- Inventory shortage: a percentage of the receiving business's opening stock made unavailable in simulation.
- Source/warehouse outage: removes that node as both a supply source and a transshipment point.

Every run compares an undisrupted lower-cost plan, the original source/route choices under disruption, and eight recovery candidates: keep planned routes, wait, reroute/combine, lower cost, protect sales, lower emissions, transfer warehouse stock and switch supply sources. Plans can split goods across multiple sources and departure days. Results show unfilled demand, days affected, sales at risk, procurement plus freight cost, estimated emissions, individual legs/arrival days, a network map and daily stock records. Saved checks are private to their author and can be reopened from the dashboard or exported as JSON.

### Model details and practical limits

- `backend/logistics.py` powers v3. Current available goods are treated as dispatch-ready on day 1; each transport link adds its travel days. The older supplier direct-delivery estimate is not added again to routed deliveries.
- Each candidate has its own source-stock ledger and a shared `(link, departure day)` capacity ledger measured in kg. Parallel/split shipments cannot reuse capacity or source stock within that candidate.
- A closed link may be waited out. Weather capacity loss reduces kg/day; weather delay applies per affected leg. Arrivals occur before demand on their arrival day. No late arrival retroactively satisfies an already missed sale.
- There is no invented future production or automatic replenishment. A producer's ready stock is finite, like other sources. Physical warehouse storage capacity, truck occupancy across multiple days and handling queues are not modelled.
- Transport cost per dispatch/leg is `(base + km × rate) × (1 + fuel_share × fuel_increase/100)`. Goods cost is added once at the source. It is not a profit calculation.
- Freight emissions are `quantity × mass_kg / 1000 × route_km × carrier_factor`, summed across legs. Defaults are illustrative, not verified carrier measurements.
- Search is bounded to 12 simple paths per source, three legs per path, 1,000 path expansions per source and 240 dispatches per candidate. Results are heuristic feasible comparisons, not a certified global optimum. A dispatch-limit warning is returned if reached.
- Each run considers one good and one receiving business. Forecasts across different users are independent; they do not reserve transport capacity or stock. Use the existing formal request workflow for real stock commitments. Accepted incoming stock is counted only after receipt confirmation.
- Weather, road closures and fuel prices are manually entered scenarios, not live API feeds. This is an implemented lightweight regional twin, not a live logistics tracking service.

### Languages

The compact selector at the top right switches **English / हिन्दी / मराठी**. It persists on that browser and changes interface labels, core workflow explanations, scenarios, roles and statuses without clearing form inputs. Business names, catalogue entries, free-form notes and conversations stay in their original language. It does not auto-translate business messages. Additional Indian languages are not currently included. Native browser validation and user-created content can follow the browser's own language settings.

### New verification

`tests/test_logistics.py` checks all disruption types, waiting for reopened links, alternative paths, warehouse transfers, source switching, shared daily capacity, stock conservation, role permissions, private saved scenarios and non-mutating previews. `tests/i18n.test.mjs` checks Hindi/Marathi workflow coverage, English fallback, preservation of business strings and complete dictionary pairs. Existing account, chat and request tests still run under `npm test`.

Schema upgrades add a `business_type` discriminator for new roles while preserving legacy account storage, plus `transport_links` and `scenario_runs` tables. Existing inventory, requests, messages and sessions are preserved. Restart the Python server after updating.

### Buyer impact and recovery ranking

Buyer accounts represent businesses procuring goods for their operations. Their scenario results show unmet quantities before disruption, on planned routes and after recovery, plus additional demand fulfilled. They do not present the good's listed price as lost operating revenue. The JSON retains legacy listed-price exposure fields for compatibility; these are not buyer revenue estimates. All roles now rank candidates using unmet quantity, spending and emissions, so a zero listed price does not remove the demand objective. Each check still models one receiving business and one good, with daily demand rather than individual order deadlines. Saved scenario settings carry into the edit form.

### Urdu interface

The top-right language selector now includes اردو (Urdu). The choice persists in the browser. Urdu covers the existing translation dictionary, switches the document to RTL, and restores LTR for English, Hindi and Marathi. Map coordinates and numeric/contact inputs retain LTR behavior. User-entered names and conversations are not translated. No external font download is required; system Arabic fonts are used.

### Interactive demonstration UI

Demo mode (`npm start`) presents one-click account cards for all six business roles plus Asha Grocery. These use the existing seeded users and preserve their stock across restarts. Normal non-demo hosting does not expose these cards. The dashboard now includes quick navigation to businesses, requests and chat, and seven-day coverage meters for low-stock goods. Road-closure presets reveal the relevant route selection.

From the workspace root, `bash deploy/push-ui.sh` uploads only UI assets to an already installed Azure tarang-app container. It backs up the existing UI and never uploads SQLite data or changes Caddy. The first-install script remains separate.

### Stock audience controls

Open **Stock privacy** to see all registered businesses with permission to view your goods and choose all signed-in businesses, an explicit allowlist, or only yourself. Policy applies to all goods for that business, including quantities and prices. Existing accounts retain the previous all-business visibility until changed; all-business access includes future registrations. This is a permission list, not a record of actual viewers, and account identity is not independently verified.

Restrictions are enforced on directory/detail/chat stock, supplier search, logistics inputs and new requests. Saved scenarios involving sources whose access was revoked cannot be reopened. Existing trade records remain accessible to their participants; previously downloaded or seen information cannot be recalled. Contacts, location, catalogue definitions and transport links remain visible.

The audience map previews permitted businesses, and business details opened from discovery, chat or requests show both trading parties on a map. Pins are locations, not a verified route. Deploy backend and frontend together and restart the server for the schema migration; the UI-only push script is insufficient for this feature.
