// Builds docs/Report_Rashad_Hummatov_SWE.docx in the same style as my earlier course report.
// Usage: node tools/report/build_report.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType,
  AlignmentType, HeadingLevel, BorderStyle, ShadingType, LevelFormat, Footer, PageNumber,
  PageBreak, ExternalHyperlink,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const BLUE = "1F3863";
const LIGHT = "DEEAF6";
const CONTENT = 9026; // A4 width minus 2 x 1 inch, in DXA

// ---------- small helpers ----------

// "**bold** normal `code`" -> runs
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith("`")) out.push(new TextRun({ text: t.slice(1, -1), font: "Consolas", size: 20, ...base }));
    else out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}
const P = (text, opts = {}) => new Paragraph({ children: runs(text), spacing: { after: 140 }, ...opts });
const H1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
const H2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
const B = (text, level = 0) => new Paragraph({ children: runs(text), numbering: { reference: "dots", level }, spacing: { after: 60 } });
const N = (text) => new Paragraph({ children: runs(text), numbering: { reference: "nums", level: 0 }, spacing: { after: 60 } });
const pageBreak = () => new Paragraph({ children: [new PageBreak()] });

let tableNo = 0, figureNo = 0;

function tableCaption(text) {
  tableNo += 1;
  return new Paragraph({
    keepNext: true, spacing: { before: 120, after: 80 },
    children: [new TextRun({ text: `Table ${tableNo}: `, bold: true, size: 20 }), ...runs(text, { size: 20 })],
  });
}

function table(caption, widths, rows, opts = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const scale = CONTENT / total;
  const w = widths.map((x) => Math.floor(x * scale));
  w[w.length - 1] += CONTENT - w.reduce((a, b) => a + b, 0);
  const line = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
  const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const trs = rows.map((r, i) => new TableRow({
    tableHeader: i === 0,
    cantSplit: true,
    children: r.map((cell, j) => new TableCell({
      width: { size: w[j], type: WidthType.DXA },
      shading: (i === 0 || (opts.highlight && opts.highlight.includes(i))) ? { fill: LIGHT, type: ShadingType.CLEAR, color: "auto" } : undefined,
      margins: { top: 50, bottom: 50, left: 90, right: 90 },
      borders: { top: i === 0 ? line : none, bottom: line, left: none, right: none },
      children: [new Paragraph({ children: runs(String(cell), { size: 18, bold: i === 0 ? true : undefined }) })],
    })),
  }));
  return [tableCaption(caption), new Table({ width: { size: CONTENT, type: WidthType.DXA }, columnWidths: w, rows: trs }),
    new Paragraph({ spacing: { after: 120 }, children: [] })];
}

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}

function figure(file, caption, maxW = 600, maxH = 560) {
  figureNo += 1;
  const img = pngSize(path.join(ROOT, file));
  let w = maxW, h = Math.round(img.h * maxW / img.w);
  if (h > maxH) { h = maxH; w = Math.round(img.w * maxH / img.h); }
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120 },
      children: [new ImageRun({ type: "png", data: img.data, transformation: { width: w, height: h },
        altText: { title: caption, description: caption, name: path.basename(file) } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 180 },
      children: [new TextRun({ text: `Figure ${figureNo}: ${caption}`, italics: true, size: 18, color: "44546A" })] }),
  ];
}

// appendix figures are numbered A1, A2 ...
let appNo = 0;
function appFigure(file, caption) {
  appNo += 1;
  const img = pngSize(path.join(ROOT, file));
  const w = 600, h = Math.min(Math.round(img.h * w / img.w), 640);
  const ww = Math.round(img.w * h / img.h);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160 },
      children: [new ImageRun({ type: "png", data: img.data, transformation: { width: Math.min(w, ww), height: h },
        altText: { title: caption, description: caption, name: path.basename(file) } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 },
      children: [new TextRun({ text: `Figure A${appNo}: ${caption}`, italics: true, size: 18, color: "44546A" })] }),
  ];
}

// ---------- content ----------

const cover = [
  ...Array.from({ length: 14 }, () => new Paragraph({ children: [] })),
  ...[
    "Project Report: THE BEAR – Inventory and Order System for a Small Shop",
    "Rashad Hummatov",
    "Azerbaijan Technical University",
    "Engineering Mathematics and Artificial Intelligence / I/M666i4",
    "Software Engineering",
    "29.11.2026",
  ].map((t) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new TextRun(t)] })),
  pageBreak(),
];

