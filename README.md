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

## Deploy the Vercel version

The Vercel-compatible frontend and Python prediction API live in `vercel-app/`.
The original Streamlit app remains at the repository root.

1. In Vercel project settings, set **Root Directory** to `vercel-app` and choose
   the **Vite** framework preset. Use `npm run build` and `dist` if build
   settings need to be entered manually.
2. Add these Production environment variables in **Settings → Environment
   Variables**:
   - `MICROSOFT_TENANT_ID`
   - `MICROSOFT_CLIENT_ID`
3. In the Entra app registration, add the production app URL with a trailing
   slash as a **Single-page application (SPA)** redirect URI. The browser uses
   Microsoft sign-in; the Python API validates the signed token and configured
   tenant. No client secret is needed for this Vercel version.
4. Deploy the `main` branch. Sign-in remains unavailable until both environment
   variables and the matching Entra SPA redirect URI are configured.

The Vercel API uses a compact JSON export of the trained random forest so it
does not need to package scikit-learn, pandas, or NumPy. After retraining the
root model, regenerate the Vercel artifact from the repository root with:

```powershell
.\.venv\Scripts\python.exe scripts\export_vercel_model.py
```

For local checks from `vercel-app/`, run `npm install`, `npm run build`, and
`..\\.venv\\Scripts\\python.exe -m unittest discover -s tests`.

## Deploy to Streamlit Community Cloud

1. Connect the private GitHub repository to Streamlit Community Cloud.
2. Deploy branch `main`, with `app.py` as the main file. Choose an app URL so
   you know its host before configuring Entra.
3. In **Advanced settings → Secrets**, add the following TOML, replacing the
   placeholders. Use the callback URL shown by the deployed app:

   ```toml
   MICROSOFT_TENANT_ID = "<tenant-id>"

   [auth]
   redirect_uri = "https://<app-name>.streamlit.app/oauth2callback"
   cookie_secret = "<random secret of at least 32 characters>"

   [auth.microsoft]
   client_id = "<application-client-id>"
   client_secret = "<client-secret-value>"
   server_metadata_url = "https://login.microsoftonline.com/<tenant-id>/v2.0/.well-known/openid-configuration"
   ```

4. In the Entra app registration, add the same callback URL under the **Web**
   platform redirect URIs.
5. Never commit or paste client secrets into source files or chat. Keep the app
   private through Entra sign-in and restrict the registration to your tenant.

The included `render.yaml` is an alternative hosting option; its Render
environment variables must be configured separately.
