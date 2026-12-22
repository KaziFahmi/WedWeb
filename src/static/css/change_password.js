(() => {
  const form = document.getElementById("changePasswordForm");
  const newInput = document.getElementById("newPassword");
  const confirmInput = document.getElementById("confirmPassword");
  const feedback = document.getElementById("matchFeedback");
  const submitBtn = document.getElementById("submitPasswordBtn");

  if (!form || !newInput || !confirmInput || !feedback || !submitBtn) {
    return;
  }

  function validateMatch() {
    const newVal = newInput.value;
    const confirmVal = confirmInput.value;

    // Only complain once the user has typed into the confirmation field
    if (confirmVal.length === 0) {
      feedback.hidden = true;
      confirmInput.removeAttribute("aria-invalid");
      confirmInput.setCustomValidity("");
      submitBtn.disabled = false;
      return;
    }

    const matches = newVal === confirmVal;
    feedback.hidden = matches;
    submitBtn.disabled = !matches;

    if (matches) {
      confirmInput.removeAttribute("aria-invalid");
      confirmInput.setCustomValidity("");
    } else {
      confirmInput.setAttribute("aria-invalid", "true");
      confirmInput.setCustomValidity("Passwords must match.");
    }
  }

  newInput.addEventListener("input", validateMatch);
  confirmInput.addEventListener("input", validateMatch);

  form.addEventListener("submit", (event) => {
    validateMatch();
    if (submitBtn.disabled) {
      event.preventDefault();
      confirmInput.focus();
    }
  });
})();