const intro = [
  H1("Introduction"),
  P("The goal of this project was to take one small software system through the main stages of software engineering: requirements, analysis and design, implementation, testing and change management, and to keep all of these consistent with each other. The brief says clearly that the engineering work counts more than the size of the program, so I kept the system small and spent most of the time on the documents and the tests."),
  P("I chose idea 7 from the pool, *Inventory and Order System for a Small Shop*, and made it concrete: **THE BEAR**, a small shop that sells honey, tea, coffee and pantry goods (oats, jam, nuts, olive oil). A small shop with phone orders, a few suppliers and real price changes gave me all five \"things to consider\" from the brief: low-stock alerts, partial deliveries, returns, price changes over time and the order life cycle."),
  P("**Environment:** Python 3.8 on Windows with Flask 3.0 and SQLite, pytest 8 with pytest-cov for tests, PlantUML for all diagrams, Git and GitHub for version control, issues and pull requests, and GitHub Actions for continuous integration (Python 3.10 and 3.12 on Ubuntu). Every number in this report comes from the last full test run. The full documents (requirements, models, test report, traceability matrix, change request, code review, reflection) are in the `docs` folder of the repository; this report summarises them. Screenshots of the running system are in Appendix A."),
  new Paragraph({ spacing: { after: 140 }, children: [new TextRun({ text: "Repository: ", bold: true }),
    new ExternalHyperlink({ link: "https://github.com/RashadHummatov85/the-bear-shop",
      children: [new TextRun({ text: "https://github.com/RashadHummatov85/the-bear-shop", style: "Hyperlink" })] })] }),
];

const problem = [
  H1("1. Problem and Scope"),
  P("**The shop:** the owner works together with two assistants. Stock was written on paper and supplier orders were made by looking at the shelves. Customers often phone in an order and pick it up later. Three things went wrong regularly: shelves were empty before anyone noticed, phone orders were sold to walk-in customers because nobody had put them aside, and when a supplier delivered only part of an order nobody knew what was still missing."),
  P("**Users:** the owner (full rights) and the shop assistants (customer orders, counting, receiving deliveries). Customers and suppliers are stakeholders but do not use the system. I deliberately kept only two roles; in an earlier attempt with more user types the screens became confusing (see the reflection)."),
  P("**In scope:** stock with minimum and target per item, low-stock alerts and a shopping list per supplier, supplier orders with partial and damaged deliveries, customer orders from the phone call to the pickup, returns within 14 days, price history with planned price changes, a start page with key numbers."),
  P("**Out of scope (Won't):** online shop, payments and cash register, several shops, sending e-mails or SMS, barcode scanning, items sold by weight, VAT. Writing these down as *Won't* requirements made the decision visible instead of silently leaving things out."),
];

