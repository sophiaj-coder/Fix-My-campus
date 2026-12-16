/*
 * upvote.js
 * ---------
 * Handles the "toggle upvote" button on issue cards and the issue
 * detail page using the Fetch API, so the count updates instantly
 * without a full page reload.
 */

document.addEventListener("click", async (event) => {
  const btn = event.target.closest(".upvote-btn");
  if (!btn) return;

  const issueId = btn.dataset.issueId;
  if (!issueId) return;

  // Prevent double-clicks while a request is in flight.
  if (btn.dataset.loading === "true") return;
  btn.dataset.loading = "true";
  btn.disabled = true;

  try {
    const response = await fetch(`/upvote/${issueId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });

    if (response.status === 401 || response.redirected) {
      window.location.href = "/login";
      return;
    }

    if (!response.ok) {
      console.error("Upvote failed:", response.status);
      return;
    }

    const data = await response.json();

    // Update every button on the page pointing at this same issue
    // (the issue can appear both in a card list and, in principle,
    // more than once on the same page).
    document.querySelectorAll(`.upvote-btn[data-issue-id="${issueId}"]`).forEach((el) => {
      const countEl = el.querySelector(".upvote-count");
      if (countEl) countEl.textContent = data.upvote_count;

      if (data.user_has_upvoted) {
        el.classList.add("bg-brand-600", "text-white", "border-brand-600");
        el.classList.remove("bg-white", "text-slate-600", "border-slate-300");
      } else {
        el.classList.remove("bg-brand-600", "text-white", "border-brand-600");
        el.classList.add("bg-white", "text-slate-600", "border-slate-300");
      }
    });
  } catch (err) {
    console.error("Error toggling upvote:", err);
  } finally {
    btn.dataset.loading = "false";
    btn.disabled = false;
  }
});
