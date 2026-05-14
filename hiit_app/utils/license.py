"""
License validation via Lemon Squeezy API.
- Local dev (no secrets file): always Pro
- Cloud without LICENSE_KEY secret: free tier
- Cloud with valid LICENSE_KEY secret: Pro
"""

import requests
import streamlit as st

_VALIDATE_URL = "https://api.lemonsqueezy.com/v1/licenses/validate"

# ── Fill these in after your Lemon Squeezy product is created ────────────────
# Go to your Lemon Squeezy dashboard → Products → your product → Share link
PAYMENT_LINK = "https://YOUR_STORE.lemonsqueezy.com/buy/YOUR_PRODUCT_ID"
PRO_PRICE = "£4.99/month"
APP_NAME = "IntrvlAI"

FREE_TEMPLATE_LIMIT = 3


def _call_lemon_squeezy(key: str) -> bool:
    """
    Returns True if the key is valid and the subscription is active.
    On network errors, gives the user benefit of the doubt (returns True)
    to avoid locking out paying customers during API outages.
    Only returns False when the API explicitly says the key is invalid or inactive.
    """
    try:
        resp = requests.post(
            _VALIDATE_URL,
            json={"license_key": key.strip()},
            headers={"Accept": "application/json"},
            timeout=5,
        )
        if resp.status_code != 200:
            return True  # API unavailable — give benefit of the doubt
        data = resp.json()
        if not data.get("valid", True):
            return False  # API explicitly says invalid
        return data.get("license_key", {}).get("status") == "active"
    except Exception:
        return True  # Network error — give benefit of the doubt


def is_pro() -> bool:
    """
    Returns True if this deployment has an active Pro license.
    Result is cached for the session to avoid repeated API calls.
    """
    if "_is_pro" in st.session_state:
        return st.session_state["_is_pro"]

    try:
        key = st.secrets.get("LICENSE_KEY", "")
    except Exception:
        # No secrets file = local development = full access
        st.session_state["_is_pro"] = True
        return True

    if not key:
        st.session_state["_is_pro"] = False
        return False

    result = _call_lemon_squeezy(key)
    st.session_state["_is_pro"] = result
    return result


def upgrade_prompt(feature_name: str, compact: bool = False):
    """Render a standardised upgrade-to-Pro banner."""
    if compact:
        st.warning(
            f"🔒 **{feature_name}** is a Pro feature. "
            f"[Upgrade to {APP_NAME} Pro — {PRO_PRICE}]({PAYMENT_LINK})"
        )
        return

    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, #1a1a2e, #2d1b4e);
            border: 1px solid #7c3aed;
            border-radius: 12px;
            padding: 32px 24px;
            text-align: center;
            margin: 20px 0;
        ">
            <div style="font-size: 40px; margin-bottom: 10px;">🔒</div>
            <div style="font-size: 24px; font-weight: 800; color: white; margin-bottom: 8px;">
                {feature_name} — Pro Feature
            </div>
            <div style="font-size: 15px; color: rgba(255,255,255,0.7); margin-bottom: 8px; line-height: 1.6;">
                Upgrade to <strong style="color:white;">{APP_NAME} Pro</strong> to unlock:
            </div>
            <div style="
                display: flex; flex-wrap: wrap; justify-content: center; gap: 8px;
                margin-bottom: 24px; font-size: 14px; color: rgba(255,255,255,0.8);
            ">
                <span>✅ Unlimited custom workouts</span>
                <span>&nbsp;·&nbsp;</span>
                <span>✅ AI Workout Planner</span>
                <span>&nbsp;·&nbsp;</span>
                <span>✅ Full equipment inventory</span>
                <span>&nbsp;·&nbsp;</span>
                <span>✅ Complete workout history &amp; stats</span>
            </div>
            <a href="{PAYMENT_LINK}" target="_blank" style="
                display: inline-block;
                background: linear-gradient(135deg, #7c3aed, #5b21b6);
                color: white;
                padding: 14px 36px;
                border-radius: 8px;
                font-weight: 700;
                font-size: 17px;
                text-decoration: none;
                letter-spacing: 0.3px;
            ">Upgrade to Pro — {PRO_PRICE}</a>
            <div style="margin-top: 12px; font-size: 12px; color: rgba(255,255,255,0.45);">
                Cancel anytime. Instant access after payment.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
