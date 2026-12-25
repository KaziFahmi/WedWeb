(() => {
  const shell = document.getElementById("inviteShell");
  const openBtn = document.getElementById("openEnvelopeBtn");
  const closeButtons = document.querySelectorAll(".close-envelope-btn");

  let curtainTimerId = null;
  let swapTimerId = null;
  let finishTimerId = null;
  let isTransitioning = false;

  function clearEnvelopeTimers() {
    window.clearTimeout(curtainTimerId);
    window.clearTimeout(swapTimerId);
    window.clearTimeout(finishTimerId);
  }

  function syncHtmlSnapState(isOpen) {
    document.documentElement.classList.toggle("invite-is-open", isOpen);
  }

  function setEnvelopeOpen(open) {
    if (!shell || !openBtn) return;
    clearEnvelopeTimers();

    const prefersReducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;

    if (open) {
      if (isTransitioning || shell.classList.contains("is-open")) return;
      openBtn.setAttribute("aria-expanded", "true");
      openBtn.disabled = true;

      if (prefersReducedMotion) {
        shell.classList.remove("is-opening", "is-closing", "is-folding", "is-curtain-visible");
        shell.classList.add("is-open");
        syncHtmlSnapState(true);
        openBtn.disabled = false;
        window.scrollTo({ top: 0, behavior: "instant" });
        return;
      }

      isTransitioning = true;
      shell.classList.remove("is-closing", "is-folding", "is-open");
      shell.classList.add("is-opening");

      curtainTimerId = window.setTimeout(() => {
        shell.classList.add("is-curtain-visible");
      }, 760);

      swapTimerId = window.setTimeout(() => {
        window.scrollTo({ top: 0, behavior: "instant" });
        shell.classList.remove("is-opening");
        shell.classList.add("is-open");
        syncHtmlSnapState(true);
        shell.classList.remove("is-curtain-visible");
      }, 1040);

      finishTimerId = window.setTimeout(() => {
        openBtn.disabled = false;
        isTransitioning = false;
      }, 1380);
    } else {
      if (isTransitioning && shell.classList.contains("is-closing")) return;
      openBtn.setAttribute("aria-expanded", "false");
      openBtn.disabled = true;
      syncHtmlSnapState(false);

      if (prefersReducedMotion) {
        shell.classList.remove("is-open", "is-opening", "is-closing", "is-folding", "is-curtain-visible");
        openBtn.disabled = false;
        window.scrollTo({ top: 0, behavior: "instant" });
        return;
      }

      isTransitioning = true;

      shell.classList.remove("is-open", "is-opening", "is-curtain-visible");
      shell.classList.add("is-closing");

      curtainTimerId = window.setTimeout(() => {
        shell.classList.add("is-curtain-visible");
      }, 80);

      swapTimerId = window.setTimeout(() => {
        window.scrollTo({ top: 0, behavior: "instant" });
        shell.classList.remove("is-curtain-visible");
        shell.classList.add("is-folding");
      }, 340);

      finishTimerId = window.setTimeout(() => {
        shell.classList.remove("is-closing", "is-folding");
        openBtn.disabled = false;
        isTransitioning = false;
        openBtn.focus({ preventScroll: true });
      }, 1380);
    }
  }

  syncHtmlSnapState(Boolean(shell?.classList.contains("is-open")));

  openBtn?.addEventListener("click", () => setEnvelopeOpen(true));
  closeButtons.forEach((btn) => {
    btn.addEventListener("click", () => setEnvelopeOpen(false));
  });

  // Smooth scroll for "Begin The Story" (.scroll-cue) and any in-chapter anchor links
  const prefersReducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;

  document.querySelectorAll('#invitationChapters a[href^="#"]').forEach((link) => {
    link.addEventListener("click", (event) => {
      const hash = link.getAttribute("href");
      if (!hash || hash === "#") return;

      const target = document.querySelector(hash);
      if (!target) return;

      event.preventDefault();
      target.scrollIntoView({
        behavior: prefersReducedMotion ? "auto" : "smooth",
        block: "start",
      });
    });
  });

  // Animated downward arrow cues on chapters after the invocation (which already has "Begin The Story")
  const chapters = Array.from(document.querySelectorAll("#invitationChapters .chapter"));

  chapters.forEach((chapter, idx) => {
    if (idx === 0 || chapter.querySelector(".scroll-cue")) return;
    const nextChapter = chapters[idx + 1];
    if (!nextChapter) return;
    if (chapter.querySelector(".chapter-next-btn")) return;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chapter-next-btn";
    btn.setAttribute("aria-label", "Move to next section");
    btn.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M6 13l6 6 6-6"/></svg>`;

    btn.addEventListener("click", () => {
      nextChapter.scrollIntoView({
        behavior: prefersReducedMotion ? "auto" : "smooth",
        block: "start",
      });
    });

    chapter.appendChild(btn);
  });

  // Private Wishes (PUT to current invitation route when guest_pid is present)
  const wishesChapter = document.getElementById("wishesChapter");
  const composeView = document.getElementById("wishComposeView");
  const sentView = document.getElementById("wishSentView");
  const wishForm = document.getElementById("wishForm");
  const wishTextarea = document.getElementById("wishTextarea");
  const wishSubmitBtn = document.getElementById("wishSubmitBtn");
  const cancelEditBtn = document.getElementById("wishCancelEditBtn");
  const changeWishBtn = document.getElementById("changeWishBtn");
  const savedTextEl = document.getElementById("wishSavedText");
  const composeFeedback = document.getElementById("wishFeedback");
  const sentFeedback = document.getElementById("wishSentFeedback");

  const rawPid = (wishesChapter?.dataset.guestPid || "").trim();
  const hasValidPid = rawPid !== "" && rawPid !== "None" && rawPid !== "null";

  if (wishesChapter && hasValidPid && wishForm && wishTextarea && composeView && sentView) {
    const parsedPid = /^\d+$/.test(rawPid) ? Number(rawPid) : rawPid;
    let currentWish = (wishesChapter.dataset.guestWish || "").trim();
    let isEditingExisting = false;

    function setFeedback(el, message, isError = false) {
      if (!el) return;
      if (!message) {
        el.textContent = "";
        el.hidden = true;
        el.dataset.state = "";
        return;
      }
      el.textContent = message;
      el.dataset.state = isError ? "error" : "ok";
      el.hidden = false;
    }

    function showSentView(wishText, statusMessage = "") {
      currentWish = wishText;
      isEditingExisting = false;
      if (savedTextEl) savedTextEl.textContent = wishText;
      composeView.hidden = true;
      sentView.hidden = false;
      setFeedback(composeFeedback, "");
      setFeedback(sentFeedback, statusMessage, false);
    }

    function showComposeView({ prefill = "", editingExisting = false, statusMessage = "" } = {}) {
      isEditingExisting = editingExisting;
      wishTextarea.value = prefill;
      if (wishSubmitBtn) {
        wishSubmitBtn.textContent = editingExisting ? "Update Your Wishes" : "Send Your Wishes";
      }
      if (cancelEditBtn) {
        cancelEditBtn.hidden = !editingExisting;
      }
      sentView.hidden = true;
      composeView.hidden = false;
      setFeedback(sentFeedback, "");
      setFeedback(composeFeedback, statusMessage, Boolean(statusMessage));
    }

    if (currentWish) {
      showSentView(currentWish);
    } else {
      showComposeView({ prefill: "", editingExisting: false });
    }

    changeWishBtn?.addEventListener("click", () => {
      showComposeView({ prefill: currentWish, editingExisting: true });
      wishTextarea.focus();
    });

    cancelEditBtn?.addEventListener("click", () => {
      if (currentWish) {
        showSentView(currentWish);
      } else {
        showComposeView({ prefill: "", editingExisting: false });
      }
    });

    wishForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const message = wishTextarea.value.trim();

      if (!message) {
        setFeedback(composeFeedback, "Please write a message before sending.", true);
        wishTextarea.focus();
        return;
      }

      if (wishSubmitBtn) wishSubmitBtn.disabled = true;
      if (cancelEditBtn) cancelEditBtn.disabled = true;
      setFeedback(
        composeFeedback,
        isEditingExisting ? "Updating your wish..." : "Sending your wish...",
        false,
      );

      try {
        const response = await fetch(window.location.pathname, {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            pid: parsedPid,
            wishes: message,
          }),
        });

        let payload = {};
        try {
          payload = await response.json();
        } catch {
          payload = {};
        }

        if (!response.ok) {
          const errMsg = payload.error || "Could not save your wishes. Please try again.";
          setFeedback(composeFeedback, errMsg, true);
          return;
        }

        const savedWish =
          typeof payload.wishes === "string" && payload.wishes.trim()
            ? payload.wishes.trim()
            : typeof payload.guest?.wishes === "string" && payload.guest.wishes.trim()
              ? payload.guest.wishes.trim()
              : message;

        showSentView(savedWish, isEditingExisting ? "Your wish was updated." : "Your wish was saved.");
      } catch {
        setFeedback(composeFeedback, "Network error while saving your wish. Please retry.", true);
      } finally {
        if (wishSubmitBtn) wishSubmitBtn.disabled = false;
        if (cancelEditBtn) cancelEditBtn.disabled = false;
      }
    });
  }

  // Countdown
  const countdownPanel = document.querySelector(".countdown-panel");
  if (!countdownPanel) return;

  const daysEl = document.getElementById("cdDays");
  const hoursEl = document.getElementById("cdHours");
  const minsEl = document.getElementById("cdMinutes");
  const secsEl = document.getElementById("cdSeconds");
  const gridEl = document.getElementById("countdownGrid");
  const statusEl = document.getElementById("countdownStatus");

  const rawTarget = (countdownPanel.dataset.target || "").trim();
  const targetMs = rawTarget ? Date.parse(rawTarget) : Number.NaN;
  const DAY_MS = 86400 * 1000;

  function showStatus(message) {
    if (gridEl) gridEl.hidden = true;
    if (statusEl) {
      statusEl.textContent = message;
      statusEl.hidden = false;
    }
  }

  if (Number.isNaN(targetMs)) {
    showStatus("Celebration countdown unavailable.");
    return;
  }

  function tickCountdown() {
    try {
      const diff = targetMs - Date.now();

      if (diff <= -DAY_MS) {
        showStatus("The wedding celebration has passed.");
        return;
      }

      if (diff <= 0) {
        showStatus("The blessed day has arrived.");
        return;
      }

      if (gridEl) gridEl.hidden = false;
      if (statusEl) statusEl.hidden = true;

      const totalSec = Math.floor(diff / 1000);
      const days = Math.floor(totalSec / 86400);
      const hours = Math.floor((totalSec % 86400) / 3600);
      const mins = Math.floor((totalSec % 3600) / 60);
      const secs = totalSec % 60;

      if (daysEl) daysEl.textContent = String(days);
      if (hoursEl) hoursEl.textContent = String(hours).padStart(2, "0");
      if (minsEl) minsEl.textContent = String(mins).padStart(2, "0");
      if (secsEl) secsEl.textContent = String(secs).padStart(2, "0");
    } catch {
      showStatus("Celebration countdown unavailable.");
    }
  }

  tickCountdown();
  const intervalId = window.setInterval(tickCountdown, 1000);
  window.addEventListener("pagehide", () => window.clearInterval(intervalId), { once: true });
})();