const reqs = [
  H1("2. Requirements"),
  H2("2.1 Elicitation"),
  P("I derived the requirements from three sources: the hints in the brief, two existing systems and one design concept."),
  B("**Loyverse POS** (free point-of-sale app with inventory): low-stock notifications, purchase orders that can be received in parts, and counts that store only the difference. I took the partial receive and the count idea."),
  B("**Odoo Inventory and Purchase** (open source ERP): reordering rules with a minimum and a maximum that also count quantities already ordered, and backorders for the rest of a split receipt. I took the min/target rule including \"on the way\" and the idea that the rest of an order stays open until it arrives or is closed."),
  B("**Parcount** (a UI concept for kitchen inventory on Behance): a counting mode with a very large +/− stepper, level bars against the minimum and supplier order \"tickets\". I took the visual style and these three components."),
  P("Both real systems are far bigger than what a small shop needs, which helped me decide what to leave out. Where the brief was vague I made an assumption with a short reason; there are ten, for example *customers pay at pickup, so stock goes down at pickup and not at confirmation* (A-04) and *low stock is judged on what is free to sell, not on what is on the shelf* (A-10)."),
  H2("2.2 Specification"),
  P("Functional requirements are written as \"shall\" statements with unique IDs (FR-01 to FR-39), and non-functional ones as NFR-01 to NFR-08 with a way to measure each. Everything is prioritised with MoSCoW and every Must requirement has acceptance criteria with concrete numbers."),
  ...table("Requirements by priority", [3, 1.2, 1.2, 1.2, 1.2, 1.2], [
    ["", "Must", "Should", "Could", "Won't", "Total"],
    ["Functional", "19", "10", "5", "5", "39"],
    ["Non-functional", "5", "3", "–", "–", "8"],
  ]),
  ...table("Examples of Must requirements and their acceptance criteria", [1, 3.2, 4], [
    ["ID", "Requirement (short)", "Acceptance criterion (example)"],
    ["FR-04", "Status Out / Low / OK from free to sell and minimum", "Minimum 5: free 6 → OK, 5 → Low, 1 → Low, 0 → Out"],
    ["FR-11", "Shopping list: target − free − on the way, if free + on the way ≤ minimum", "Min 2, target 6, free 1, nothing coming → buy 5; with 3 on the way → buy 0"],
    ["FR-13", "Receive a supplier order in parts; never more than still expected", "Order 10: receive 4 → Partly received; receive 11 at once → refused, nothing saved"],
    ["FR-21", "Confirm a customer order only if enough is free to sell", "3 combs, order A confirms 2, order B for 2 → refused, B stays New"],
    ["FR-25", "Returns within 14 days after pickup, at most what was bought", "Day 14 accepted, day 15 refused; returning 3 of 2 refused"],
    ["FR-30", "Orders keep the price they were made with", "Order at €8.00, price changes to €9.50 → old order stays €8.00"],
  ]),
  ...table("Non-functional requirements and how they are measured", [1, 1.6, 3.4, 3], [
    ["ID", "Type", "Requirement", "Measured by"],
    ["NFR-01", "Performance", "Every page in under 1 s with the demo data", "System test TC-69 times 13 pages"],
    ["NFR-02", "Usability", "Create and confirm an order with one form; plain shop words", "TC-64 (one POST gives a Confirmed order)"],
    ["NFR-03", "Security", "Salted password hashes; owner pages return 403 to assistants", "TC-60, TC-63, TC-70"],
    ["NFR-04", "Integrity", "One transaction per action; stock can never be negative", "TC-71 and CHECK constraints"],
    ["NFR-05", "Accuracy", "Money stored in whole cents", "TC-03, TC-04, TC-06, TC-74"],
    ["NFR-06", "Maintainability", "Service layer line coverage ≥ 85 %; all SQL in one module", "Coverage report: 98 %"],
    ["NFR-07", "Portability", "Python 3.8+ on Windows and Linux, tests in CI", "GitHub Actions on Ubuntu"],
    ["NFR-08", "Privacy", "Only customer name and optional phone are stored", "TC-76 checks the table columns"],
  ]),
  P("**The requirement I got wrong first** was the low-stock rule. My first idea compared *in stock* with the minimum, but a confirmed phone order can take the last jars while the shelf still looks full. Walking through the use case \"create and confirm a customer order\" showed the problem before any code existed, so the rule was changed to *free to sell* and the shopping list subtracts what is already *on the way*."),
];

