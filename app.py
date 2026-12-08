import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


MODEL_PATH = Path(__file__).with_name("loan_approval_model.joblib")


def read_streamlit_secret(*path: str) -> str:
    try:
        value = st.secrets
        for key in path:
            value = value[key]
    except (KeyError, StreamlitSecretNotFoundError):
        return ""
    return str(value).strip()


def auth_configuration_is_present() -> bool:
    required_paths = (
        ("MICROSOFT_TENANT_ID",),
        ("auth", "redirect_uri"),
        ("auth", "cookie_secret"),
        ("auth", "microsoft", "client_id"),
        ("auth", "microsoft", "client_secret"),
        ("auth", "microsoft", "server_metadata_url"),
    )
    return all(read_streamlit_secret(*path) for path in required_paths)


st.set_page_config(
    page_title="Internal loan review pilot",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

APP_ENV = os.getenv("APP_ENV", "production").lower()
MICROSOFT_TENANT_ID = (
    os.getenv("MICROSOFT_TENANT_ID", "").strip()
    or read_streamlit_secret("MICROSOFT_TENANT_ID")
)

st.markdown(
    """
    <style>
    :root {
        --ink: #17233c;
        --muted: #68758e;
        --line: #e7ebf3;
        --teal: #18a999;
        --blue: #4776e6;
    }

    @keyframes rise-in {
        from { opacity: 0; transform: translateY(14px); }
        to { opacity: 1; transform: translateY(0); }
    }

    @keyframes float {
        0%, 100% { transform: translateY(0) rotate(0deg); }
        50% { transform: translateY(-12px) rotate(5deg); }
    }

    @keyframes fill-bar {
        from { width: 0; }
    }

    @keyframes typing-left {
        0%, 100% { transform: rotate(-18deg); }
        50% { transform: rotate(-8deg) translateY(2px); }
    }

    @keyframes typing-right {
        0%, 100% { transform: rotate(18deg); }
        50% { transform: rotate(8deg) translateY(2px); }
    }

    @keyframes person-nod {
        0%, 100% { transform: rotate(0deg); }
        50% { transform: rotate(4deg); }
    }

    @keyframes screen-activity {
        0%, 100% { opacity: .35; transform: translateX(0); }
        50% { opacity: .9; transform: translateX(8px); }
    }

    @keyframes estimate-overlay {
        0% { opacity: 0; visibility: hidden; transform: scale(.96); }
        8%, 82% { opacity: 1; visibility: visible; transform: scale(1); }
        100% { opacity: 0; visibility: hidden; transform: scale(1.02); }
    }

    @keyframes estimate-overlay-press {
        0% { opacity: 0; visibility: hidden; transform: scale(.96); }
        8%, 82% { opacity: 1; visibility: visible; transform: scale(1); }
        100% { opacity: 0; visibility: hidden; transform: scale(1.02); }
    }

    .stApp {
        background:
            radial-gradient(ellipse at 4% 4%, rgba(71, 118, 230, .10), transparent 34%),
            radial-gradient(ellipse at 96% 18%, rgba(24, 169, 153, .10), transparent 30%),
            #f5f7fb;
        color: var(--ink);
        font-family: "Segoe UI", ui-sans-serif, system-ui, sans-serif;
    }

    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stAppViewContainer"] > .main .block-container {
        max-width: 1120px;
        padding: 2.2rem 2rem 3rem;
    }

    .hero {
        position: relative;
        overflow: hidden;
        padding: 2.2rem 2.5rem;
        margin-bottom: 1.5rem;
        border: 1px solid rgba(255,255,255,.18);
        border-radius: 26px;
        color: #fff;
        background: linear-gradient(118deg, #172b50 0%, #285c91 57%, #149b91 100%);
        box-shadow: 0 18px 48px rgba(27, 62, 105, .18);
        animation: rise-in .65s ease-out both;
    }

    .hero::after {
        content: "";
        position: absolute;
        width: 250px;
        height: 250px;
        top: -105px;
        right: 7%;
        border: 1px solid rgba(255,255,255,.22);
        border-radius: 50%;
        box-shadow: 0 0 0 28px rgba(255,255,255,.04), 0 0 0 58px rgba(255,255,255,.035);
        animation: float 7s ease-in-out infinite;
        pointer-events: none;
    }

    .hero-kicker {
        margin: 0 0 .65rem;
        color: #bceee7;
        font-size: .78rem;
        font-weight: 700;
        letter-spacing: .15em;
        text-transform: uppercase;
    }

    .hero-title {
        margin: 0;
        color: #fff;
        font-family: "Segoe UI", ui-sans-serif, system-ui, sans-serif;
        font-size: clamp(2rem, 4vw, 3.2rem);
        font-weight: 800;
        letter-spacing: -.045em;
        line-height: 1.1;
    }

    .hero-copy {
        max-width: 620px;
        margin: .8rem 0 0;
        color: rgba(255,255,255,.82);
        font-size: 1rem;
        line-height: 1.65;
    }

    .section-label {
        margin: .3rem 0 .75rem;
        color: #24446d;
        font-family: "Segoe UI", ui-sans-serif, system-ui, sans-serif;
        font-size: 1.05rem;
        font-weight: 800;
    }

    [data-testid="stForm"] {
        padding: 1.4rem 1.6rem 1.2rem;
        border: 1px solid rgba(226, 232, 242, .95);
        border-radius: 22px;
        background: rgba(255,255,255,.88);
        box-shadow: 0 12px 35px rgba(31, 54, 91, .07);
        animation: rise-in .75s ease-out both;
        backdrop-filter: blur(12px);
    }

    [data-testid="stForm"] label {
        color: #34425e;
        font-size: .88rem;
        font-weight: 600;
    }

    [data-testid="stNumberInput"] input,
    [data-testid="stSelectbox"] [role="combobox"] {
        border-color: #e2e8f2;
        border-radius: 11px;
        color: #17233c !important;
        background: #fff !important;
    }

    [data-testid="stNumberInput"] button {
        color: #44516a !important;
        background: #edf2f8 !important;
    }

    [data-testid="stNumberInput"] input:focus,
    [data-testid="stSelectbox"] [role="combobox"]:focus-within {
        border-color: #6a91eb;
        box-shadow: 0 0 0 3px rgba(71, 118, 230, .12);
    }

    [data-testid="stFormSubmitButton"] button {
        min-height: 3rem;
        margin-top: .5rem;
        border: 0;
        border-radius: 12px;
        color: white;
        background: linear-gradient(100deg, #4776e6, #18a999);
        box-shadow: 0 8px 18px rgba(57, 118, 190, .22);
        font-weight: 700;
        transition: transform .18s ease, box-shadow .18s ease, filter .18s ease;
    }

    [data-testid="stFormSubmitButton"] button:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 23px rgba(57, 118, 190, .3);
        filter: saturate(1.12);
    }

    .result-card {
        position: relative;
        overflow: hidden;
        margin-top: 1.35rem;
        padding: 1.6rem 1.8rem;
        border: 1px solid var(--line);
        border-radius: 22px;
        background: #fff;
        box-shadow: 0 14px 36px rgba(31, 54, 91, .09);
        animation: rise-in .55s ease-out both;
    }

    .result-card.signal-yes { border-top: 4px solid #18a999; }
    .result-card.signal-no { border-top: 4px solid #e29b45; }
    .result-eyebrow {
        margin: 0 0 .35rem;
        color: var(--muted);
        font-size: .78rem;
        font-weight: 700;
        letter-spacing: .12em;
        text-transform: uppercase;
    }

    .result-title {
        margin: 0;
        color: var(--ink);
        font-family: "Segoe UI", ui-sans-serif, system-ui, sans-serif;
        font-size: 1.65rem;
        font-weight: 800;
    }

    .result-description {
        margin: .45rem 0 1.2rem;
        color: var(--muted);
    }

    .probability-row {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 1rem;
        margin-bottom: .55rem;
        color: #43516c;
        font-size: .9rem;
        font-weight: 600;
    }

    .probability-value {
        color: #17233c;
        font-family: "Segoe UI", ui-sans-serif, system-ui, sans-serif;
        font-size: 1.35rem;
        font-weight: 800;
    }

    .estimate-loader-overlay {
        position: fixed;
        z-index: 99999;
        inset: 0;
        display: none;
        align-items: center;
        justify-content: center;
        padding: 1rem;
        background: rgba(23, 35, 60, .18);
        backdrop-filter: blur(4px);
        pointer-events: none;
    }

    .estimate-loader-card {
        display: grid;
        width: 156px;
        height: 156px;
        place-items: center;
        border: 1px solid rgba(226, 234, 245, .95);
        border-radius: 28px;
        background: #fff;
        box-shadow: 0 18px 54px rgba(31, 54, 91, .2);
    }

    .stApp:has([data-testid="stFormSubmitButton"] button:active) .estimate-loader-overlay {
        display: flex;
        animation: estimate-overlay-press 1.65s ease-out both;
    }

    .stApp:has([data-testid="stFormSubmitButton"] button:focus:not(:active)) .estimate-loader-overlay {
        display: flex;
        animation: estimate-overlay 1.65s ease-out both;
    }

    .computer-stage {
        display: grid;
        width: 86px;
        height: 86px;
        flex: 0 0 86px;
        place-items: center;
        border-radius: 50%;
        background: radial-gradient(circle, #e1f8f3 0%, #eaf1ff 72%);
    }

    .working-person {
        position: relative;
        width: 72px;
        height: 78px;
    }

    .work-head {
        position: absolute;
        top: 2px;
        left: 25px;
        z-index: 3;
        width: 22px;
        height: 23px;
        border: 3px solid #554052;
        border-radius: 50%;
        background: #ffd9b5;
        animation: person-nod 1.3s ease-in-out infinite;
    }

    .work-head::before {
        position: absolute;
        top: -4px;
        left: -1px;
        width: 19px;
        height: 9px;
        border-radius: 10px 10px 4px 4px;
        background: #34425e;
        content: "";
    }

    .work-head::after {
        position: absolute;
        top: 7px;
        left: 4px;
        color: #49364a;
        content: "••";
        font-size: 9px;
        letter-spacing: 2px;
    }

    .work-body {
        position: absolute;
        top: 26px;
        left: 24px;
        z-index: 1;
        width: 27px;
        height: 31px;
        border-radius: 12px 12px 9px 9px;
        background: linear-gradient(140deg, #4776e6, #18a999);
    }

    .work-leg {
        position: absolute;
        top: 53px;
        z-index: 1;
        width: 9px;
        height: 20px;
        border-radius: 999px;
        background: #34425e;
        transform-origin: top center;
    }

    .work-leg.left { left: 27px; transform: rotate(15deg); }
    .work-leg.right { left: 40px; transform: rotate(-15deg); }

    .work-arm {
        position: absolute;
        top: 31px;
        z-index: 5;
        width: 6px;
        height: 32px;
        border-radius: 999px;
        background: #ffd9b5;
        transform-origin: top center;
    }

    .work-arm.left {
        left: 19px;
        animation: typing-left .38s ease-in-out infinite;
    }

    .work-arm.right {
        right: 19px;
        animation: typing-right .38s ease-in-out infinite;
    }

    .laptop-screen {
        position: absolute;
        top: 42px;
        left: 14px;
        z-index: 4;
        width: 45px;
        height: 27px;
        overflow: hidden;
        border: 3px solid #34425e;
        border-radius: 5px 5px 2px 2px;
        background: linear-gradient(145deg, #d9f4f1, #dce8ff);
    }

    .laptop-screen::after {
        position: absolute;
        top: 7px;
        left: 5px;
        width: 18px;
        height: 3px;
        border-radius: 4px;
        background: #18a999;
        box-shadow: 0 6px 0 #91a9d0, 0 12px 0 #b9c9e2;
        content: "";
        animation: screen-activity .7s ease-in-out infinite;
    }

    .laptop-base {
        position: absolute;
        top: 69px;
        left: 9px;
        z-index: 6;
        width: 55px;
        height: 5px;
        border-radius: 2px 2px 7px 7px;
        background: #64799e;
    }

    .loading-title {
        margin: 0;
        color: #213657;
        font-size: 1rem;
        font-weight: 800;
    }

    .probability-track {
        height: 10px;
        overflow: hidden;
        border-radius: 999px;
        background: #edf1f7;
    }

    .probability-fill {
        height: 100%;
        border-radius: inherit;
        background: linear-gradient(90deg, #4776e6, #18a999);
        animation: fill-bar .9s cubic-bezier(.2,.8,.2,1) both;
    }

    .fine-print {
        margin: 1rem 0 0;
        color: #75819a;
        font-size: .78rem;
        line-height: 1.55;
    }

    @media (max-width: 700px) {
        [data-testid="stAppViewContainer"] > .main .block-container {
            padding: 1rem .8rem 2rem;
        }
        .hero { padding: 1.6rem 1.35rem; border-radius: 20px; }
        [data-testid="stForm"] { padding: 1rem; border-radius: 18px; }
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: .01ms !important;
            animation-iteration-count: 1 !important;
            scroll-behavior: auto !important;
            transition-duration: .01ms !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if APP_ENV != "development":
    if not auth_configuration_is_present():
        st.error(
            "Microsoft Entra sign-in is not configured. The app owner must add "
            "the required OIDC values in the hosting provider's secrets settings."
        )
        st.stop()

    if not st.user.is_logged_in:
        st.markdown(
            """
            <header class="hero">
                <p class="hero-kicker">Restricted internal pilot</p>
                <h1 class="hero-title">Sign in to continue</h1>
                <p class="hero-copy">Use your organization's Microsoft account.</p>
            </header>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "Sign in with Microsoft",
            on_click=st.login,
            args=["microsoft"],
            type="primary",
        )
        st.stop()

    if st.user.get("tid", "").lower() != MICROSOFT_TENANT_ID.lower():
        st.error("This app is restricted to the configured Microsoft Entra tenant.")
        st.button("Sign out", on_click=st.logout)
        st.stop()

    st.sidebar.caption("Internal pilot · Microsoft Entra sign-in")
    st.sidebar.button("Sign out", on_click=st.logout)

COMPUTER_LOADER_HTML = """
<div class="estimate-loader-overlay" aria-hidden="true">
    <div class="estimate-loader-card">
        <div class="computer-stage">
            <div class="working-person">
                <div class="work-head"></div>
                <div class="work-body"></div>
                <div class="work-leg left"></div>
                <div class="work-leg right"></div>
                <div class="work-arm left"></div>
                <div class="work-arm right"></div>
                <div class="laptop-screen"></div>
                <div class="laptop-base"></div>
            </div>
        </div>
    </div>
</div>
"""


@st.cache_resource
def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}")
    return joblib.load(MODEL_PATH)


