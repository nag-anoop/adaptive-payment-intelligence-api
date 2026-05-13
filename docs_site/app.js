const endpoints = [
  {
    method: "GET",
    path: "/health",
    category: "Core",
    title: "Health check",
    summary: "Confirms the API process is reachable and reports environment/version metadata.",
    when: "Use this in load balancers, smoke tests, local setup checks, and readiness dashboards.",
    safety: "No authentication required. It does not reveal partner data.",
    body: null,
    response: { status: "ok", environment: "local", version: "0.1.0" },
  },
  {
    method: "POST",
    path: "/tenants",
    category: "Admin",
    title: "Create partner tenant",
    summary: "Registers a white-label partner profile, optional branding/policy, and optional initial API key.",
    when: "Use during onboarding or demo setup before calling protected endpoints.",
    safety: "In production this should be restricted to admin credentials and controlled onboarding workflows.",
    body: {
      partner_id: "BANK_001",
      name: "Demo Bank",
      partner_type: "BANK",
      branding: { brand_name: "Demo Bank", primary_color: "#004C8F" },
      policy: { allowed_actions: ["NO_ACTION", "SEND_NUDGE", "RECOMMEND_ADD_FUNDS"] },
      api_key: "demo-api-key-1234",
    },
  },
  {
    method: "POST",
    path: "/balances/snapshots",
    category: "Risk",
    title: "Ingest balance snapshot",
    summary: "Stores a sanitized, partner-owned, consent-backed balance summary for later risk scoring.",
    when: "Use when your regulated partner backend already has fresh balance signals and wants APIX to reuse them later.",
    safety: "APIX does not fetch bank balances. Do not send credentials, raw statements, UPI PINs, card numbers, or passwords.",
    body: {
      user_ref: "USER_001",
      consent_id: "CONSENT_DEMO_001",
      available_balance: 15000,
      upcoming_outflows: 2000,
      currency: "INR",
      observed_at: "2026-05-02T10:00:00Z",
      freshness_seconds: 3600,
      source: "PARTNER_PROVIDED",
    },
  },
  {
    method: "POST",
    path: "/mandates/risk",
    category: "Risk",
    title: "Score single mandate risk",
    summary: "Validates consent, scores risk, recommends a safe action, writes audit evidence, and returns a traceable decision.",
    when: "Use before recurring collection attempts, pre-debit reminders, or customer payment-health screens.",
    safety: "Recommendation-only. If balance fields are omitted, APIX uses the latest fresh partner-provided snapshot.",
    body: {
      decision_id: "DECISION_123",
      mandate_ref: "MANDATE_001",
      user_ref: "USER_001",
      amount: 2500,
      currency: "INR",
      due_date: "2026-05-05",
      payment_category: "UTILITY",
      available_balance: 15000,
      upcoming_outflows: 2000,
      consent_id: "CONSENT_DEMO_001",
      consent_status: "ACTIVE",
    },
  },
  {
    method: "POST",
    path: "/mandates/batch-risk",
    category: "Risk",
    title: "Score mandate batch",
    summary: "Scores up to 100 mandates and returns aggregate high-risk count and value-at-risk.",
    when: "Use for partner operations queues, campaign targeting, and collection planning.",
    safety: "Does not initiate collections. It only returns risk intelligence and evidence.",
    body: {
      mandates: [
        {
          decision_id: "DECISION_BATCH_001",
          mandate_ref: "MANDATE_001",
          user_ref: "USER_001",
          amount: 2500,
          currency: "INR",
          due_date: "2026-05-05",
          payment_category: "UTILITY",
          available_balance: 15000,
          upcoming_outflows: 2000,
          consent_id: "CONSENT_DEMO_001",
          consent_status: "ACTIVE",
        },
      ],
    },
  },
  {
    method: "POST",
    path: "/obligations/risk",
    category: "Risk",
    title: "Score payment obligation risk",
    summary: "Scores mandate-like and non-mandate obligations such as EMI, insurance premium, invoice, rent, subscription, or utility dues.",
    when: "Use when the product needs broader due-payment intelligence instead of only recurring mandate decisions.",
    safety: "Recommendation-only. The confidence score shows whether evidence is strong enough for automation or should remain human-reviewed.",
    body: {
      decision_id: "DECISION_OBLIGATION_001",
      obligation_id: "OBLIGATION_001",
      obligation_type: "INSURANCE_PREMIUM",
      user_ref: "USER_001",
      amount: 9000,
      currency: "INR",
      due_date: "2026-05-11",
      payment_category: "INSURANCE",
      mandate_status: "ACTIVE",
      available_balance: 3000,
      upcoming_outflows: 1000,
      historical_features: { attempt_count: 4, failure_count: 1 },
      consent_id: "CONSENT_DEMO_001",
      consent_status: "ACTIVE",
    },
  },
  {
    method: "POST",
    path: "/recommendations/payment-action",
    category: "Intelligence",
    title: "Recommend payment action",
    summary: "Returns the allowed recommendation contract for an existing risk decision.",
    when: "Use when your UI or workflow service needs the current action list for a decision.",
    safety: "Allowed actions pass through guardrails and cannot include payment execution.",
    body: {
      decision_id: "DECISION_123",
      payment_category: "UTILITY",
      amount: 2500,
      currency: "INR",
      mandate_ref: "MANDATE_001",
      user_ref: "USER_001",
    },
  },
  {
    method: "POST",
    path: "/retries/optimize",
    category: "Intelligence",
    title: "Optimize retry window",
    summary: "Suggests a non-execution retry window based on risk level and amount.",
    when: "Use after a failed or high-risk recurring payment to schedule partner-owned follow-up.",
    safety: "The response is a recommendation. The partner still owns execution and authorization.",
    body: { decision_id: "DECISION_123", risk_level: "MEDIUM", amount: 2500 },
  },
  {
    method: "POST",
    path: "/nudges/generate",
    category: "Intelligence",
    title: "Generate safe nudge",
    summary: "Creates template-constrained copy for users, bank operations, compliance, or admins.",
    when: "Use for pre-debit reminders, operational follow-up, or compliance evidence summaries.",
    safety: "Nudges cannot imply automatic debit, request UPI PINs, or instruct credential sharing.",
    body: {
      decision_id: "DECISION_123",
      risk_level: "MEDIUM",
      audience: "END_USER",
      channel: "IN_APP",
      amount: 2500,
      partner_name: "Demo Partner",
    },
  },
  {
    method: "POST",
    path: "/nudges/events",
    category: "Analytics",
    title: "Record nudge event",
    summary: "Captures nudge lifecycle events such as generated, sent, opened, and acted upon.",
    when: "Use after a notification provider, partner app, or partner console observes delivery or user engagement.",
    safety: "Records engagement evidence only. It does not send a message by itself or trigger payment execution.",
    body: {
      event_id: "NUDGE_EVENT_001",
      nudge_id: "NUDGE_001",
      decision_id: "DECISION_OBLIGATION_001",
      obligation_id: "OBLIGATION_001",
      event_type: "SENT",
      channel: "IN_APP",
      occurred_at: "2026-05-09T12:00:00Z",
    },
  },
  {
    method: "POST",
    path: "/explanations",
    category: "Compliance",
    title: "Explain decision",
    summary: "Returns audience-specific explanations for end users, bank operations teams, compliance, or admins.",
    when: "Use in support tooling, compliance review, customer-facing explainability, and audit workflows.",
    safety: "The explanation summarizes deterministic decision evidence and does not create new actions.",
    body: { decision_id: "DECISION_123", audience: "COMPLIANCE" },
  },
  {
    method: "POST",
    path: "/outcomes/attempts",
    category: "Analytics",
    title: "Record payment attempt outcome",
    summary: "Records observed payment attempt results after the partner-owned payment flow completes.",
    when: "Use to close the loop between risk recommendations, nudges, retry decisions, and real outcomes.",
    safety: "APIX does not attempt or execute the payment. This endpoint only records the partner-reported outcome.",
    body: {
      attempt_id: "ATTEMPT_001",
      obligation_id: "OBLIGATION_001",
      decision_id: "DECISION_OBLIGATION_001",
      attempted_at: "2026-05-09T12:05:00Z",
      amount: 9000,
      currency: "INR",
      status: "SUCCEEDED",
    },
  },
  {
    method: "GET",
    path: "/analytics/recovery-uplift",
    category: "Analytics",
    title: "Measure recovery uplift",
    summary: "Compares nudged and non-nudged attempt success rates using recorded nudge events and payment outcomes.",
    when: "Use in partner operations success, product analytics, and model calibration dashboards.",
    safety: "Aggregated partner-scoped analytics. It does not expose cross-tenant data.",
    body: null,
  },
  {
    method: "GET",
    path: "/analytics/reason-code-performance",
    category: "Analytics",
    title: "Review reason-code performance",
    summary: "Shows decision counts, successes, and failures grouped by risk reason code.",
    when: "Use to understand which drivers correlate with failure and which scoring rules need calibration.",
    safety: "Partner-scoped analytics built from stored decisions and observed outcomes.",
    body: null,
  },
  {
    method: "POST",
    path: "/handoffs",
    category: "Compliance",
    title: "Create partner handoff",
    summary: "Creates a non-execution handoff payload for downstream partner-controlled flows.",
    when: "Use when a user needs to review balance, authorize a mandate change, or continue inside a regulated partner app.",
    safety: "The handoff is not a payment instruction and requires partner flow authorization where applicable.",
    body: {
      decision_id: "DECISION_123",
      handoff_payload: { recommended_action: "SEND_NUDGE", notes: "Notify user about upcoming debit" },
    },
  },
  {
    method: "GET",
    path: "/audit/decisions/{decision_id}",
    category: "Compliance",
    title: "Fetch audit timeline",
    summary: "Returns audit events for a decision, scoped to the authenticated partner.",
    when: "Use for support investigations, compliance evidence, and debugging traceability.",
    safety: "Tenant-scoped. Cross-partner audit lookup is denied by repository filters.",
    body: null,
  },
  {
    method: "GET",
    path: "/metrics",
    category: "Admin",
    title: "Prometheus-style metrics",
    summary: "Returns process counters and request-duration histograms for operations visibility.",
    when: "Use for admin inspection. Prometheus scrapes the internal /internal/metrics route with a bearer token.",
    safety: "Requires admin scope. Metrics should not contain raw financial data.",
    body: null,
  },
  {
    method: "POST",
    path: "/copilot/query",
    category: "Intelligence",
    title: "Controlled copilot query",
    summary: "Feature-flagged assistant that summarizes stored decisions and retrieved policy context.",
    when: "Use for internal operators who need natural-language summaries of deterministic API outputs.",
    safety: "Disabled by default. Cannot execute payments or override guardrails.",
    body: { query: "Summarize recent high-risk decisions" },
  },
];