const design = [
  H1("3. Analysis and Design"),
  P("All diagrams are written in PlantUML, so the sources are text files in the repository next to the code. The models document has 17 diagrams; the most important ones are shown here. Every diagram there has one or two sentences on what it shows and which decision it supports."),
  H2("3.1 Use cases"),
  ...figure("docs/diagrams/png/use_cases.png", "Use case diagram: two actors and twelve use cases (UC-12 was added by the change request)", 560, 470),
  P("The owner inherits everything the assistant can do and has four extra use cases (send and close supplier orders, change prices, manage items and suppliers). Because the rights follow the use cases exactly, the web layer needs only one check (`owner_only`). Five use cases are written out in full with preconditions, main flow, alternative flows and postconditions: create a customer order, move it through its life cycle, register a return, send a supplier order and receive a delivery."),
  H2("3.2 Customer order life cycle"),
  ...figure("docs/diagrams/png/state_customer_order.png", "State machine of a customer order; every transition names its requirement", 520, 520),
  P("The customer order is the most important entity, because it is where stock, prices and customers meet. Units are only *kept aside* while an order is Confirmed or Ready and are *taken* from stock at pickup. The allowed transitions are coded as one table in `orders.py`, so the diagram and the code can be compared line by line, and the test TC-05 checks all 36 combinations of (old status, new status). Supplier orders have their own, simpler state machine (Sent → Partly received → Received, plus Closed and Cancelled)."),
  H2("3.3 Data model"),
  P("The domain model has 14 concepts and each one is exactly one table in the logical ERD (USER, SUPPLIER, PRODUCT, PRICE, STOCK_MOVEMENT, CUSTOMER, CUSTOMER_ORDER, ORDER_LINE, ORDER_EVENT, RETURN, PURCHASE_ORDER, PO_LINE, DELIVERY, DELIVERY_LINE). *Price* is its own entity and not a field of the item, because the brief asks for price changes over time; *Delivery* is its own entity because one supplier order can arrive in several parts. The schema is in 3NF: single-column keys, natural keys kept as UNIQUE constraints, and no non-key column depending on another (for example the supplier name is not repeated in the products table). Prices copied into order lines are not denormalisation, because they store a different fact: the price agreed for that order."),
  ...table("Stored values that could be computed, and why they are kept", [2.4, 2.6, 4.6], [
    ["Column", "Could be computed from", "Why it is stored"],
    ["products.on_hand", "sum of stock_movements", "Read on almost every page; CHECK (on_hand ≥ 0) stops selling stock that is not there. Always changed in the same transaction as the movement row."],
    ["po_lines.qty_received / qty_rejected", "sums of delivery_lines", "Needed for \"still to come\" and for the status after each delivery; CHECK (qty_received ≤ qty_ordered) refuses over-deliveries in the database itself."],
  ]),
  P("*Kept aside* and *on the way* are not stored at all; they are computed from the open orders in one query, so they can never be out of date."),
  H2("3.4 Architecture and design classes"),
  ...figure("docs/diagrams/png/architecture.png", "Layered architecture: Flask routes and templates, services with the business rules, repositories with all SQL", 520, 420),
  P("The presentation layer only reads form fields, calls a service and chooses a page. All rules live in the service layer and are reported to the user through one exception type (`ShopError`) whose message is shown as it is. The data layer is the only place with SQL. This is what made it possible to test most rules without a browser."),
  ...table("Design patterns in the design class diagram", [2.2, 2.8, 4.6], [
    ["Pattern", "Where", "Why"],
    ["Facade", "`Shop`", "The web layer talks to one object holding all services; tests build a whole shop with an in-memory database in one line."],
    ["Strategy", "`ReorderRule` / `MinTargetRule`", "The \"when is it low and how much to buy\" rule can be swapped (e.g. for one based on sales speed) without touching the stock service; tested alone by the decision table TC-02."],
    ["Repository", "`ProductRepo`, `OrderRepo`, …", "All SQL in `repos.py` (NFR-06); services contain only rules."],
    ["State table", "`NEXT` in `orders.py`", "The life cycle is data instead of if-chains, so it matches the state machine and can be tested completely."],
    ["Dependency injection", "`Clock` / `FixedClock`", "Tests can move time forward to check the 14-day return window, late deliveries and the 3-day pickup reminder."],
  ]),
  H2("3.5 Key scenario"),
  ...figure("docs/diagrams/png/seq_04_create_confirm.png", "SD-04: creating and confirming a customer order, with the \"not enough stock\" error path", 600, 560),
  P("There are nine sequence diagrams and every use case appears in at least one of them. Two of them include an error path: SD-04 above (the transaction is rolled back and the order stays New) and SD-06 (receiving more than is still expected is refused before anything is written)."),
  H2("3.6 Alternatives I considered"),
  ...table("Design alternatives", [3.2, 6], [
    ["Option", "Why not chosen"],
    ["ORM (SQLAlchemy) instead of hand-written repositories", "One more library; the schema is small and plain SQL stays readable."],
    ["Single-page app with a JSON API", "More code for the same screens; server-rendered pages are enough for one computer in a shop."],
    ["Only stock movements, compute stock each time", "Cleaner in theory, but every page would sum the whole history (see Table 4)."],
    ["Take stock at confirmation instead of at pickup", "A cancelled order would then need a fake return movement, and the history would show sales that never happened."],
  ]),
];