model = load_model()

st.markdown(
    """
    <header class="hero">
        <p class="hero-kicker">Internal loan review pilot</p>
        <h1 class="hero-title">A model signal for human review</h1>
        <p class="hero-copy">
            Explore how this experimental model classifies the information entered.
            A qualified reviewer must make any lending decision independently.
        </p>
    </header>
    """,
    unsafe_allow_html=True,
)
st.info(
    "Internal pilot only. This model was trained on a small sample and is not validated for lending. "
    "Never use its output to approve, deny, price, or set terms for a loan; independent human review is required. "
    "Do not enter names, account numbers, or other direct identifiers.",
    icon="ℹ️",
)

with st.form("loan_application"):
    left, right = st.columns(2)

    with left:
        st.markdown('<p class="section-label">Applicant profile</p>', unsafe_allow_html=True)
        applicant_income = st.number_input("Applicant income", min_value=0.0, value=10548.0, step=500.0)
        coapplicant_income = st.number_input("Coapplicant income", min_value=0.0, value=5205.5, step=500.0)
        employment_status = st.selectbox(
            "Employment status",
            ["Not provided", "Contract", "Salaried", "Self-employed", "Unemployed"],
        )
        age = st.number_input("Age", min_value=18, max_value=100, value=40)
        marital_status = st.selectbox("Marital status", ["Not provided", "Married", "Single"])
        dependents = st.number_input("Dependents", min_value=0, max_value=20, value=1)
        credit_score = st.number_input("Credit score", min_value=0, max_value=1000, value=678)
        existing_loans = st.number_input("Existing loans", min_value=0, max_value=100, value=2)
        dti_ratio = st.number_input(
            "Debt-to-income ratio", min_value=0.0, max_value=1.0, value=0.34, step=0.01
        )

    with right:
        st.markdown('<p class="section-label">Loan & profile details</p>', unsafe_allow_html=True)
        savings = st.number_input("Savings", min_value=0.0, value=9880.5, step=500.0)
        collateral_value = st.number_input("Collateral value", min_value=0.0, value=24321.0, step=500.0)
        loan_amount = st.number_input("Loan amount", min_value=0.0, value=21210.5, step=500.0)
        loan_term = st.number_input("Loan term (months)", min_value=1, max_value=360, value=48, step=12)
        loan_purpose = st.selectbox(
            "Loan purpose", ["Not provided", "Business", "Car", "Education", "Home", "Personal"]
        )
        property_area = st.selectbox(
            "Property area", ["Not provided", "Rural", "Semiurban", "Urban"]
        )
        education_level = st.selectbox(
            "Education level", ["Not provided", "Graduate", "Not Graduate"]
        )
        employer_category = st.selectbox(
            "Employer category",
            ["Not provided", "Business", "Government", "MNC", "Private", "Unemployed"],
        )

    submitted = st.form_submit_button("Estimate")