const docsCorpus = [
  {
    title: "Non-execution boundary",
    text: "APIX does not move money, execute debits, register or modify mandates directly, collect UPI PINs, store payment credentials, pool funds, settle partner funds, or scrape bank accounts. It returns recommendations, explanations, audit evidence, and partner handoffs.",
  },
  {
    title: "Authentication and idempotency",
    text: "Protected endpoints require X-Partner-Id and X-API-Key. Mutating POST endpoints require X-Idempotency-Key. Same key with same body replays the stored response. Same key with a different body returns IDEMPOTENCY_CONFLICT.",
  },
  {
    title: "Balance snapshots",
    text: "Partners can push sanitized balance summaries to POST /balances/snapshots with user_ref, consent_id, available_balance, upcoming_outflows, currency, observed_at, and freshness_seconds. APIX does not fetch bank data directly. Risk scoring can use the latest fresh snapshot when available_balance is omitted.",
  },
  {
    title: "Risk scoring",
    text: "POST /mandates/risk validates consent, scores a single mandate, generates a recommendation, writes audit evidence, and returns risk_score, risk_level, reason_codes, recommendation, execution_boundary, audit_id, trace_id, and risk_driver_breakdown. POST /obligations/risk extends this to EMI, premiums, invoices, rent, subscriptions, utilities, and other due-payment obligations with confidence scoring.",
  },
  {
    title: "Batch risk",
    text: "POST /mandates/batch-risk scores up to 100 mandate inputs and returns count, high_risk_count, value_at_risk, and per-mandate decisions. It is used by partner operations and collection planning workflows.",
  },
  {
    title: "Nudges and explanations",
    text: "POST /nudges/generate creates safe template-based messages. POST /explanations returns audience-specific explanations for END_USER, BANK_OPS, COMPLIANCE, or PARTNER_ADMIN.",
  },
  {
    title: "Outcome analytics",
    text: "POST /outcomes/attempts records partner-reported payment outcomes. POST /nudges/events records delivery and engagement events. GET /analytics/recovery-uplift compares nudged versus non-nudged success rates. GET /analytics/reason-code-performance groups observed outcomes by reason code.",
  },
  {
    title: "Audit and handoff",
    text: "POST /handoffs creates a non-execution handoff into partner-controlled flows. GET /audit/decisions/{decision_id} returns the partner-scoped audit timeline for a decision.",
  },
  ...endpoints.map((endpoint) => ({
    title: `${endpoint.method} ${endpoint.path}`,
    text: `${endpoint.title}. ${endpoint.summary} ${endpoint.when} Safety note: ${endpoint.safety}`,
  })),
];