const impl = [
  H1("4. Implementation"),
  P("The system is a Flask web application with an SQLite database: about 1,800 lines of Python in `src/thebear` plus Jinja templates and one CSS file. The first start creates a database with 30 days of demo history (sales, two supplier deliveries, price changes, a return, a late supplier order), produced through the same services the users call, so the demo data obeys the same rules."),
  P("**How the rules are protected.** Every action that changes stock runs inside one database transaction (`with self.con:`), so when a rule fails halfway nothing is saved. Important rules are also checked by the database: stock cannot be negative, a target must be higher than the minimum, more cannot be received than was ordered, and only valid status values are allowed. Money is kept in whole cents; text input like \"4,50\" is parsed with `Decimal` and converted once."),
  P("**User interface.** The colours, fonts and components follow the Parcount concept: tomato red for actions, brass for highlights, a dark top bar, condensed headings, level bars with a black mark at the minimum, a big counter for counting and supplier orders shown as tickets. I used plain shop words on every screen (\"free to sell\", \"on the way\", \"picked up\") instead of terms like SKU or PO. After the first version the pages felt like a wall of text, so I added a photo for every item and photo cards for the four shelves."),
  ...figure("docs/screenshots/02_today.png", "The Today page: key numbers, shelves, items running low with order buttons, alerts and a suggested supplier order", 600, 520),
  P("**Where the code differs from the first design.** Supplier orders have no draft state, because when I tested it as the owner the extra step only caused confusion; the state machine was updated. The list of alerts on the start page is built in the web layer from three services instead of in its own service; it is presentation logic, so I accepted that (code review point 15). Which items were already counted during a counting round is kept in the browser session, not in the database."),
];

const testing = [
  H1("5. Testing"),
  H2("5.1 Strategy"),
  ...table("Test levels", [1.6, 4.2, 3.4], [
    ["Level", "What is tested", "How"],
    ["Unit", "Single rules: low-stock rule, amount to buy, money parsing, life-cycle table", "pytest, no database"],
    ["Integration", "Services with repositories on a real SQLite database in memory", "Fixture with 2 suppliers, 3 items and a fixed date (20.11.2026)"],
    ["System", "The whole app over HTTP: login, forms, roles, page content, speed", "Flask test client on the full demo data"],
    ["Manual", "Look and feel, clicking through in a browser", "After each feature; found defect D-07"],
  ]),
  P("Every test carries a marker `@pytest.mark.tc(\"TC-15\", \"FR-21\", \"UC\")` with its test case ID, the requirements it verifies and the technique used. A hook in `conftest.py` writes every result to `docs/test_results.csv`, and a small script turns that file into the test case table and the traceability matrix. This way the documents cannot drift away from the code: if a test fails or loses its requirement, it shows up in both documents after the next run."),
  P("**Entry criteria:** the requirement has acceptance criteria and the feature runs on the demo data. **Exit criteria:** all tests pass locally and in CI, every Must requirement has a passing test, service coverage is at least 85 %, and no High or Medium defect is open."),
  H2("5.2 Test design techniques"),
  P("Test cases were derived from the requirements with five techniques. Equivalence partitioning was used for valid and invalid input (money strings, counted numbers, price rules, new items). Boundary value analysis was used wherever a requirement has a limit: free to sell around the minimum, returns on day 13, 14 and 15, confirming exactly the amount that is free, receiving 10 or 11 of 10, and the pickup reminder at 72 and 73 hours. State transition testing covers both life cycles, and use-case based tests follow the main and alternative flows. The amount to buy was tested with a decision table:"),
  ...table("Decision table for the amount to buy (minimum 5, target 20), test case TC-02", [1, 3.6, 2.6, 2.6], [
    ["Rule", "Free + on the way ≤ minimum?", "Amount to buy", "Test rows"],
    ["R1", "yes, nothing on the way", "target − free", "(3, 0) → 17; (0, 0) → 20"],
    ["R2", "yes, something on the way", "target − free − on the way", "(3, 1) → 16; (3, 2) → 15"],
    ["R3", "no, enough on the way", "0", "(3, 3) → 0"],
    ["R4", "no, free is above the minimum", "0", "(6, 0) → 0"],
  ]),
  H2("5.3 Results"),
  ...table("Result of the last full test run", [5, 3], [
    ["", "Number"],
    ["Test cases (IDs)", "77"],
    ["Test runs including parameters", "160"],
    ["Passed / failed", "160 / 0"],
    ["Equivalence partitioning / boundary values / decision table / state transition / use case", "21 / 15 / 2 / 10 / 29"],
    ["Line coverage total / service layer only", "93 % / 98 %"],
  ], { highlight: [3] }),
  P("The traceability matrix links every requirement to its use case, diagram, class, code module and test cases. Every Must requirement is fully traced and passing. Two Should requirements have no test case on purpose, because they are not behaviour of the program: NFR-06 is checked by the coverage report and NFR-07 by the CI run. No test is without a requirement."),
  P("**What the coverage number does and does not say.** 98 % on the services means almost every line of the rules was run by at least one test. It does not mean the results were checked correctly: three of my defects were tests that ran the right lines but expected the wrong value. It also says nothing about combinations (`receive()` is fully covered, but only the boundary tests make sure 11 of 10 is refused), and it cannot find missing features; that is the job of the traceability matrix. The lines missing in `web.py` are mostly error branches of forms."),
  H2("5.4 Defects"),
  P("Ten defects were found and fixed during development; all of them are in the defect log with how they were found and fixed. Six were mistakes in my own tests, mostly wrong expected values, which taught me to write the expected value from the acceptance criterion before writing the test code. The most interesting ones:"),
  ...table("Selected defects", [0.9, 1, 4.2, 3.2], [
    ["ID", "Severity", "Defect", "Found by"],
    ["D-01", "High", "Every page using the shared macros crashed (`STATUS_WORDS` undefined) because Jinja imports macros without the page context", "Smoke test of all pages"],
    ["D-05", "Medium", "The \"buying price went up\" warning returned 0 for items younger than 14 days", "Unit test TC-53"],
    ["D-07", "Medium", "Shelf cards showed `<built-in method items>` instead of a number, because `s.items` is the dict method in Jinja", "Looking at the page"],
    ["D-10", "Low (test)", "A test that shows float rounding passed on Python 3.8 but failed on 3.12, where `sum()` adds floats more precisely", "CI on a second Python version"],
  ]),
];