st.markdown(COMPUTER_LOADER_HTML, unsafe_allow_html=True)

if submitted:
    def optional_category(value):
        return np.nan if value == "Not provided" else value

    applicant = pd.DataFrame(
        [
            {
                "Applicant_Income": applicant_income,
                "Coapplicant_Income": coapplicant_income,
                "Employment_Status": optional_category(employment_status),
                "Age": age,
                "Marital_Status": optional_category(marital_status),
                "Dependents": dependents,
                "Credit_Score": credit_score,
                "Existing_Loans": existing_loans,
                "DTI_Ratio": dti_ratio,
                "Savings": savings,
                "Collateral_Value": collateral_value,
                "Loan_Amount": loan_amount,
                "Loan_Term": loan_term,
                "Loan_Purpose": optional_category(loan_purpose),
                "Property_Area": optional_category(property_area),
                "Education_Level": optional_category(education_level),
                "Employer_Category": optional_category(employer_category),
            }
        ]
    )

    prediction = model.predict(applicant)[0]
    classes = list(model.named_steps["classifier"].classes_)
    yes_score = model.predict_proba(applicant)[0, classes.index("Yes")]
    result_style = "signal-yes" if prediction == "Yes" else "signal-no"
    result_copy = (
        "This input is more aligned with examples carrying the 'Yes' label in the training data."
        if prediction == "Yes"
        else "This input is more aligned with examples carrying the 'No' label in the training data."
    )
    st.markdown(
        f"""
        <section class="result-card {result_style}">
            <p class="result-eyebrow">Advisory model output</p>
            <h2 class="result-title">Training-label signal: {prediction}</h2>
            <p class="result-description">{result_copy}</p>
            <div class="probability-row">
                <span>Uncalibrated model score for the 'Yes' label</span>
                <span class="probability-value">{yes_score:.1%}</span>
            </div>
            <div class="probability-track">
                <div class="probability-fill" style="width: {yes_score:.1%};"></div>
            </div>
            <p class="fine-print">
                This score is not a probability of actual loan approval. It is experimental and may reflect
                bias in its small training sample. A reviewer must assess the application independently
                using approved criteria and processes.
            </p>
        </section>
        """,
        unsafe_allow_html=True,
    )