const state = {
  baseUrl: "http://localhost:8000/api/v1",
  partnerId: "BANK_001",
  apiKey: "demo-api-key-1234",
  idempotencyKey: "demo-key-001",
  docsChatMode: "backend",
  filter: "all",
  search: "",
};

const endpointList = document.querySelector("#endpointList");
const categoryFilter = document.querySelector("#categoryFilter");
const searchInput = document.querySelector("#searchInput");
const chatWidget = document.querySelector("#chatWidget");
const chatLauncher = document.querySelector("#chatLauncher");
const chatMinimize = document.querySelector("#chatMinimize");
const chatLog = document.querySelector("#chatLog");
const parallaxNodes = Array.from(document.querySelectorAll(".section, .system-map, .workflow-grid article, .endpoint-card"));
let parallaxFrame = 0;

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function curlFor(endpoint) {
  const url = `${state.baseUrl}${endpoint.path}`;
  const headers = [
    `-H "X-Partner-Id: ${state.partnerId}"`,
    `-H "X-API-Key: ${state.apiKey}"`,
  ];
  if (endpoint.method === "POST") {
    headers.push(`-H "X-Idempotency-Key: ${state.idempotencyKey}"`);
    headers.unshift(`-H "Content-Type: application/json"`);
  }
  const body = endpoint.body ? ` \\\n  -d '${JSON.stringify(endpoint.body, null, 2)}'` : "";
  return `curl -sS -X ${endpoint.method} "${url}" \\\n  ${headers.join(" \\\n  ")}${body}`;
}