const cr = [
  H1("6. Change Request"),
  P("The brief grades the handling of a change request but does not give one, so I wrote one from the owner's point of view after the first version was finished:"),
  new Paragraph({ indent: { left: 567, right: 567 }, spacing: { after: 140 }, children: [new TextRun({ italics: true, text: "\"Some customers phone in an order and then do not come. The jars stay packed behind the counter for a week and we tell other customers that we have none. I want to see these orders without searching, so we can call the customer or cancel the order.\" (CR-01)" })] }),
  ...table("Options for CR-01", [3.6, 4.6, 1.4], [
    ["Option", "Risk", "Decision"],
    ["A. Cancel Ready orders automatically after 3 days", "A customer who is one day late loses the order without anyone noticing; stock moves without a user action", "Rejected"],
    ["B. Show orders waiting more than 3 days as an alert and a badge; people decide", "Low: nothing changes automatically, uses the existing cancel step", "Chosen"],
    ["C. SMS reminder to the customer", "Needs an SMS service and consent; out of scope (FR-38)", "Rejected"],
  ], { highlight: [2] }),
  P("**Impact analysis.** One new Should requirement (FR-34). New use case UC-12 and sequence diagram SD-09; a sub-state *NotPickedUp* inside *Ready* in the state machine; one new method in the design class diagram. The domain model and the database did not change, because the time an order became Ready is already in the order history. About 40 lines of code, three new test cases (TC-80 to TC-82, including the 72/73-hour boundary), and one new row in the traceability matrix. The estimate was 1.5 hours; the real effort was about 1 hour for code and tests and 1 hour for updating the documents."),
  P("The change was done on its own branch: first the baseline models without CR-01 were committed, then the code with its tests, then the updated diagrams and documents, so the Git history shows exactly which artifacts the change touched."),
];

