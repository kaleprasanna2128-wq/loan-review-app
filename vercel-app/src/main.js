import "./style.css";

const estimateError = document.querySelector("#estimate-error");
const loadingOverlay = document.querySelector("#loading-overlay");
const loanForm = document.querySelector("#loan-form");
const estimateButton = document.querySelector("#estimate-button");
const resultCard = document.querySelector("#result-card");

function showEstimateError(message) {
  estimateError.textContent = message;
  estimateError.hidden = !message;
}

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
        "Content-Type": "application/json",
      },
      cache: "no-store",
      body: JSON.stringify(applicant),
    });

    if (response.status === 503) {
      throw new Error("The estimate service is temporarily unavailable.");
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