function renderEndpoints() {
  const query = state.search.toLowerCase().trim();
  const filtered = endpoints.filter((endpoint) => {
    const categoryMatch = state.filter === "all" || endpoint.category === state.filter;
    const text = `${endpoint.method} ${endpoint.path} ${endpoint.title} ${endpoint.summary} ${endpoint.when} ${endpoint.safety}`.toLowerCase();
    return categoryMatch && (!query || text.includes(query));
  });

  endpointList.innerHTML = filtered
    .map((endpoint, index) => {
      const codeId = `curl-${index}`;
      return `
        <article class="endpoint-card">
          <div class="endpoint-top">
            <div>
              <div><span class="method ${endpoint.method}">${endpoint.method}</span> <span class="path">${endpoint.path}</span></div>
              <h3>${escapeHtml(endpoint.title)}</h3>
              <div class="endpoint-meta">${escapeHtml(endpoint.summary)}</div>
            </div>
            <button class="icon-button" data-copy-target="${codeId}">Copy</button>
          </div>
          <div class="tag-row">
            <span class="tag">${endpoint.category}</span>
            ${endpoint.method === "POST" ? '<span class="tag">Idempotent</span>' : ""}
            ${endpoint.path.includes("risk") ? '<span class="tag">Decision evidence</span>' : ""}
          </div>
          <div class="endpoint-body">
            <div>
              <strong>When to use it</strong>
              <p>${escapeHtml(endpoint.when)}</p>
              <strong>Safety note</strong>
              <p>${escapeHtml(endpoint.safety)}</p>
            </div>
            <pre class="code-block"><code id="${codeId}">${escapeHtml(curlFor(endpoint))}</code></pre>
          </div>
        </article>
      `;
    })
    .join("");
}

function tokenize(text) {
  return text.toLowerCase().match(/[a-z0-9/{}-]+/g) || [];
}

function scoreDoc(query, doc) {
  const queryTokens = tokenize(query);
  const textTokens = new Set(tokenize(`${doc.title} ${doc.text}`));
  return queryTokens.reduce((score, token) => score + (textTokens.has(token) ? 1 : 0), 0);
}

function answerQuestion(question) {
  const hits = docsCorpus
    .map((doc) => ({ ...doc, score: scoreDoc(question, doc) }))
    .filter((doc) => doc.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, 3);

  if (!hits.length) {
    return {
      answer: "I could not find that in the bundled APIX documentation. Try asking about risk scoring, balance snapshots, idempotency, nudges, handoffs, audit, or regulatory boundaries.",
      sources: [],
    };
  }

  const answer = hits
    .map((hit) => `${hit.title}: ${hit.text}`)
    .join("\n\n");
  return { answer, sources: hits.map((hit) => hit.title) };
}

