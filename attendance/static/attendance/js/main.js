/**
 * main.js
 * Shared utilities used across all pages.
 */

// ── CSRF token helper (required for Django AJAX POST) ─────────────────────
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    for (const cookie of document.cookie.split(';')) {
      const c = cookie.trim();
      if (c.startsWith(name + '=')) {
        cookieValue = decodeURIComponent(c.slice(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

// ── Show a status message inside a given element ─────────────────────────
function showStatus(elementId, message, type = 'success') {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.className = `status-box ${type}`;
  el.textContent = message;
  el.classList.remove('hidden');
  // Auto-hide info messages after 4 seconds
  if (type === 'success') {
    setTimeout(() => el.classList.add('hidden'), 4000);
  }
}

// ── Sidebar close on outside click (mobile) ────────────────────────────────
document.addEventListener('click', (e) => {
  const sidebar = document.getElementById('sidebar');
  const toggle  = document.querySelector('.menu-toggle');
  if (
    sidebar &&
    sidebar.classList.contains('open') &&
    !sidebar.contains(e.target) &&
    toggle &&
    !toggle.contains(e.target)
  ) {
    sidebar.classList.remove('open');
  }
});
