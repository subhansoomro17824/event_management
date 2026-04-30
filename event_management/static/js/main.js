/* ═══════════════════════════════════════════════════════
   EventHub — Main JavaScript
   ═══════════════════════════════════════════════════════ */

// ── Auto-dismiss flash alerts after 5 s ──────────────────
document.addEventListener("DOMContentLoaded", () => {
  const alerts = document.querySelectorAll("#flash-container .alert");
  alerts.forEach(el => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(el);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // ── Password show/hide toggle ──────────────────────────
  document.querySelectorAll(".toggle-pw").forEach(btn => {
    btn.addEventListener("click", () => {
      const targetId = btn.dataset.target;
      const input = document.getElementById(targetId);
      if (!input) return;
      const isText = input.type === "text";
      input.type = isText ? "password" : "text";
      btn.querySelector("i").className = isText ? "bi bi-eye" : "bi bi-eye-slash";
    });
  });

  // ── Confirm delete forms ───────────────────────────────
  // (already handled inline via onsubmit, but keep as fallback)

  // ── Smooth scroll for anchor links ────────────────────
  document.querySelectorAll('a[href^="#"]').forEach(a => {
    a.addEventListener("click", e => {
      const target = document.querySelector(a.getAttribute("href"));
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: "smooth" });
      }
    });
  });

  // ── Date input: prevent past dates on event creation form ──
  const dateInput = document.querySelector('input[type="date"][name="date"]');
  if (dateInput && !dateInput.value) {
    const today = new Date().toISOString().split("T")[0];
    dateInput.setAttribute("min", today);
  }

  // ── Today string for template comparisons ─────────────
  window._today = new Date().toISOString().split("T")[0];
});
