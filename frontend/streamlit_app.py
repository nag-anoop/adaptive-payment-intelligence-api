from datetime import datetime, timezone
import os
import time

import requests  # type: ignore
import streamlit as st  # type: ignore


API_BASE_URL = os.environ.get("API_BASE_URL", "http://api:8000/api/v1")
DEFAULT_PARTNER_ID = "BANK_001"
DEFAULT_API_KEY = "demo-api-key-1234"


def auth_headers(partner_id: str, api_key: str) -> dict[str, str]:
    return {"X-Partner-Id": partner_id, "X-API-Key": api_key}


def get_json(path: str, headers: dict[str, str] | None = None, params: dict | None = None) -> tuple[int, dict | list]:
    response = requests.get(f"{API_BASE_URL}{path}", headers=headers, params=params, timeout=5)
    return response.status_code, response.json()


def post_json(path: str, payload: dict, headers: dict[str, str]) -> tuple[int, dict]:
    request_headers = {**headers, "X-Idempotency-Key": f"streamlit-{time.time_ns()}"}
    response = requests.post(f"{API_BASE_URL}{path}", json=payload, headers=request_headers, timeout=5)
    return response.status_code, response.json()


def risk_badge(level: str) -> str:
    colors = {
        "LOW": "#0f766e",
        "MEDIUM": "#b7791f",
        "HIGH": "#b42318",
    }
    color = colors.get(level, "#475569")
    return f"<span style='color:{color};font-weight:700'>{level}</span>"


