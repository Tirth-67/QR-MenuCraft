/* Chef Basil — Personalized AI Assistant Client Controller */
document.addEventListener("DOMContentLoaded", () => {
  const widget = document.getElementById("chefBasilWidget");
  if (!widget) return;

  const endpoint = widget.dataset.endpoint;
  const page = widget.dataset.page || "landing";
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

  const toggleBtn = document.getElementById("basilToggleBtn");
  const closeBtn = document.getElementById("basilCloseBtn");
  const panel = document.getElementById("basilPanel");
  const messagesEl = document.getElementById("basilMessages");
  const form = document.getElementById("basilForm");
  const input = document.getElementById("basilInput");
  const stepNav = document.getElementById("basilStepNav");
  const prevStepBtn = document.getElementById("basilPrevStepBtn");
  const nextStepBtn = document.getElementById("basilNextStepBtn");
  const stepCounter = document.getElementById("basilStepCounter");

  let activeStep = null;

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  function openPanel() {
    if (!panel) return;
    panel.hidden = false;
    panel.classList.add("open");
    if (toggleBtn) toggleBtn.setAttribute("aria-expanded", "true");
    if (input) input.focus();
  }

  function closePanel() {
    if (!panel) return;
    panel.hidden = true;
    panel.classList.remove("open");
    if (toggleBtn) toggleBtn.setAttribute("aria-expanded", "false");
  }

  function appendUserBubble(text) {
    const div = document.createElement("div");
    div.className = "basil-msg basil-msg-user";
    div.textContent = text;
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function appendBotResponse(data) {
    const div = document.createElement("div");
    div.className = "basil-msg basil-msg-bot";

    const formattedReply = escapeHtml(data.reply || "").replace(/\n/g, "<br>");
    let html = "";
    if (data.title) {
      html += `<div class="basil-msg-title">${escapeHtml(data.title)}</div>`;
    }
    html += `<p>${formattedReply}</p>`;

    if (data.action && data.action.url && data.action.label) {
      html += `<div style="margin-top:10px;"><a href="${escapeHtml(data.action.url)}" class="btn btn-primary btn-sm">${escapeHtml(data.action.label)}</a></div>`;
    }

    if (Array.isArray(data.suggestions) && data.suggestions.length > 0) {
      html += `<div class="basil-suggestions">` +
        data.suggestions
          .map(
            (s) =>
              `<button type="button" class="basil-chip" data-basil-query="${escapeHtml(s)}">${escapeHtml(s)}</button>`
          )
          .join("") +
        `</div>`;
    }

    div.innerHTML = html;
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;

    // Update 5-step walkthrough footer controls
    if (typeof data.step === "number" && typeof data.total_steps === "number") {
      activeStep = data.step;
      if (stepNav) stepNav.hidden = false;
      if (stepCounter) stepCounter.textContent = `Step ${data.step} of ${data.total_steps}`;
      if (prevStepBtn) prevStepBtn.disabled = data.step <= 1;
      if (nextStepBtn) nextStepBtn.disabled = data.step >= data.total_steps;
    } else {
      activeStep = null;
      if (stepNav) stepNav.hidden = true;
    }
  }

  async function askBasil(payload, userEchoText = null) {
    openPanel();
    if (userEchoText) {
      appendUserBubble(userEchoText);
    }

    try {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({ ...payload, page }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || "Unable to reach Chef Basil.");
      }
      appendBotResponse(data);
    } catch (err) {
      appendBotResponse({
        title: "Chef Basil",
        reply: err.message || "Please refresh the page and try again.",
      });
    }
  }

  if (toggleBtn) {
    toggleBtn.addEventListener("click", () => {
      if (panel && !panel.hidden) {
        closePanel();
      } else {
        openPanel();
      }
    });
  }

  if (closeBtn) {
    closeBtn.addEventListener("click", closePanel);
  }

  // Event delegation for quick chips inside or outside the widget (e.g. landing page buttons)
  document.addEventListener("click", (event) => {
    const stepTrigger = event.target.closest("[data-basil-step]");
    if (stepTrigger) {
      const stepNum = Number(stepTrigger.dataset.basilStep) || 1;
      askBasil({ step: stepNum }, `Show Step ${stepNum}`);
      return;
    }

    const queryTrigger = event.target.closest("[data-basil-query]");
    if (queryTrigger) {
      const q = queryTrigger.dataset.basilQuery || "";
      if (q) {
        askBasil({ message: q }, q);
      }
    }
  });

  if (prevStepBtn) {
    prevStepBtn.addEventListener("click", () => {
      if (activeStep && activeStep > 1) {
        askBasil({ step: activeStep - 1 });
      }
    });
  }

  if (nextStepBtn) {
    nextStepBtn.addEventListener("click", () => {
      if (activeStep && activeStep < 5) {
        askBasil({ step: activeStep + 1 });
      }
    });
  }

  if (form && input) {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      input.value = "";
      askBasil({ message: text }, text);
    });
  }
});

