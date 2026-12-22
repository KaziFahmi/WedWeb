(() => {
  const form = document.getElementById("lookupForm");
  const input = document.getElementById("lookupQuery");
  const submitBtn = document.getElementById("lookupSubmitBtn");
  const statusEl = document.getElementById("lookupStatus");
  const resultEl = document.getElementById("lookupResult");
  const notFoundEl = document.getElementById("lookupNotFound");
  const guestNameEl = document.getElementById("resultGuestName");
  const openLinkEl = document.getElementById("openInviteLink");
  const copyBtn = document.getElementById("copyInviteBtn");
  const copyFeedbackEl = document.getElementById("copyFeedback");

  let currentInviteUrl = "";

  function setStatus(message, isError = false) {
    if (!statusEl) return;
    if (!message) {
      statusEl.textContent = "";
      statusEl.hidden = true;
      statusEl.dataset.state = "";
      return;
    }
    statusEl.textContent = message;
    statusEl.dataset.state = isError ? "error" : "info";
    statusEl.hidden = false;
  }

  function hidePanels() {
    if (resultEl) resultEl.hidden = true;
    if (notFoundEl) notFoundEl.hidden = true;
    if (copyFeedbackEl) {
      copyFeedbackEl.hidden = true;
      copyFeedbackEl.textContent = "";
    }
  }

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch {
        // Fall through to textarea fallback
      }
    }

    const helper = document.createElement("textarea");
    helper.value = text;
    helper.setAttribute("readonly", "");
    helper.style.position = "fixed";
    helper.style.top = "-9999px";
    helper.style.left = "-9999px";
    document.body.appendChild(helper);

    helper.focus();
    helper.select();
    helper.setSelectionRange(0, text.length);

    let copied = false;
    try {
      copied = document.execCommand("copy");
    } catch {
      copied = false;
    } finally {
      document.body.removeChild(helper);
    }
    return copied;
  }

  copyBtn?.addEventListener("click", async () => {
    if (!currentInviteUrl || !copyFeedbackEl) return;
    const absoluteUrl = new URL(currentInviteUrl, window.location.origin).href;
    const copied = await copyText(absoluteUrl);

    if (copied) {
      copyFeedbackEl.textContent = "Invitation URL copied to clipboard.";
      copyFeedbackEl.dataset.state = "ok";
    } else {
      copyFeedbackEl.textContent = `Copy manually: ${absoluteUrl}`;
      copyFeedbackEl.dataset.state = "info";
    }
    copyFeedbackEl.hidden = false;
  });

  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const query = (input?.value || "").trim();
    hidePanels();

    if (!query) {
      setStatus("Please enter your exact name, email, or phone number.", true);
      input?.focus();
      return;
    }

    if (submitBtn) submitBtn.disabled = true;
    setStatus("Checking invitation...");

    try {
      const response = await fetch("/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({ query }),
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        setStatus(data.error || "Could not verify your invitation right now.", true);
        return;
      }

      setStatus("");

      if (data.matched && data.invitation_url) {
        currentInviteUrl = data.invitation_url;
        if (guestNameEl) guestNameEl.textContent = data.guest_name || "Guest";
        if (openLinkEl) openLinkEl.href = data.invitation_url;
        if (resultEl) resultEl.hidden = false;
      } else {
        currentInviteUrl = "";
        if (notFoundEl) notFoundEl.hidden = false;
      }
    } catch {
      setStatus("Network error while checking your invitation. Please try again.", true);
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
  });
})();