const process = [
  H1("7. Process"),
  P("**Version control.** The repository has 44 commits with one topic each and clear messages. Every part of the work was done on its own branch (`feature/core`, `feature/web`, `docs/requirements`, `docs/models`, `test/test-cases`, `feature/cr-01-pickup-reminder`, `docs/test-report`, `review/code-review`, `docs/pdfs`, `fix/float-example`) and merged through nine pull requests that close the matching issues."),
  P("**Task board.** Fourteen GitHub issues with labels (code, docs, process, change-request) and a milestone \"Submission\" show the plan and the progress; all are closed now."),
  P("**Continuous integration.** GitHub Actions runs all tests on every push and pull request on Python 3.10 and 3.12. Locally `run_tests.ps1` runs everything with one command and also writes the coverage report and the results file for the test report. CI found two problems I would not have seen on my laptop: Python 3.9 was no longer available on the runner, and defect D-10."),
  P("**Code review.** I went through my own code with a 24-point checklist (correctness, security and privacy, design and readability, tests and process). It found three issues:"),
  ...table("Code review findings", [0.9, 4.6, 1, 3.1], [
    ["ID", "Finding", "Severity", "Result"],
    ["R-01", "A missing supplier or item field in two forms caused error 500 instead of a message", "Medium", "Fixed, new test TC-79"],
    ["R-02", "The Flask secret key was a fixed string in the code", "Low", "Now read from an environment variable"],
    ["R-03", "No CSRF tokens on forms", "Low", "Accepted: one computer in the shop (A-09)"],
  ]),
];

const concl = [
  H1("8. Conclusion"),
  P("**Result.** THE BEAR covers all Must requirements and most Should and Could requirements. The owner sees in one place what is running low, orders it in two clicks, receives deliveries in parts, and the assistants handle phone orders without selling the same jar twice. All 160 tests pass, every Must requirement is traced from the specification to the code and its tests, and the change request was handled with an impact analysis and updated artifacts."),
  P("**Limitations.**"),
  B("Only one user at a time (single-threaded server with one SQLite connection) and no CSRF protection; fine for one shop computer, not for a network."),
  B("No payments, no VAT and no items sold by weight, so it does not replace a cash register."),
  B("The demo data is invented; the system was tested by me in the role of the owner and the assistant, not by a real shop."),
  B("Counting progress is lost when the browser is closed."),
  P("**What I learned.** The most expensive mistake was not in the code but at the start: I chose a scope with too many user types and lost two days before I made it smaller. Writing acceptance criteria with concrete numbers paid off twice, because they became the test cases almost directly. Generating the test report and the traceability matrix from markers on the tests kept the documents honest, and running CI on a second Python version found a bug I could not have found on my own machine. The full reflection is in `docs/07_reflection.pdf`."),
  P("**Use of AI tools.** I used an AI assistant (Claude) during the whole project. It wrote first versions of most of the code, the tests, the diagrams and drafts of the documents, and helped me find and explain bugs. I decided the topic, the scope, the two roles and the shop, checked every feature in the browser and asked for changes when something was confusing (simpler words, photos, the *Order more* button, the pickup reminder). I read the generated code and documents, ran all tests and changed what did not match what I wanted. The problems I ran into are listed in Appendix B."),
];

const refs = [
  H1("References"),
  ...[
    "[1] Sommerville, I. (2016). Software Engineering (10th ed.). Pearson.",
    "[2] Gamma, E., Helm, R., Johnson, R., & Vlissides, J. (1994). Design Patterns: Elements of Reusable Object-Oriented Software. Addison-Wesley. (Facade, Strategy)",
    "[3] Fowler, M. (2002). Patterns of Enterprise Application Architecture. Addison-Wesley. (Repository)",
    "[4] Loyverse POS – inventory management and purchase orders. https://loyverse.com",
    "[5] Odoo Inventory and Purchase documentation (reordering rules, receipts and backorders). https://www.odoo.com/documentation",
    "[6] Omni Sense (2026). Parcount – Inventory counts and food cost for kitchens. Behance (design concept).",
    "[7] Flask documentation. https://flask.palletsprojects.com",
    "[8] pytest documentation. https://docs.pytest.org",
    "[9] PlantUML language reference. https://plantuml.com",
    "[10] Unsplash License (item photos). https://unsplash.com/license",
  ].map((t) => new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: t, size: 20 })] })),
];

