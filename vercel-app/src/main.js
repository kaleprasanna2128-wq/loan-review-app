import { PublicClientApplication } from "@azure/msal-browser";
import "./style.css";

const scopes = ["openid", "profile"];
const signInPanel = document.querySelector("#sign-in-panel");
const appPanel = document.querySelector("#app-panel");
const configurationError = document.querySelector("#configuration-error");
const signInError = document.querySelector("#sign-in-error");
const estimateError = document.querySelector("#estimate-error");
const loadingOverlay = document.querySelector("#loading-overlay");
const loanForm = document.querySelector("#loan-form");
const estimateButton = document.querySelector("#estimate-button");
const resultCard = document.querySelector("#result-card");

let msalClient;
let activeAccount;

function showSignInError(message) {
  signInError.textContent = message;
  signInError.hidden = !message;
}

function showEstimateError(message) {
  estimateError.textContent = message;
  estimateError.hidden = !message;
}

function showSignedIn(account) {
  activeAccount = account;
  msalClient.setActiveAccount(account);
  document.querySelector("#signed-in-label").textContent = "Signed in with Microsoft";
  signInPanel.hidden = true;
  appPanel.hidden = false;
  signInError.hidden = true;
}

async function loadConfiguration() {
  const response = await fetch("/api/config", { cache: "no-store" });
  if (!response.ok) {
    throw new Error("Missing deployment configuration");
  }

  const configuration = await response.json();
  if (!configuration.tenantId || !configuration.clientId) {
    throw new Error("Missing deployment configuration");
  }

  const redirectUri = new URL("/", window.location.origin).href;
  msalClient = new PublicClientApplication({
    auth: {
      clientId: configuration.clientId,
      authority: `https://login.microsoftonline.com/${configuration.tenantId}`,
      redirectUri,
    },
    cache: {
      cacheLocation: "sessionStorage",
      storeAuthStateInCookie: false,
    },
  });
  await msalClient.initialize();
  document.querySelector("#sign-in-button").disabled = false;

  const accounts = msalClient.getAllAccounts();
  const account = msalClient.getActiveAccount() || accounts[0];
  if (account) {
    msalClient.setActiveAccount(account);
    try {
      await msalClient.acquireTokenSilent({ scopes, account });
      showSignedIn(account);
    } catch {
      activeAccount = account;
      showSignInError("Your session needs attention. Sign in again to continue.");
    }
  }
}

document.querySelector("#sign-in-button").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  showSignInError("");

  try {
    const result = await msalClient.loginPopup({ scopes });
    if (!result.idToken || !result.account) {
      throw new Error("Microsoft did not return a sign-in token.");
    }
    showSignedIn(result.account);
  } catch (error) {
    console.error("Microsoft sign-in failed:", error.name);
    showSignInError("Sign-in was not completed. Please try again with your organization account.");
  } finally {
    button.disabled = false;
  }
});

document.querySelector("#sign-out-button").addEventListener("click", async () => {
  try {
    await msalClient.logoutPopup({ account: activeAccount });
  } finally {
    activeAccount = undefined;
    appPanel.hidden = true;
    signInPanel.hidden = false;
    resultCard.hidden = true;
    loanForm.reset();
  }
});

loanForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!loanForm.reportValidity()) {
    return;
  }

  showEstimateError("");
  resultCard.hidden = true;
  estimateButton.disabled = true;
  loadingOverlay.hidden = false;
  loadingOverlay.setAttribute("aria-hidden", "false");
  loanForm.setAttribute("aria-busy", "true");

  try {
    const tokenResult = await msalClient.acquireTokenSilent({
      scopes,
      account: activeAccount,
    });
    if (!tokenResult.idToken) {
      throw new Error("Microsoft did not return a sign-in token.");
    }
    const formData = new FormData(loanForm);
    const applicant = Object.fromEntries(
      Array.from(formData.entries(), ([name, value]) => {
        const field = loanForm.elements.namedItem(name);
        return [name, field.type === "number" ? Number(value) : value];
      }),
    );
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${tokenResult.idToken}`,
        "Content-Type": "application/json",
      },
      cache: "no-store",
      body: JSON.stringify(applicant),
    });

    if (response.status === 401) {
      appPanel.hidden = true;
      signInPanel.hidden = false;
      showSignInError("Your sign-in expired. Sign in again to continue.");
      return;
    }
    if (response.status === 503) {
      throw new Error("The estimate service is not configured or is temporarily unavailable.");
    }
    if (!response.ok) {
      throw new Error("The estimate service could not complete the request.");
    }

    const result = await response.json();
    const score = Number(result.yes_score);
    if (!["Yes", "No"].includes(result.signal) || !Number.isFinite(score) || score < 0 || score > 1) {
      throw new Error("The estimate service returned an invalid response.");
    }

    const resultCopy = result.signal === "Yes"
      ? "This input is more aligned with examples carrying the 'Yes' label in the training data."
      : "This input is more aligned with examples carrying the 'No' label in the training data.";
    document.querySelector("#result-title").textContent =
      `Training-label signal: ${result.signal}`;
    document.querySelector("#result-description").textContent = resultCopy;
    document.querySelector("#score-value").textContent =
      `${(score * 100).toFixed(1)}%`;
    const scoreFill = document.querySelector("#score-fill");
    scoreFill.style.width = `${score * 100}%`;
    resultCard.classList.toggle("signal-no", result.signal === "No");
    resultCard.classList.toggle("signal-yes", result.signal === "Yes");
    resultCard.querySelector(".score-track").setAttribute(
      "aria-valuenow",
      String(Math.round(score * 100)),
    );
    resultCard.hidden = false;
    resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    console.error("Loan estimate failed:", error.name);
    showEstimateError("We couldn't complete the estimate. Check your connection and try again.");
  } finally {
    loadingOverlay.hidden = true;
    loadingOverlay.setAttribute("aria-hidden", "true");
    estimateButton.disabled = false;
    loanForm.removeAttribute("aria-busy");
  }
});

loadConfiguration().catch((error) => {
  console.error("App configuration could not be loaded:", error.name);
  configurationError.hidden = false;
  signInPanel.hidden = true;
});
