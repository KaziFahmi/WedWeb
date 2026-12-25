(() => {
  const body = document.body;
  const baseUrl = (body.dataset.baseUrl || window.location.origin).replace(/\/+$/, "");

  const tableBody = document.querySelector("#guestTable tbody");
  const searchInput = document.getElementById("guestSearchInput");
  const countLabel = document.getElementById("guestCountLabel");
  const paginationMetaLabel = document.getElementById("paginationMetaLabel");

  // Excel import controls
  const openImportBtn = document.getElementById("openImportExcelBtn");
  const importInput = document.getElementById("importExcelInput");
  const importStatusStack = document.getElementById("importStatusStack");
  const importStatusMessage = document.getElementById("importStatusMessage");

  // Add Guest modal
  const addModal = document.getElementById("addGuestModal");
  const addForm = document.getElementById("addGuestForm");
  const addAlert = document.getElementById("addGuestModalAlert");
  const openAddBtn = document.getElementById("openAddGuestBtn");
  const closeAddBtn = document.getElementById("closeAddGuestModalBtn");
  const cancelAddBtn = document.getElementById("cancelAddGuestBtn");
  const addNameInput = document.getElementById("addGuestNameInput");
  const addEmailInput = document.getElementById("addGuestEmailInput");
  const addPhoneInput = document.getElementById("addGuestPhoneInput");
  const addFamilyInvitedInput = document.getElementById("addGuestFamilyInvitedInput");

  // View / Edit modal
  const guestModal = document.getElementById("guestModal");
  const guestForm = document.getElementById("guestModalForm");
  const guestAlert = document.getElementById("guestModalAlert");
  const closeGuestBtn = document.getElementById("closeGuestModalBtn");
  const guestPidInput = document.getElementById("guestPidInput");
  const guestNameInput = document.getElementById("guestNameInput");
  const guestTokenInput = document.getElementById("guestTokenInput");
  const guestEmailInput = document.getElementById("guestEmailInput");
  const guestPhoneInput = document.getElementById("guestPhoneInput");
  const guestFamilyInvitedInput = document.getElementById("guestFamilyInvitedInput");
  const guestWishText = document.getElementById("guestWishText");
  const toggleEditBtn = document.getElementById("toggleEditBtn");
  const cancelEditBtn = document.getElementById("cancelEditBtn");
  const openUninviteBtn = document.getElementById("openUninviteBtn");

  // Uninvite confirmation modal
  const uninviteModal = document.getElementById("uninviteModal");
  const uninviteForm = document.getElementById("uninviteConfirmForm");
  const uninviteAlert = document.getElementById("uninviteModalAlert");
  const closeUninviteBtn = document.getElementById("closeUninviteModalBtn");
  const cancelUninviteBtn = document.getElementById("cancelUninviteBtn");
  const uninviteTargetName = document.getElementById("uninviteTargetName");
  const uninvitePidInput = document.getElementById("uninvitePidInput");
  const uninviteConfirmInput = document.getElementById("uninviteConfirmInput");
  const confirmUninviteBtn = document.getElementById("confirmUninviteBtn");

  let activeRow = null;
  let snapshot = null;
  let expectedUninviteName = "";
  let isSavingGuest = false;
  let isImportingExcel = false;
  let reopenGuestModalOnCancel = false;

  const parseNonNegInt = (val, fallback = 0) => {
    const parsed = Number.parseInt(val || "", 10);
    return Number.isFinite(parsed) && parsed >= 0 ? parsed : fallback;
  };

  const normalizeFamilyInvited = (value) => {
    if (value === true || value === 1) return true;
    if (value === false || value === 0 || value === null || value === undefined) return false;
    const normalized = String(value).trim().toLowerCase();
    return normalized === "true" || normalized === "1" || normalized === "yes" || normalized === "on";
  };

  let totalGuests = parseNonNegInt(
    tableBody?.dataset.totalGuests,
    tableBody ? tableBody.querySelectorAll("tr.guest-row").length : 0
  );

  const getPageOffset = () => parseNonNegInt(tableBody?.dataset.pageOffset, 0);
  const getCurrentPage = () => Math.max(1, parseNonNegInt(tableBody?.dataset.currentPage, 1));

  const showAlert = (el, message) => {
    if (!el) return;
    el.textContent = message;
    el.hidden = false;
  };

  const hideAlert = (el) => {
    if (!el) return;
    el.textContent = "";
    el.hidden = true;
  };

  const showImportBanner = (message, isError = false) => {
    if (!importStatusStack || !importStatusMessage) return;
    importStatusMessage.textContent = message;
    importStatusMessage.classList.toggle("flash-error", isError);
    importStatusMessage.classList.toggle("flash-success", !isError);
    importStatusStack.hidden = false;
  };

  const buildInviteUrl = (token) => `${baseUrl}/invitation/${encodeURIComponent(token)}`;

  const copyText = async (text) => {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
  };

  const ensureBaseSerials = () => {
    if (!tableBody) return;
    const rows = Array.from(tableBody.querySelectorAll("tr.guest-row"));
    const pageOffset = getPageOffset();

    rows.forEach((row, index) => {
      if (!row.dataset.baseSl) {
        const cellText = row.querySelector(".col-sl")?.textContent?.trim() || "";
        const parsedCell = Number.parseInt(cellText, 10);
        row.dataset.baseSl = String(
          Number.isFinite(parsedCell) && parsedCell > 0 ? parsedCell : pageOffset + index + 1
        );
      }
    });
  };

  const updatePaginationMeta = () => {
    if (!paginationMetaLabel) return;
    const perPage = 100;
    const totalPages = Math.max(1, Math.ceil(totalGuests / perPage));
    const currentPage = Math.min(getCurrentPage(), totalPages);
    paginationMetaLabel.textContent = `Page ${currentPage} of ${totalPages} (${totalGuests} total)`;
  };

  const refreshSlAndCount = () => {
    if (!tableBody) return;
    ensureBaseSerials();

    const rows = Array.from(tableBody.querySelectorAll("tr.guest-row"));
    const hasQuery = Boolean(searchInput && searchInput.value.trim());
    let visibleCount = 0;

    rows.forEach((row) => {
      const isHidden = row.dataset.filtered === "true";
      if (!isHidden) {
        visibleCount += 1;
        const slCell = row.querySelector(".col-sl");
        if (slCell && row.dataset.baseSl) {
          slCell.textContent = row.dataset.baseSl;
        }
      }
    });

    if (countLabel) {
      if (hasQuery) {
        countLabel.textContent = `${visibleCount} of ${totalGuests} ${totalGuests === 1 ? "guest" : "guests"}`;
      } else {
        countLabel.textContent = `${totalGuests} ${totalGuests === 1 ? "guest" : "guests"}`;
      }
    }

    updatePaginationMeta();
  };

  const applySearchFilter = () => {
    if (!tableBody || !searchInput) return;
    const query = searchInput.value.trim().toLowerCase();
    const rows = Array.from(tableBody.querySelectorAll("tr.guest-row"));

    rows.forEach((row) => {
      const hay = [
        row.dataset.name || "",
        row.dataset.token || "",
        row.dataset.email || "",
        row.dataset.phone || "",
      ]
        .join(" ")
        .toLowerCase();
      const match = !query || hay.includes(query);
      row.dataset.filtered = match ? "false" : "true";
      row.hidden = !match;
    });

    refreshSlAndCount();
  };

  const setGuestEditMode = (editing) => {
    guestNameInput.readOnly = !editing;
    guestEmailInput.readOnly = !editing;
    guestPhoneInput.readOnly = !editing;
    if (guestFamilyInvitedInput) guestFamilyInvitedInput.disabled = !editing;

    if (openUninviteBtn) openUninviteBtn.disabled = editing;
    if (cancelEditBtn) cancelEditBtn.hidden = !editing;

    if (toggleEditBtn) {
      toggleEditBtn.dataset.mode = editing ? "edit" : "view";
      toggleEditBtn.type = "button";
      toggleEditBtn.textContent = editing ? "Save Changes" : "Edit";
      toggleEditBtn.classList.toggle("btn-gold", editing);
      toggleEditBtn.classList.toggle("btn-outline-dark", !editing);
    }

    hideAlert(guestAlert);
    if (editing) {
      guestNameInput.focus();
    }
  };

  const populateGuestModalFromRow = (row) => {
    activeRow = row;
    snapshot = {
      pid: row.dataset.pid || "",
      name: row.dataset.name || "",
      token: row.dataset.token || "",
      email: row.dataset.email || "",
      phone: row.dataset.phone || "",
      wish: row.dataset.wish || "",
      isFamilyInvited: normalizeFamilyInvited(row.dataset.familyInvited),
    };

    guestPidInput.value = snapshot.pid;
    guestNameInput.value = snapshot.name;
    guestTokenInput.value = snapshot.token;
    guestEmailInput.value = snapshot.email;
    guestPhoneInput.value = snapshot.phone;
    if (guestFamilyInvitedInput) guestFamilyInvitedInput.checked = snapshot.isFamilyInvited;
    guestWishText.textContent = snapshot.wish.trim()
      ? snapshot.wish
      : "This person hasn't left you any message yet.";

    setGuestEditMode(false);
  };

  const createGuestRow = (guest, baseSl) => {
    const familyInvited = normalizeFamilyInvited(
      guest.is_family_invited ?? guest.isFamilyInvited ?? guest.family_invited
    );

    const tr = document.createElement("tr");
    tr.className = "guest-row";
    tr.dataset.pid = String(guest.pid);
    tr.dataset.baseSl = String(baseSl);
    tr.dataset.token = guest.token || "";
    tr.dataset.name = guest.name || "";
    tr.dataset.email = guest.email || "";
    tr.dataset.phone = guest.phone || "";
    tr.dataset.wish = guest.wishes || guest.wish || "";
    tr.dataset.familyInvited = familyInvited ? "true" : "false";

    const slTd = document.createElement("td");
    slTd.className = "col-sl";
    slTd.dataset.label = "Sl";
    slTd.textContent = String(baseSl);

    const nameTd = document.createElement("td");
    nameTd.className = "col-name";
    nameTd.dataset.label = "Name";
    nameTd.textContent = guest.name || "";

    const linkTd = document.createElement("td");
    linkTd.className = "col-actions";
    linkTd.dataset.label = "Invitation Link";
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "btn-outline copy-link-btn";
    copyBtn.dataset.token = guest.token || "";
    copyBtn.textContent = "Copy Link";
    linkTd.appendChild(copyBtn);

    const detailsTd = document.createElement("td");
    detailsTd.className = "col-actions";
    detailsTd.dataset.label = "Details";
    const viewBtn = document.createElement("button");
    viewBtn.type = "button";
    viewBtn.className = "btn-outline view-edit-btn";
    viewBtn.dataset.pid = String(guest.pid);
    viewBtn.textContent = "View / Edit";
    detailsTd.appendChild(viewBtn);

    tr.append(slTd, nameTd, linkTd, detailsTd);
    return tr;
  };

  const saveGuestChanges = async () => {
    if (guestNameInput.readOnly || !activeRow || isSavingGuest) return;

    const pid = guestPidInput.value.trim();
    const name = guestNameInput.value.trim();
    const email = guestEmailInput.value.trim();
    const phone = guestPhoneInput.value.trim();
    const isFamilyInvited = Boolean(guestFamilyInvitedInput?.checked);

    if (!name) {
      showAlert(guestAlert, "Guest name is required.");
      guestNameInput.focus();
      return;
    }

    hideAlert(guestAlert);
    isSavingGuest = true;
    if (toggleEditBtn) toggleEditBtn.disabled = true;
    if (cancelEditBtn) cancelEditBtn.disabled = true;
    if (guestFamilyInvitedInput) guestFamilyInvitedInput.disabled = true;

    try {
      const res = await fetch(`/admin/guests/${encodeURIComponent(pid)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          email: email || null,
          phone: phone || null,
          is_family_invited: isFamilyInvited,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showAlert(guestAlert, data.error || "Could not update guest.");
        return;
      }

      const updated = data.guest || {
        pid,
        name,
        email,
        phone,
        is_family_invited: isFamilyInvited,
      };
      const updatedFamilyInvited = normalizeFamilyInvited(
        updated.is_family_invited ?? updated.isFamilyInvited ?? isFamilyInvited
      );

      activeRow.dataset.name = updated.name || name;
      activeRow.dataset.email = updated.email || "";
      activeRow.dataset.phone = updated.phone || "";
      activeRow.dataset.familyInvited = updatedFamilyInvited ? "true" : "false";
      const nameCell = activeRow.querySelector(".col-name");
      if (nameCell) nameCell.textContent = activeRow.dataset.name;

      populateGuestModalFromRow(activeRow);
      applySearchFilter();
    } catch {
      showAlert(guestAlert, "Network error while saving changes.");
    } finally {
      isSavingGuest = false;
      if (toggleEditBtn) toggleEditBtn.disabled = false;
      if (cancelEditBtn) cancelEditBtn.disabled = false;
      if (guestFamilyInvitedInput) guestFamilyInvitedInput.disabled = guestNameInput.readOnly;
    }
  };

  // Excel file picker & upload
  openImportBtn?.addEventListener("click", () => {
    if (isImportingExcel || !importInput) return;
    importInput.value = "";
    importInput.click();
  });

  importInput?.addEventListener("change", async () => {
    const file = importInput.files?.[0];
    if (!file || isImportingExcel) return;

    if (!file.name.toLowerCase().endsWith(".xlsx")) {
      showImportBanner("Please select an .xlsx spreadsheet file.", true);
      return;
    }

    isImportingExcel = true;
    if (openImportBtn) {
      openImportBtn.disabled = true;
      openImportBtn.textContent = "Importing...";
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/admin/guests/import", {
        method: "POST",
        body: formData,
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showImportBanner(data.error || "Excel import failed.", true);
        return;
      }

      const created = Array.isArray(data.created) ? data.created : [];
      const skipped = Number.isFinite(data.skipped) ? data.skipped : 0;

      if (created.length > 0 && tableBody) {
        tableBody.querySelector("tr.empty-row")?.remove();
        created.forEach((guest) => {
          const existingRows = tableBody.querySelectorAll("tr.guest-row").length;
          const nextSl = getPageOffset() + existingRows + 1;
          tableBody.appendChild(createGuestRow(guest, nextSl));
        });
        totalGuests += created.length;
        tableBody.dataset.totalGuests = String(totalGuests);
        applySearchFilter();
      }

      const summary = skipped > 0
        ? `Imported ${created.length} ${created.length === 1 ? "guest" : "guests"} (${skipped} skipped).`
        : `Imported ${created.length} ${created.length === 1 ? "guest" : "guests"}.`;
      showImportBanner(summary, false);
    } catch {
      showImportBanner("Network error while importing Excel file.", true);
    } finally {
      isImportingExcel = false;
      if (openImportBtn) {
        openImportBtn.disabled = false;
        openImportBtn.textContent = "Import Excel";
      }
    }
  });

  const dismissUninviteModal = () => {
    const shouldReopenGuest = reopenGuestModalOnCancel && activeRow && guestModal;
    reopenGuestModalOnCancel = false;
    uninviteModal?.close();
    if (shouldReopenGuest) {
      guestModal.showModal();
    }
  };

  // Open Add Guest modal
  if (openAddBtn && addModal) {
    openAddBtn.addEventListener("click", () => {
      addForm?.reset();
      if (addFamilyInvitedInput) addFamilyInvitedInput.checked = false;
      hideAlert(addAlert);
      addModal.showModal();
      addNameInput?.focus();
    });
  }

  closeAddBtn?.addEventListener("click", () => addModal?.close());
  cancelAddBtn?.addEventListener("click", () => addModal?.close());

  // Close dialogs on backdrop click
  [addModal, guestModal].forEach((dialog) => {
    dialog?.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });
  });

  uninviteModal?.addEventListener("click", (event) => {
    if (event.target === uninviteModal) dismissUninviteModal();
  });

  uninviteModal?.addEventListener("cancel", (event) => {
    event.preventDefault();
    dismissUninviteModal();
  });

  // Search filter
  searchInput?.addEventListener("input", applySearchFilter);

  // Table actions: Copy Link & View / Edit
  tableBody?.addEventListener("click", async (event) => {
    const target = event.target;
    if (!(target instanceof HTMLElement)) return;

    const copyBtn = target.closest(".copy-link-btn");
    if (copyBtn instanceof HTMLButtonElement) {
      const token = copyBtn.dataset.token || "";
      if (!token) return;
      try {
        await copyText(buildInviteUrl(token));
        const prev = copyBtn.textContent;
        copyBtn.textContent = "Copied";
        copyBtn.classList.add("is-copied");
        window.setTimeout(() => {
          copyBtn.textContent = prev || "Copy Link";
          copyBtn.classList.remove("is-copied");
        }, 1500);
      } catch {
        // Fallback ignored silently if clipboard is blocked
      }
      return;
    }

    const viewBtn = target.closest(".view-edit-btn");
    if (viewBtn instanceof HTMLButtonElement) {
      const row = viewBtn.closest("tr.guest-row");
      if (!row || !guestModal) return;
      populateGuestModalFromRow(row);
      guestModal.showModal();
    }
  });

  // View / Edit modal controls
  closeGuestBtn?.addEventListener("click", () => guestModal?.close());

  toggleEditBtn?.addEventListener("click", async () => {
    if (toggleEditBtn.dataset.mode === "view") {
      setGuestEditMode(true);
      return;
    }
    await saveGuestChanges();
  });

  cancelEditBtn?.addEventListener("click", () => {
    if (!activeRow || !snapshot) return;
    populateGuestModalFromRow(activeRow);
  });

  guestForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    await saveGuestChanges();
  });

  // Add Guest submit
  addForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = (addNameInput?.value || "").trim();
    const email = (addEmailInput?.value || "").trim();
    const phone = (addPhoneInput?.value || "").trim();
    const isFamilyInvited = Boolean(addFamilyInvitedInput?.checked);

    if (!name) {
      showAlert(addAlert, "Guest name is required.");
      addNameInput?.focus();
      return;
    }

    hideAlert(addAlert);

    try {
      const res = await fetch("/admin/guests", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          email: email || null,
          phone: phone || null,
          is_family_invited: isFamilyInvited,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showAlert(addAlert, data.error || "Could not create guest.");
        return;
      }

      const emptyRow = tableBody?.querySelector("tr.empty-row");
      emptyRow?.remove();

      const guest = data.guest || data;
      const existingRows = tableBody ? tableBody.querySelectorAll("tr.guest-row").length : 0;
      const nextSl = getPageOffset() + existingRows + 1;
      tableBody?.appendChild(createGuestRow(guest, nextSl));

      totalGuests += 1;
      if (tableBody) tableBody.dataset.totalGuests = String(totalGuests);

      applySearchFilter();
      addModal?.close();
    } catch {
      showAlert(addAlert, "Network error while creating guest.");
    }
  });

  // Uninvite confirmation modal
  openUninviteBtn?.addEventListener("click", () => {
    if (!activeRow || !uninviteModal) return;
    expectedUninviteName = activeRow.dataset.name || "";
    uninvitePidInput.value = activeRow.dataset.pid || "";
    uninviteTargetName.textContent = expectedUninviteName || "this guest";
    uninviteConfirmInput.value = "";
    confirmUninviteBtn.disabled = true;
    hideAlert(uninviteAlert);
    reopenGuestModalOnCancel = Boolean(guestModal?.open);

    guestModal?.close();
    uninviteModal.showModal();
    uninviteConfirmInput.focus();
  });

  uninviteConfirmInput?.addEventListener("input", () => {
    confirmUninviteBtn.disabled = uninviteConfirmInput.value !== expectedUninviteName;
  });

  closeUninviteBtn?.addEventListener("click", dismissUninviteModal);
  cancelUninviteBtn?.addEventListener("click", dismissUninviteModal);

  uninviteForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const confirmName = uninviteConfirmInput.value;
    if (confirmName !== expectedUninviteName) {
      showAlert(uninviteAlert, "Typed name must match the guest's exact name.");
      return;
    }

    const pid = uninvitePidInput.value.trim();
    hideAlert(uninviteAlert);

    try {
      const url = `/admin/guests/${encodeURIComponent(pid)}?confirm_name=${encodeURIComponent(confirmName)}`;
      const res = await fetch(url, { method: "DELETE" });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showAlert(uninviteAlert, data.error || "Could not uninvite guest.");
        return;
      }

      reopenGuestModalOnCancel = false;
      activeRow?.remove();
      activeRow = null;
      snapshot = null;
      expectedUninviteName = "";

      totalGuests = Math.max(0, totalGuests - 1);
      if (tableBody) tableBody.dataset.totalGuests = String(totalGuests);

      const remainingRows = tableBody ? tableBody.querySelectorAll("tr.guest-row").length : 0;
      const currentPage = getCurrentPage();

      if (remainingRows === 0 && currentPage > 1) {
        window.location.href = `/admin?page=${currentPage - 1}`;
        return;
      }

      if (remainingRows === 0 && tableBody) {
        const emptyTr = document.createElement("tr");
        emptyTr.className = "empty-row";
        emptyTr.innerHTML =
          '<td colspan="4">No guests invited yet. Use <strong>Add Guest</strong> to create the first invitation.</td>';
        tableBody.appendChild(emptyTr);
      }

      applySearchFilter();
      uninviteModal?.close();
    } catch {
      showAlert(uninviteAlert, "Network error while removing guest.");
    }
  });

  refreshSlAndCount();
})();