st.set_page_config(page_title="Adaptive Payment Intelligence", layout="wide")

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem;}
    div[data-testid="stMetric"] {
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 12px 14px;
        background: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Adaptive Payment Intelligence")

with st.sidebar:
    st.subheader("Connection")
    partner_id = st.text_input("Partner ID", value=DEFAULT_PARTNER_ID)
    api_key = st.text_input("API Key", value=DEFAULT_API_KEY, type="password")
    refresh_live = st.toggle("Live refresh", value=True)
    refresh_seconds = st.slider("Refresh interval", min_value=2, max_value=15, value=5)
    limit = st.slider("Decision window", min_value=5, max_value=100, value=25)

headers = auth_headers(partner_id, api_key)

try:
    health_status, health_payload = get_json("/health")
except Exception as exc:
    health_status, health_payload = 0, {"error": str(exc)}

status_label = "Online" if health_status == 200 else "Unavailable"
status_help = health_payload if isinstance(health_payload, dict) else {}

top_left, top_mid, top_right = st.columns(3)
top_left.metric("API status", status_label)
top_mid.metric("Partner", partner_id)
top_right.metric("API base", API_BASE_URL.replace("http://", ""))

if status_label != "Online":
    st.error(status_help.get("error", "API health check failed"))

st.divider()

dashboard_tab, score_tab, batch_tab, nudge_tab, explanation_tab, audit_tab, copilot_tab = st.tabs(
    ["Live decisions", "Score mandate", "Batch risk", "Nudges", "Explanations", "Audit trail", "Copilot"]
)

with dashboard_tab:
    try:
        decisions_status, decisions_payload = get_json(
            "/mandates/risk-decisions",
            headers=headers,
            params={"limit": limit},
        )
    except Exception as exc:
        decisions_status, decisions_payload = 0, {"error": str(exc)}

    if decisions_status != 200:
        error_text = decisions_payload.get("error", decisions_payload) if isinstance(decisions_payload, dict) else decisions_payload
        st.error(f"Could not load recent decisions: {error_text}")
        decisions: list[dict] = []
    else:
        decisions = decisions_payload if isinstance(decisions_payload, list) else []

    total = len(decisions)
    high_count = sum(1 for item in decisions if item.get("risk_level") == "HIGH")
    medium_count = sum(1 for item in decisions if item.get("risk_level") == "MEDIUM")
    low_count = sum(1 for item in decisions if item.get("risk_level") == "LOW")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Recent decisions", total)
    c2.metric("High risk", high_count)
    c3.metric("Medium risk", medium_count)
    c4.metric("Low risk", low_count)

    st.subheader("Decision stream")
    if decisions:
        table_rows = [
            {
                "Created": item.get("created_at", ""),
                "Decision": item.get("decision_id", ""),
                "Mandate": item.get("mandate_ref", ""),
                "User": item.get("user_ref", ""),
                "Score": item.get("risk_score", ""),
                "Level": item.get("risk_level", ""),
                "Recommendation": item.get("recommendation", ""),
                "Trace": item.get("trace_id", ""),
            }
            for item in decisions
        ]
        st.dataframe(table_rows, use_container_width=True, hide_index=True)

        latest = decisions[0]
        st.subheader("Latest decision")
        left, right = st.columns([1, 1])
        with left:
            st.markdown(f"**Decision:** `{latest.get('decision_id', '')}`")
            st.markdown(f"**Risk level:** {risk_badge(str(latest.get('risk_level', '')))}", unsafe_allow_html=True)
            st.markdown(f"**Recommendation:** `{latest.get('recommendation', '')}`")
            st.markdown(f"**Trace ID:** `{latest.get('trace_id', '')}`")
        with right:
            st.json(
                {
                    "reason_codes": latest.get("reason_codes", []),
                    "risk_driver_breakdown": latest.get("risk_driver_breakdown", {}),
                    "execution_boundary": latest.get("execution_boundary", ""),
                    "rule_version": latest.get("rule_version", ""),
                }
            )
    else:
        st.info("No risk decisions found yet.")

with score_tab:
    with st.form("risk_form"):
        generated_id = f"DECISION_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
        decision_id = st.text_input("Decision ID", value=generated_id)
        mandate_ref = st.text_input("Mandate Reference", value="MANDATE_DEMO_001")
        user_ref = st.text_input("User Reference", value="USER_DEMO_001")
        amount = st.number_input("Amount", value=1200.0, min_value=1.0)
        currency = st.text_input("Currency", value="INR")
        due_date = st.date_input("Due Date")
        available_balance = st.number_input("Available Balance", value=800.0, min_value=0.0)
        upcoming_outflows = st.number_input("Upcoming Outflows", value=100.0, min_value=0.0)
        payment_category = st.selectbox("Payment Category", ["INSURANCE", "CREDIT_CARD_BILL", "UTILITY", "RENT"])
        consent_id = st.text_input("Consent ID", value="CONSENT_DEMO_001")
        consent_status = st.selectbox("Consent Status", ["ACTIVE", "EXPIRED", "REVOKED"])
        submitted = st.form_submit_button("Score mandate")

    if submitted:
        payload = {
            "decision_id": decision_id,
            "mandate_ref": mandate_ref,
            "user_ref": user_ref,
            "amount": amount,
            "currency": currency,
            "due_date": due_date.isoformat(),
            "payment_category": payment_category,
            "available_balance": available_balance,
            "upcoming_outflows": upcoming_outflows,
            "consent_id": consent_id,
            "consent_status": consent_status,
        }
        try:
            status_code, response_payload = post_json("/mandates/risk", payload, headers)
            if status_code == 200:
                st.success("Risk decision created")
            else:
                st.error(f"Request failed with status {status_code}")
            st.json(response_payload)
        except Exception as exc:
            st.error(f"Risk scoring failed: {exc}")

with batch_tab:
    if st.button("Run sample batch"):
        payload = {
            "mandates": [
                {
                    "decision_id": f"BATCH_{datetime.now(timezone.utc).strftime('%H%M%S')}_1",
                    "mandate_ref": "MANDATE_BATCH_001",
                    "user_ref": "USER_BATCH_001",
                    "amount": 5000,
                    "currency": "INR",
                    "due_date": datetime.now(timezone.utc).date().isoformat(),
                    "payment_category": "CREDIT_CARD_BILL",
                    "available_balance": 1000,
                    "upcoming_outflows": 3000,
                    "consent_id": "CONSENT_DEMO_001",
                    "consent_status": "ACTIVE",
                }
            ]
        }
        status_code, response_payload = post_json("/mandates/batch-risk", payload, headers)
        st.json({"status": status_code, "body": response_payload})

with nudge_tab:
    nudge_decision_id = st.text_input("Nudge decision ID", value="DECISION_DEMO_001")
    nudge_risk_level = st.selectbox("Nudge risk level", ["LOW", "MEDIUM", "HIGH", "CRITICAL"])
    nudge_audience = st.selectbox("Audience", ["END_USER", "BANK_OPS", "COMPLIANCE", "PARTNER_ADMIN"])
    if st.button("Generate nudge"):
        payload = {
            "decision_id": nudge_decision_id,
            "risk_level": nudge_risk_level,
            "audience": nudge_audience,
            "channel": "IN_APP",
            "amount": 1200,
            "partner_name": "Demo Partner",
        }
        status_code, response_payload = post_json("/nudges/generate", payload, headers)
        st.json({"status": status_code, "body": response_payload})

with explanation_tab:
    explanation_decision_id = st.text_input("Explanation decision ID", value="DECISION_DEMO_001")
    explanation_audience = st.selectbox("Explanation audience", ["END_USER", "BANK_OPS", "COMPLIANCE", "PARTNER_ADMIN"])
    if st.button("Explain decision"):
        status_code, response_payload = post_json(
            "/explanations",
            {"decision_id": explanation_decision_id, "audience": explanation_audience},
            headers,
        )
        st.json({"status": status_code, "body": response_payload})

with audit_tab:
    default_decision = decisions[0]["decision_id"] if "decisions" in locals() and decisions else "DECISION_DEMO_001"
    audit_decision_id = st.text_input("Decision ID for audit", value=default_decision)
    if st.button("Load audit trail"):
        try:
            status_code, audit_payload = get_json(f"/audit/decisions/{audit_decision_id}", headers=headers)
            if status_code == 200:
                st.json(audit_payload)
            else:
                st.error(f"Audit lookup failed with status {status_code}")
                st.json(audit_payload)
        except Exception as exc:
            st.error(f"Audit lookup failed: {exc}")

with copilot_tab:
    copilot_query = st.text_input("Query", value="Summarize recent high risk decisions")
    if st.button("Ask copilot"):
        status_code, response_payload = post_json("/copilot/query", {"query": copilot_query}, headers)
        st.json({"status": status_code, "body": response_payload})

if refresh_live:
    time.sleep(refresh_seconds)
    if hasattr(st, "rerun"):
        st.rerun()
    elif hasattr(st, "experimental_rerun"):
        st.experimental_rerun()
    else:
        st.warning("Automatic refresh is unavailable in this Streamlit version. Refresh manually if needed.")
