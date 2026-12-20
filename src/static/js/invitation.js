(() => {
  const shell = document.getElementById("inviteShell");
  const openBtn = document.getElementById("openEnvelopeBtn");
  const closeBtn = document.getElementById("closeEnvelopeBtn");

  function setEnvelopeOpen(open) {
    if (!shell || !openBtn) return;
    shell.classList.toggle("is-open", open);
    openBtn.setAttribute("aria-expanded", String(open));
    if (open) {
      window.scrollTo({ top: 0, behavior: "instant" });
    }
  }

  openBtn?.addEventListener("click", () => setEnvelopeOpen(true));
  closeBtn?.addEventListener("click", () => setEnvelopeOpen(false));

  const countdownPanel = document.querySelector(".countdown-panel");
  if (!countdownPanel) return;

  const daysEl = document.getElementById("cdDays");
  const hoursEl = document.getElementById("cdHours");
  const minsEl = document.getElementById("cdMinutes");
  const secsEl = document.getElementById("cdSeconds");
  const gridEl = document.getElementById("countdownGrid");
  const statusEl = document.getElementById("countdownStatus");

  const rawTarget = countdownPanel.dataset.target || "";
  const targetMs = Date.parse(rawTarget);
  const DAY_MS = 86400 * 1000;

  function showStatus(message) {
    if (gridEl) gridEl.hidden = true;
    if (statusEl) {
      statusEl.textContent = message;
      statusEl.hidden = false;
    }
  }

  if (Number.isNaN(targetMs)) {
    showStatus("Thursday, January 14, 2027 at 7:00 PM.");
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
      showStatus("Thursday, January 14, 2027 at 7:00 PM.");
    }
  }

  tickCountdown();
  const intervalId = window.setInterval(tickCountdown, 1000);
  window.addEventListener("pagehide", () => window.clearInterval(intervalId), { once: true });
})();