const appA = [
  pageBreak(),
  H1("Appendix A: Screens of the System"),
  P("Screenshots of the running system with the demo data (taken with `tools/screenshots.py`). The system can be started with `python run.py`; demo accounts are listed in the README."),
  ...appFigure("docs/screenshots/01_login.png", "Login page with the two demo accounts"),
  ...appFigure("docs/screenshots/03_stock.png", "Stock: in stock, kept aside, free to sell, level against minimum, status and what is on the way (FR-03, FR-04)"),
  ...appFigure("docs/screenshots/04_count.png", "Count mode with the big counter, shelf queue and the hint against the minimum (FR-06)"),
  ...appFigure("docs/screenshots/05_new_order.png", "New customer order: items with steppers and a running total; save and confirm in one step (FR-19, NFR-02)"),
  ...appFigure("docs/screenshots/06_order.png", "An order that is Ready but not picked up for 5 days, with life-cycle steps and history (FR-20, FR-24, FR-34)"),
  ...appFigure("docs/screenshots/07_restock.png", "Supplier order builder: amounts filled in to target, warning for a late delivery and for a price rise (FR-11, FR-18, FR-32)"),
  ...appFigure("docs/screenshots/08_delivery.png", "A partly received supplier order: arrived, damaged and still to come (FR-13, FR-14, FR-15)"),
  ...appFigure("docs/screenshots/09_prices.png", "Prices: margin per item against the 35 % target and recent price changes (FR-31)"),
  ...appFigure("docs/screenshots/10_price_edit.png", "Price of one item: split into buying price and margin, simulator, history with a planned price (FR-28, FR-29)"),
];

const appB = [
  pageBreak(),
  H1("Appendix B: Problems Encountered"),
  P("These are the main problems I ran into during the project and how I solved them:"),
  ...table("Problems and fixes", [3, 3.4, 3.4], [
    ["Problem", "Cause", "Fix"],
    ["The first versions of the project were confusing to use", "Too many user types and screens for the time I had", "Started again with one small shop and two roles; kept only what the brief's hints ask for"],
    ["Decaf beans were out of stock but could not be ordered", "Six bags were on a late supplier order, so the shopping list correctly said \"buy 0\"", "Added *Order more* with a warning and a *Late* badge (FR-18)"],
    ["Every page crashed after adding badges", "Jinja imports macros without the page context (D-01)", "Imported the macros `with context`"],
    ["The pages looked like only text", "No pictures in the first version", "Added free Unsplash photos for every item and photo cards for the shelves"],
    ["The class diagram did not render", "PlantUML refuses to mix a database symbol with classes by default", "Added `allowmixing` to the diagram"],
    ["Editing diagram files with a script did nothing", "The files had Windows line endings, so the search text never matched", "Normalised line endings before replacing, or used line-based edits"],
    ["The first CI run failed before any test ran", "Python 3.9 is no longer available on the GitHub runner", "Test on Python 3.10 and 3.12 instead"],
    ["One test failed only in CI", "`sum()` of floats is exact on Python 3.12 (D-10)", "Add the floats in a plain loop so the rounding error shows on every version"],
    ["The screenshot script captured the login page", "The helper logged in after the app had already checked the session", "Also set the user for the current request"],
  ]),
];

// ---------- document ----------

const doc = new Document({
  creator: "Rashad Hummatov",
  title: "Project Report: THE BEAR – Inventory and Order System for a Small Shop",
  styles: {
    default: { document: { run: { font: "Calibri", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Calibri", size: 30, bold: true, color: BLUE },
        paragraph: { spacing: { before: 300, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Calibri", size: 26, bold: true, color: BLUE },
        paragraph: { spacing: { before: 220, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [
      { reference: "dots", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "nums", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ],
  },
  sections: [
    { properties: { page: { margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } }, children: cover },
    {
      properties: { page: { margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 }, pageNumbers: { start: 2 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [new TextRun({ children: [PageNumber.CURRENT], size: 20 })] })] }) },
      children: [...intro, ...problem, ...reqs, ...design, ...impl, ...testing, ...cr, ...process, ...concl, ...refs, ...appA, ...appB],
    },
  ],
});

const out = path.join(ROOT, "docs", "Report_Rashad_Hummatov_SWE.docx");
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(out, buf); console.log("written", out, buf.length); });
