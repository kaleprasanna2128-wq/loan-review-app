# Internal loan review pilot

This Streamlit app is an **internal, experimental decision-support pilot**. It is
not validated for lending and must not be used to approve, deny, price, or set
terms for a loan. A qualified reviewer must make any decision independently.
The model was trained on a small sample dataset and its displayed score is not
a calibrated probability of approval.

The app does not intentionally save applicant inputs. Do not enter names,
account numbers, or other direct identifiers. This project excludes the source
CSV and training notebook from deployment.

## Run locally

In PowerShell:

```powershell
$env:APP_ENV = "development"
.\.venv\Scripts\python.exe run_app.py
```

Open `http://127.0.0.1:8501`.

## Deploy to Render

1. Keep the GitHub repository private and connect it to Render.
2. Create a single-tenant Microsoft Entra ID app registration for a Web
   application. After Render creates the service, register
   `https://<your-render-service>.onrender.com/oauth2callback` as its redirect
   URI. Use the tenant-specific OpenID configuration.
3. In Render, set `MICROSOFT_TENANT_ID`, `MICROSOFT_CLIENT_ID`, and
   `MICROSOFT_CLIENT_SECRET` as environment variables. Never commit or paste
   client secrets into source files or chat. Render generates
   `STREAMLIT_COOKIE_SECRET`.
4. Deploy the Blueprint from `render.yaml`. The startup script creates the
   Streamlit OIDC secrets file from Render environment variables at runtime;
   that file is excluded from Git.

The Blueprint uses Render's free plan for a pilot, which may sleep after
inactivity and is not suitable for a production lending workflow. Upgrade the
service and complete independent model, privacy, fairness, and compliance
validation before any broader operational use.
