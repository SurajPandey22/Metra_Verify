/**
 * MetraVerify Frontend Interaction Layer (Vanilla JS)
 * Handles sidebar drawer, dropdowns, modals, toasts, file previews,
 * multi-step forms, dynamic measurement tables, QR scanning, and Chart.js.
 */

(function () {
  "use strict";

  // 1. Toast Notification System
  const Toast = {
    container: null,
    init() {
      this.container = document.getElementById("mv-toast-container");
      // Auto-dismiss server-rendered Django message alerts after 6s
      document.querySelectorAll("[data-auto-dismiss]").forEach((el) => {
        setTimeout(() => {
          el.classList.add("opacity-0", "translate-y-1");
          setTimeout(() => el.remove(), 250);
        }, 6000);
      });
    },
    show(message, type = "info") {
      if (!this.container) return;
      const palette = {
        success: "border-emerald-200 bg-emerald-50 text-emerald-900",
        error: "border-rose-200 bg-rose-50 text-rose-900",
        warning: "border-amber-200 bg-amber-50 text-amber-900",
        info: "border-blue-200 bg-blue-50 text-blue-900",
      };
      const el = document.createElement("div");
      el.className = `pointer-events-auto flex items-center justify-between gap-3 rounded-xl border px-4 py-3 text-sm font-medium shadow-lg transition-all duration-200 ${
        palette[type] || palette.info
      }`;
      el.setAttribute("role", "status");
      el.innerHTML = `<span>${escapeHtml(message)}</span><button type="button" class="ml-2 opacity-60 hover:opacity-100" aria-label="Dismiss">&times;</button>`;
      el.querySelector("button").addEventListener("click", () => el.remove());
      this.container.appendChild(el);
      setTimeout(() => {
        el.classList.add("opacity-0", "translate-y-1");
        setTimeout(() => el.remove(), 250);
      }, 5000);
    },
  };
  window.MetraToast = Toast;

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  // 2. Mobile Sidebar Drawer
  function initSidebar() {
    const sidebar = document.getElementById("mv-sidebar");
    const backdrop = document.getElementById("mv-sidebar-backdrop");
    const openBtns = document.querySelectorAll("[data-sidebar-toggle]");
    const closeBtns = document.querySelectorAll("[data-sidebar-close]");

    if (!sidebar) return;

    function openSidebar() {
      sidebar.classList.remove("-translate-x-full");
      if (backdrop) backdrop.classList.remove("hidden");
      document.body.classList.add("overflow-hidden", "lg:overflow-auto");
    }

    function closeSidebar() {
      sidebar.classList.add("-translate-x-full");
      if (backdrop) backdrop.classList.add("hidden");
      document.body.classList.remove("overflow-hidden", "lg:overflow-auto");
    }

    openBtns.forEach((btn) => btn.addEventListener("click", openSidebar));
    closeBtns.forEach((btn) => btn.addEventListener("click", closeSidebar));
    if (backdrop) backdrop.addEventListener("click", closeSidebar);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeSidebar();
    });
  }

  // 3. Dropdown Menus (Profile, Notifications, Table Row Actions)
  function initDropdowns() {
    document.addEventListener("click", (e) => {
      const trigger = e.target.closest("[data-dropdown-toggle]");
      if (trigger) {
        e.stopPropagation();
        const targetId = trigger.getAttribute("data-dropdown-toggle");
        const menu = document.getElementById(targetId);
        if (!menu) return;
        const isHidden = menu.classList.contains("hidden");
        // Close all other open dropdowns
        document.querySelectorAll("[data-dropdown-menu]").forEach((m) => m.classList.add("hidden"));
        if (isHidden) {
          menu.classList.remove("hidden");
          trigger.setAttribute("aria-expanded", "true");
        } else {
          trigger.setAttribute("aria-expanded", "false");
        }
        return;
      }

      if (!e.target.closest("[data-dropdown-menu]")) {
        document.querySelectorAll("[data-dropdown-menu]").forEach((m) => m.classList.add("hidden"));
        document
          .querySelectorAll("[data-dropdown-toggle]")
          .forEach((t) => t.setAttribute("aria-expanded", "false"));
      }
    });
  }

  // 4. Modal Dialogs & Confirmation Dialogs
  function initModals() {
    document.addEventListener("click", (e) => {
      const opener = e.target.closest("[data-modal-open]");
      if (opener) {
        const modalId = opener.getAttribute("data-modal-open");
        const modal = document.getElementById(modalId);
        if (modal) {
          // Optional dynamic payload population for revoke / action modals
          const actionUrl = opener.getAttribute("data-modal-action");
          const modalLabel = opener.getAttribute("data-modal-label");
          if (actionUrl) {
            const form = modal.querySelector("form[data-dynamic-action]");
            if (form) form.setAttribute("action", actionUrl);
          }
          if (modalLabel) {
            const labelEl = modal.querySelector("[data-modal-target-label]");
            if (labelEl) labelEl.textContent = modalLabel;
          }
          modal.classList.remove("hidden");
          modal.classList.add("flex");
        }
      }

      const closer = e.target.closest("[data-modal-close]");
      if (closer) {
        const modal = closer.closest("[data-modal]");
        if (modal) {
          modal.classList.add("hidden");
          modal.classList.remove("flex");
        }
      }
    });

    // Reusable confirmation modal for forms/buttons with [data-confirm]
    const confirmModal = document.getElementById("mv-confirm-modal");
    const confirmMsg = document.getElementById("mv-confirm-message");
    const confirmProceed = document.getElementById("mv-confirm-proceed");
    let pendingForm = null;

    document.addEventListener("submit", (e) => {
      const form = e.target;
      const msg = form.getAttribute("data-confirm");
      if (msg && form.dataset.confirmed !== "true") {
        e.preventDefault();
        if (confirmModal && confirmMsg && confirmProceed) {
          pendingForm = form;
          confirmMsg.textContent = msg;
          confirmModal.classList.remove("hidden");
          confirmModal.classList.add("flex");
        } else if (window.confirm(msg)) {
          form.dataset.confirmed = "true";
          form.submit();
        }
      }
    });

    if (confirmProceed && confirmModal) {
      confirmProceed.addEventListener("click", () => {
        if (pendingForm) {
          pendingForm.dataset.confirmed = "true";
          pendingForm.submit();
          pendingForm = null;
        }
        confirmModal.classList.add("hidden");
        confirmModal.classList.remove("flex");
      });
    }
  }

  // 5. File Upload Previews (Inspector Photos)
  function initFilePreviews() {
    document.querySelectorAll("[data-photo-input]").forEach((input) => {
      const targetId = input.getAttribute("data-preview-target");
      const previewBox = document.getElementById(targetId);
      if (!previewBox) return;

      input.addEventListener("change", () => {
        previewBox.innerHTML = "";
        const files = Array.from(input.files || []);
        if (!files.length) return;

        files.forEach((file) => {
          const card = document.createElement("div");
          card.className = "overflow-hidden rounded-xl border border-slate-200 bg-slate-50 p-2";
          if (file.type.startsWith("image/")) {
            const reader = new FileReader();
            reader.onload = (evt) => {
              card.innerHTML = `
                <img src="${evt.target.result}" alt="${escapeHtml(file.name)}" class="h-24 w-full rounded-lg object-cover" />
                <p class="mt-1.5 truncate text-xs font-medium text-slate-700">${escapeHtml(file.name)}</p>
                <p class="text-[11px] text-slate-500">${(file.size / 1024).toFixed(1)} KB</p>
              `;
            };
            reader.readAsDataURL(file);
          } else {
            card.innerHTML = `
              <div class="flex h-24 items-center justify-center rounded-lg bg-slate-200 text-xs font-semibold text-slate-600">FILE</div>
              <p class="mt-1.5 truncate text-xs font-medium text-slate-700">${escapeHtml(file.name)}</p>
            `;
          }
          previewBox.appendChild(card);
        });
      });
    });
  }

  // 6. Dynamic Multi-Step Form Wizard (New Application)
  function initFormWizards() {
    document.querySelectorAll("[data-wizard]").forEach((wizard) => {
      const steps = Array.from(wizard.querySelectorAll("[data-wizard-step]"));
      const indicators = Array.from(wizard.querySelectorAll("[data-step-indicator]"));
      let current = 0;

      function renderStep() {
        steps.forEach((step, idx) => {
          step.classList.toggle("hidden", idx !== current);
        });
        indicators.forEach((ind, idx) => {
          const badge = ind.querySelector("[data-step-badge]");
          if (idx < current) {
            ind.classList.add("text-teal-700");
            if (badge) badge.className = "flex h-7 w-7 items-center justify-center rounded-full bg-teal-600 text-xs font-bold text-white";
          } else if (idx === current) {
            ind.classList.add("text-slate-900");
            if (badge) badge.className = "flex h-7 w-7 items-center justify-center rounded-full bg-[#172554] text-xs font-bold text-white";
          } else {
            ind.classList.remove("text-slate-900", "text-teal-700");
            if (badge) badge.className = "flex h-7 w-7 items-center justify-center rounded-full bg-slate-200 text-xs font-bold text-slate-600";
          }
        });

        // Populate review summary if present
        const reviewBox = wizard.querySelector("[data-wizard-review]");
        if (reviewBox && current === steps.length - 1) {
          const instSelect = wizard.querySelector("[name='instrument']");
          const typeSelect = wizard.querySelector("[name='application_type']");
          const dateInput = wizard.querySelector("[name='preferred_date']");
          const contactInput = wizard.querySelector("[name='facility_contact']");
          const notesInput = wizard.querySelector("[name='notes']");
          reviewBox.innerHTML = `
            <dl class="grid grid-cols-1 gap-3 sm:grid-cols-2 text-sm">
              <div><dt class="text-slate-500">Instrument</dt><dd class="font-semibold text-slate-900">${escapeHtml(instSelect?.selectedOptions[0]?.text || "—")}</dd></div>
              <div><dt class="text-slate-500">Application Type</dt><dd class="font-semibold text-slate-900">${escapeHtml(typeSelect?.selectedOptions[0]?.text || "—")}</dd></div>
              <div><dt class="text-slate-500">Preferred Date</dt><dd class="font-semibold text-slate-900">${escapeHtml(dateInput?.value || "Flexible")}</dd></div>
              <div><dt class="text-slate-500">Site Contact</dt><dd class="font-semibold text-slate-900">${escapeHtml(contactInput?.value || "Account Default")}</dd></div>
              <div class="sm:col-span-2"><dt class="text-slate-500">Notes</dt><dd class="font-medium text-slate-700">${escapeHtml(notesInput?.value || "No additional notes provided.")}</dd></div>
            </dl>
          `;
        }
      }

      wizard.querySelectorAll("[data-wizard-next]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const activeFields = steps[current].querySelectorAll("input, select, textarea");
          for (const field of activeFields) {
            if (!field.checkValidity()) {
              field.reportValidity();
              return;
            }
          }
          if (current < steps.length - 1) {
            current += 1;
            renderStep();
          }
        });
      });

      wizard.querySelectorAll("[data-wizard-prev]").forEach((btn) => {
        btn.addEventListener("click", () => {
          if (current > 0) {
            current -= 1;
            renderStep();
          }
        });
      });

      renderStep();
    });
  }

  // 7. Dynamic Measurement Table (Inspector Form)
  function initMeasurementTable() {
    const tbody = document.getElementById("mv-measurement-rows");
    const addBtn = document.getElementById("mv-add-measurement");
    if (!tbody || !addBtn) return;

    function recalcRow(row) {
      const std = parseFloat(row.querySelector("[data-std]")?.value);
      const meas = parseFloat(row.querySelector("[data-meas]")?.value);
      const tol = parseFloat(row.querySelector("[data-tol]")?.value);
      const devCell = row.querySelector("[data-dev-output]");
      const statusCell = row.querySelector("[data-status-output]");
      if (!devCell || !statusCell) return;

      if (Number.isNaN(std) || Number.isNaN(meas)) {
        devCell.textContent = "—";
        statusCell.innerHTML = `<span class="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">Pending</span>`;
        return;
      }
      const dev = Math.abs(meas - std);
      devCell.textContent = dev.toFixed(4);
      const passed = Number.isNaN(tol) ? true : dev <= Math.abs(tol);
      statusCell.innerHTML = passed
        ? `<span class="inline-flex rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-600/20">PASS</span>`
        : `<span class="inline-flex rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-semibold text-rose-700 ring-1 ring-rose-600/20">FAIL</span>`;
    }

    tbody.addEventListener("input", (e) => {
      const row = e.target.closest("tr");
      if (row) recalcRow(row);
    });

    tbody.addEventListener("click", (e) => {
      const removeBtn = e.target.closest("[data-remove-row]");
      if (removeBtn) {
        const rows = tbody.querySelectorAll("tr");
        if (rows.length > 1) {
          removeBtn.closest("tr").remove();
        } else {
          Toast.show("At least one measurement test point is required.", "warning");
        }
      }
    });

    addBtn.addEventListener("click", () => {
      const count = tbody.querySelectorAll("tr").length + 1;
      const tr = document.createElement("tr");
      tr.className = "border-b border-slate-100";
      tr.innerHTML = `
        <td class="px-3 py-2"><input type="text" name="test_point_label[]" value="Test Point ${count}" required class="mv-input py-1.5 text-xs" placeholder="e.g. 100 kg Load" /></td>
        <td class="px-3 py-2"><input type="number" step="0.0001" name="standard_value[]" data-std required class="mv-input py-1.5 text-xs" placeholder="100.00" /></td>
        <td class="px-3 py-2"><input type="number" step="0.0001" name="measured_value[]" data-meas required class="mv-input py-1.5 text-xs" placeholder="100.02" /></td>
        <td class="px-3 py-2"><input type="text" name="unit[]" value="kg" class="mv-input py-1.5 text-xs w-20" /></td>
        <td class="px-3 py-2"><input type="number" step="0.0001" name="tolerance[]" value="0.0500" data-tol class="mv-input py-1.5 text-xs" /></td>
        <td class="px-3 py-2 font-mono text-xs text-slate-700" data-dev-output>—</td>
        <td class="px-3 py-2" data-status-output><span class="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">Pending</span></td>
        <td class="px-3 py-2 text-right"><button type="button" data-remove-row class="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600" title="Remove row">&times;</button></td>
      `;
      tbody.appendChild(tr);
    });

    tbody.querySelectorAll("tr").forEach(recalcRow);
  }

  // 8. Browser Camera QR Scanner (Certificate Verification Page)
  function initQrScanner() {
    const startBtn = document.getElementById("mv-qr-start");
    const stopBtn = document.getElementById("mv-qr-stop");
    const video = document.getElementById("mv-qr-video");
    const statusText = document.getElementById("mv-qr-status");
    const searchInput = document.getElementById("mv-verify-input");
    const verifyForm = document.getElementById("mv-verify-form");

    if (!startBtn || !video) return;

    let stream = null;
    let rafId = null;

    function stopScanner() {
      if (rafId) cancelAnimationFrame(rafId);
      if (stream) {
        stream.getTracks().forEach((t) => t.stop());
        stream = null;
      }
      video.classList.add("hidden");
      if (stopBtn) stopBtn.classList.add("hidden");
      startBtn.classList.remove("hidden");
    }

    if (stopBtn) stopBtn.addEventListener("click", stopScanner);

    startBtn.addEventListener("click", async () => {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        if (statusText) {
          statusText.textContent = "Camera access is unavailable in this browser context. Enter the certificate ID manually above.";
        }
        return;
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "environment" },
        });
        video.srcObject = stream;
        await video.play();
        video.classList.remove("hidden");
        startBtn.classList.add("hidden");
        if (stopBtn) stopBtn.classList.remove("hidden");

        if ("BarcodeDetector" in window) {
          const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
          if (statusText) statusText.textContent = "Point your camera at a MetraVerify certificate QR code...";
          const scan = async () => {
            if (!stream) return;
            try {
              const codes = await detector.detect(video);
              if (codes.length > 0 && codes[0].rawValue) {
                const raw = codes[0].rawValue.trim();
                stopScanner();
                const match = raw.match(/MV-\d{4}-\d+/i);
                const code = match ? match[0].toUpperCase() : raw;
                if (searchInput && verifyForm) {
                  searchInput.value = code;
                  verifyForm.submit();
                }
                return;
              }
            } catch (_) {
              // Continue scanning frames
            }
            rafId = requestAnimationFrame(scan);
          };
          rafId = requestAnimationFrame(scan);
        } else if (statusText) {
          statusText.textContent = "Camera active. Automatic QR decoding requires Chromium BarcodeDetector; you can also type the MV-YYYY-XXXXXX ID above.";
        }
      } catch (err) {
        if (statusText) {
          statusText.textContent = "Camera permission denied or no camera device detected. Please enter the certificate ID manually.";
        }
        Toast.show("Could not access camera for QR scanning.", "warning");
      }
    });
  }

  // 9. Chart.js Initialization from Real Django JSON Payloads
  function initCharts() {
    if (typeof window.Chart === "undefined") return;

    const monthlyCanvas = document.getElementById("monthlyApplicationsChart");
    const monthlyJson = document.getElementById("monthly-chart-data");
    if (monthlyCanvas && monthlyJson) {
      const payload = JSON.parse(monthlyJson.textContent);
      new window.Chart(monthlyCanvas, {
        type: "bar",
        data: {
          labels: payload.labels.length ? payload.labels : ["No Data"],
          datasets: [
            {
              label: "Applications Submitted",
              data: payload.data.length ? payload.data : [0],
              backgroundColor: "#2563EB",
              borderRadius: 8,
              maxBarThickness: 36,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
          },
          scales: {
            y: {
              beginAtZero: true,
              ticks: { precision: 0, color: "#64748B" },
              grid: { color: "#E2E8F0" },
            },
            x: {
              ticks: { color: "#64748B" },
              grid: { display: false },
            },
          },
        },
      });
    }

    const statusCanvas = document.getElementById("applicationStatusChart");
    const statusJson = document.getElementById("status-chart-data");
    if (statusCanvas && statusJson) {
      const payload = JSON.parse(statusJson.textContent);
      new window.Chart(statusCanvas, {
        type: "doughnut",
        data: {
          labels: payload.labels,
          datasets: [
            {
              data: payload.data,
              backgroundColor: ["#F59E0B", "#3B82F6", "#0D9488", "#6366F1", "#10B981", "#EF4444"],
              borderWidth: 0,
              hoverOffset: 4,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "66%",
          plugins: {
            legend: {
              position: "bottom",
              labels: { boxWidth: 10, padding: 14, color: "#475569", font: { size: 12 } },
            },
          },
        },
      });
    }

    const categoryCanvas = document.getElementById("categoryComparisonChart");
    const categoryJson = document.getElementById("category-chart-data");
    if (categoryCanvas && categoryJson) {
      const payload = JSON.parse(categoryJson.textContent);
      new window.Chart(categoryCanvas, {
        type: "bar",
        data: {
          labels: payload.labels,
          datasets: [
            {
              label: "Registered Instruments",
              data: payload.instruments,
              backgroundColor: "#172554",
              borderRadius: 6,
            },
            {
              label: "Issued Certificates",
              data: payload.certificates,
              backgroundColor: "#0D9488",
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { beginAtZero: true, ticks: { precision: 0, color: "#64748B" } },
            x: { ticks: { color: "#64748B" }, grid: { display: false } },
          },
        },
      });
    }
  }

  // 10. Password Visibility Toggle
  function initPasswordToggles() {
    document.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-password-toggle]");
      if (!btn) return;
      const targetId = btn.getAttribute("data-password-toggle");
      const input = document.getElementById(targetId);
      if (!input) return;
      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      btn.setAttribute("aria-label", showing ? "Show password" : "Hide password");
      btn.setAttribute("aria-pressed", String(!showing));
    });
  }

  // Boot everything on DOMContentLoaded
  document.addEventListener("DOMContentLoaded", () => {
    Toast.init();
    initSidebar();
    initDropdowns();
    initModals();
    initFilePreviews();
    initFormWizards();
    initMeasurementTable();
    initQrScanner();
    initCharts();
    initPasswordToggles();

    if (typeof window.lucide !== "undefined") {
      window.lucide.createIcons();
    }
  });
})();