function appendMessage(role, text, sources = []) {
  const node = document.createElement("div");
  node.className = `message ${role}`;
  node.innerHTML = `
    <div>${escapeHtml(text).replaceAll("\n", "<br />")}</div>
    ${sources.length ? `<div class="sources">Sources: ${sources.map(escapeHtml).join(", ")}</div>` : ""}
  `;
  chatLog.appendChild(node);
  chatLog.scrollTop = chatLog.scrollHeight;
}

async function backendAnswerQuestion(question) {
  const response = await fetch(`${state.baseUrl}/docs-chat/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!response.ok) {
    throw new Error(`Docs chat returned ${response.status}`);
  }
  const payload = await response.json();
  return {
    answer: payload.answer,
    sources: [
      ...(payload.sources || []),
      `${payload.provider || "local"} / ${payload.mode || "rag"}`,
    ],
  };
}

async function resolveChatAnswer(question) {
  if (state.docsChatMode === "local") {
    return answerQuestion(question);
  }
  try {
    return await backendAnswerQuestion(question);
  } catch (error) {
    const fallback = answerQuestion(question);
    return {
      answer: `${fallback.answer}\n\nBackend LLM chat was unavailable, so I used browser-local RAG.`,
      sources: [...fallback.sources, "local fallback"],
    };
  }
}

function bindEvents() {
  document.querySelectorAll('.nav-group a[href^="#"]').forEach((link) => {
    link.addEventListener("click", (event) => {
      const target = document.querySelector(link.getAttribute("href"));
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      target.classList.add("nav-focus");
      setTimeout(() => target.classList.remove("nav-focus"), 700);
    });
  });
  categoryFilter.addEventListener("change", (event) => {
    state.filter = event.target.value;
    renderEndpoints();
  });
  searchInput.addEventListener("input", (event) => {
    state.search = event.target.value;
    renderEndpoints();
  });
  ["baseUrl", "partnerId", "apiKey", "idempotencyKey", "docsChatMode"].forEach((id) => {
    document.querySelector(`#${id}`).addEventListener("input", (event) => {
      state[id] = event.target.value;
      if (id === "docsChatMode") {
        document.querySelector("#chatModeLabel").textContent =
          state.docsChatMode === "backend" ? "Backend LLM/RAG with local fallback." : "Browser-local RAG over bundled docs.";
      }
    });
  });
  document.querySelector("#refreshExamples").addEventListener("click", renderEndpoints);
  chatLauncher.addEventListener("click", () => {
    chatWidget.classList.remove("minimized");
    chatLauncher.setAttribute("aria-expanded", "true");
    document.querySelector("#chatInput").focus();
  });
  chatMinimize.addEventListener("click", () => {
    chatWidget.classList.add("minimized");
    chatLauncher.setAttribute("aria-expanded", "false");
  });
  document.body.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-copy-target]");
    if (!button) return;
    const target = document.querySelector(`#${button.dataset.copyTarget}`);
    if (!target) return;
    await navigator.clipboard.writeText(target.textContent);
    button.textContent = "Copied";
    setTimeout(() => {
      button.textContent = "Copy";
    }, 1200);
  });
  document.querySelector("#chatForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = document.querySelector("#chatInput");
    const question = input.value.trim();
    if (!question) return;
    appendMessage("user", question);
    input.value = "";
    const result = await resolveChatAnswer(question);
    appendMessage("assistant", result.answer, result.sources);
  });
}

function updateParallax() {
  const viewportHeight = window.innerHeight || 1;
  parallaxNodes.forEach((node, index) => {
    const rect = node.getBoundingClientRect();
    const center = rect.top + rect.height / 2;
    const distance = (center - viewportHeight / 2) / viewportHeight;
    const speed = node.classList.contains("system-map") ? 18 : 8;
    const offset = Math.max(-18, Math.min(18, distance * speed * -1));
    node.style.setProperty("--parallax-y", `${offset.toFixed(2)}px`);
    if (node.classList.contains("endpoint-card")) {
      node.style.transitionDelay = `${Math.min(index % 4, 3) * 12}ms`;
    }
  });
  parallaxFrame = 0;
}

function requestParallax() {
  if (parallaxFrame) return;
  parallaxFrame = window.requestAnimationFrame(updateParallax);
}

renderEndpoints();
bindEvents();
updateParallax();
window.addEventListener("scroll", requestParallax, { passive: true });
window.addEventListener("resize", requestParallax);
appendMessage(
  "assistant",
  "Ask me about APIX endpoints, idempotency, balance snapshots, risk scoring, nudges, audit trails, or compliance boundaries. If the backend LLM provider is configured, I will use it with retrieved APIX context; otherwise I fall back to local RAG."
);
