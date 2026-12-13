/* Customer Digital Menu: Search, Category Filters, Cart & WhatsApp Checkout */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("customerMenuApp");
  if (!root) return;

  const slug = root.dataset.slug;
  const currency = root.dataset.currency || "₹";
  const isRestaurantOpen = root.dataset.isOpen === "1";
  const orderEndpoint = root.dataset.orderEndpoint;
  const storageKey = `menucraft_cart_${slug}`;
  let csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

  // Build catalog lookup from rendered dish cards (avoiding duplicate entries across Featured + Category)
  const catalog = new Map();
  document.querySelectorAll(".dish-card").forEach((card) => {
    const id = Number(card.dataset.itemId);
    if (!catalog.has(id)) {
      catalog.set(id, {
        id,
        name: card.dataset.itemName || "",
        price: parseFloat(card.dataset.itemPrice || "0"),
        desc: card.dataset.itemDesc || "",
        diet: card.dataset.itemDiet || "veg",
        available: card.dataset.itemAvailable === "1",
        image: card.dataset.itemImage || "",
      });
    }
  });

  // Cart state: { [itemId]: quantity }
  let cart = {};
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || "{}");
    if (saved && typeof saved === "object") {
      Object.entries(saved).forEach(([k, v]) => {
        const id = Number(k);
        const qty = Number(v);
        const item = catalog.get(id);
        if (item && item.available && qty > 0) {
          cart[id] = Math.min(50, Math.floor(qty));
        }
      });
    }
  } catch {
    cart = {};
  }

  function saveCart() {
    try {
      localStorage.setItem(storageKey, JSON.stringify(cart));
    } catch {
      // Ignore storage quota errors
    }
  }

  function formatMoney(amount) {
    return `${currency}${amount.toFixed(2)}`;
  }

  function getCartMetrics() {
    let count = 0;
    let total = 0;
    const items = [];
    Object.entries(cart).forEach(([rawId, qty]) => {
      const item = catalog.get(Number(rawId));
      if (!item || qty <= 0) return;
      count += qty;
      const lineTotal = item.price * qty;
      total += lineTotal;
      items.push({ ...item, quantity: qty, lineTotal });
    });
    return { count, total, items };
  }

  function updateQuantity(itemId, delta) {
    if (!isRestaurantOpen) return;
    const item = catalog.get(itemId);
    if (!item || !item.available) return;

    const current = cart[itemId] || 0;
    const next = Math.min(50, current + delta);
    if (next <= 0) {
      delete cart[itemId];
    } else {
      cart[itemId] = next;
    }
    saveCart();
    syncAllUI();
  }

  function removeItem(itemId) {
    delete cart[itemId];
    saveCart();
    syncAllUI();
  }

  function syncCardButtons() {
    document.querySelectorAll(".dish-card").forEach((card) => {
      const id = Number(card.dataset.itemId);
      const item = catalog.get(id);
      const slot = card.querySelector(".dish-action-slot");
      if (!slot || !item || !item.available || !isRestaurantOpen) return;

      const qty = cart[id] || 0;
      if (qty > 0) {
        slot.innerHTML = `
          <div class="qty-stepper" aria-label="Quantity selector">
            <button type="button" data-step="-1" data-id="${id}" aria-label="Decrease quantity">&minus;</button>
            <span>${qty}</span>
            <button type="button" data-step="1" data-id="${id}" aria-label="Increase quantity">+</button>
          </div>
        `;
      } else {
        slot.innerHTML = `<button type="button" class="add-btn" data-add-id="${id}">+ Add</button>`;
      }
    });
  }

  function syncCartBarAndDrawer() {
    const { count, total, items } = getCartMetrics();
    const bar = document.getElementById("floatingCartBar");
    const countEl = document.getElementById("cartBarCount");
    const totalEl = document.getElementById("cartBarTotal");

    if (bar && countEl && totalEl) {
      if (count > 0) {
        bar.classList.add("visible");
        countEl.textContent = `${count} ${count === 1 ? "item" : "items"} in cart`;
        totalEl.textContent = formatMoney(total);
      } else {
        bar.classList.remove("visible");
      }
    }

    const itemsContainer = document.getElementById("cartItemsContainer");
    const subtotalEl = document.getElementById("cartSubtotalVal");
    const grandTotalEl = document.getElementById("cartTotalVal");
    const checkoutForm = document.getElementById("checkoutForm");
    const totalsBox = document.getElementById("cartTotalsBox");

    if (!itemsContainer) return;

    if (items.length === 0) {
      itemsContainer.innerHTML = `
        <div style="text-align:center; padding:28px 10px; color:var(--text-muted);">
          Your cart is empty. Add dishes from the menu to place an order.
        </div>
      `;
      if (checkoutForm) checkoutForm.style.display = "none";
      if (totalsBox) totalsBox.style.display = "none";
      return;
    }

    if (checkoutForm) checkoutForm.style.display = "block";
    if (totalsBox) totalsBox.style.display = "block";

    itemsContainer.innerHTML = items
      .map(
        (item) => `
      <div class="cart-item-row">
        <div style="min-width:0; flex:1;">
          <div class="cart-item-name">${escapeHtml(item.name)}</div>
          <div class="cart-item-sub">${formatMoney(item.price)} &times; ${item.quantity} = <strong>${formatMoney(item.lineTotal)}</strong></div>
        </div>
        <div style="display:flex; align-items:center; gap:8px;">
          <div class="cart-mini-stepper">
            <button type="button" data-cart-step="-1" data-id="${item.id}" aria-label="Decrease">&minus;</button>
            <span>${item.quantity}</span>
            <button type="button" data-cart-step="1" data-id="${item.id}" aria-label="Increase">+</button>
          </div>
          <button type="button" class="btn btn-ghost btn-sm" data-cart-remove="${item.id}" aria-label="Remove item">&times;</button>
        </div>
      </div>
    `
      )
      .join("");

    if (subtotalEl) subtotalEl.textContent = formatMoney(total);
    if (grandTotalEl) grandTotalEl.textContent = formatMoney(total);
  }

  function syncAllUI() {
    syncCardButtons();
    syncCartBarAndDrawer();
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  // Event delegation for + Add and quantity steppers inside menu cards
  document.addEventListener("click", (event) => {
    const addBtn = event.target.closest("[data-add-id]");
    if (addBtn) {
      updateQuantity(Number(addBtn.dataset.addId), 1);
      return;
    }

    const stepBtn = event.target.closest("[data-step]");
    if (stepBtn) {
      updateQuantity(Number(stepBtn.dataset.id), Number(stepBtn.dataset.step));
      return;
    }

    const cartStepBtn = event.target.closest("[data-cart-step]");
    if (cartStepBtn) {
      updateQuantity(Number(cartStepBtn.dataset.id), Number(cartStepBtn.dataset.cartStep));
      return;
    }

    const removeBtn = event.target.closest("[data-cart-remove]");
    if (removeBtn) {
      removeItem(Number(removeBtn.dataset.cartRemove));
      return;
    }

    // Dish detail modal on clicking dish title or image
    const triggerDetail = event.target.closest(".dish-name, .dish-thumb");
    if (triggerDetail) {
      const card = triggerDetail.closest(".dish-card");
      if (card) openDishDetail(Number(card.dataset.itemId));
    }
  });

  // Dish Detail Modal
  const detailModal = document.getElementById("dishDetailModal");
  const detailTitle = document.getElementById("detailModalTitle");
  const detailBody = document.getElementById("detailModalBody");
  const closeDetailBtn = document.getElementById("closeDetailModalBtn");

  function openDishDetail(itemId) {
    const item = catalog.get(itemId);
    if (!item || !detailModal || !detailTitle || !detailBody) return;
    detailTitle.textContent = item.name;
    const imgHtml = item.image
      ? `<img src="${escapeHtml(item.image)}" alt="${escapeHtml(item.name)}" style="width:100%; height:210px; object-fit:cover; border-radius:14px; margin-bottom:14px;">`
      : "";
    detailBody.innerHTML = `
      ${imgHtml}
      <div style="display:flex; align-items:center; gap:10px; margin-bottom:10px;">
        <span class="diet-dot diet-${item.diet}"></span>
        <span style="font-size:0.86rem; font-weight:600;">${item.diet === "veg" ? "Vegetarian" : "Non-Vegetarian"}</span>
        <span style="margin-left:auto; font-weight:700; color:var(--accent); font-size:1.1rem;">${formatMoney(item.price)}</span>
      </div>
      <p style="color:var(--text-secondary); margin:0 0 18px;">${escapeHtml(item.desc || "Freshly prepared to order.")}</p>
      ${
        isRestaurantOpen && item.available
          ? `<button type="button" class="btn btn-primary btn-block" id="modalAddDishBtn">Add to Cart &middot; ${formatMoney(item.price)}</button>`
          : `<div class="badge badge-closed">Currently Unavailable</div>`
      }
    `;
    detailModal.classList.add("open");
    const addFromModal = document.getElementById("modalAddDishBtn");
    if (addFromModal) {
      addFromModal.addEventListener("click", () => {
        updateQuantity(item.id, 1);
        detailModal.classList.remove("open");
      });
    }
  }

  if (closeDetailBtn && detailModal) {
    closeDetailBtn.addEventListener("click", () => detailModal.classList.remove("open"));
    detailModal.addEventListener("click", (e) => {
      if (e.target === detailModal) detailModal.classList.remove("open");
    });
  }

  // Search, Category & Veg Filters
  const searchInput = document.getElementById("menuSearchInput");
  const vegOnlyBtn = document.getElementById("vegOnlyBtn");
  const categoryPills = document.querySelectorAll(".category-pill");
  let activeCategory = "all";
  let vegOnly = false;

  function applyMenuFilters() {
    const query = (searchInput?.value || "").trim().toLowerCase();
    let totalVisible = 0;

    document.querySelectorAll(".menu-section").forEach((section) => {
      const secId = section.dataset.sectionId;
      const categoryMatch = activeCategory === "all" || activeCategory === secId;
      let sectionVisibleCount = 0;

      section.querySelectorAll(".dish-card").forEach((card) => {
        const name = (card.dataset.itemName || "").toLowerCase();
        const desc = (card.dataset.itemDesc || "").toLowerCase();
        const diet = card.dataset.itemDiet || "veg";

        const matchesQuery = !query || name.includes(query) || desc.includes(query);
        const matchesDiet = !vegOnly || diet === "veg";
        const show = categoryMatch && matchesQuery && matchesDiet;

        card.style.display = show ? "flex" : "none";
        if (show) {
          sectionVisibleCount += 1;
          totalVisible += 1;
        }
      });

      section.style.display = sectionVisibleCount > 0 ? "block" : "none";
    });

    const emptyNotice = document.getElementById("noMatchingDishes");
    if (emptyNotice) {
      emptyNotice.style.display = totalVisible === 0 ? "block" : "none";
    }
  }

  if (searchInput) {
    searchInput.addEventListener("input", applyMenuFilters);
  }

  if (vegOnlyBtn) {
    vegOnlyBtn.addEventListener("click", () => {
      vegOnly = !vegOnly;
      vegOnlyBtn.classList.toggle("active", vegOnly);
      vegOnlyBtn.setAttribute("aria-pressed", vegOnly ? "true" : "false");
      applyMenuFilters();
    });
  }

  categoryPills.forEach((pill) => {
    pill.addEventListener("click", () => {
      categoryPills.forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      activeCategory = pill.dataset.category || "all";
      applyMenuFilters();
    });
  });

  // Cart Drawer Open/Close
  const drawerBackdrop = document.getElementById("cartDrawerBackdrop");
  const openDrawerBtn = document.getElementById("openCartDrawerBtn");
  const closeDrawerBtn = document.getElementById("closeCartDrawerBtn");
  const checkoutView = document.getElementById("cartCheckoutView");
  const confirmView = document.getElementById("orderConfirmationView");
  const drawerTitle = document.getElementById("cartDrawerTitle");

  function openCartDrawer() {
    if (!drawerBackdrop) return;
    if (checkoutView) checkoutView.style.display = "block";
    if (confirmView) confirmView.style.display = "none";
    if (drawerTitle) drawerTitle.textContent = "Your Order";
    syncCartBarAndDrawer();
    drawerBackdrop.classList.add("open");
  }

  function closeCartDrawer() {
    if (drawerBackdrop) drawerBackdrop.classList.remove("open");
  }

  if (openDrawerBtn) openDrawerBtn.addEventListener("click", openCartDrawer);
  if (closeDrawerBtn) closeDrawerBtn.addEventListener("click", closeCartDrawer);
  if (drawerBackdrop) {
    drawerBackdrop.addEventListener("click", (e) => {
      if (e.target === drawerBackdrop) closeCartDrawer();
    });
  }

  // Order Type toggle (Table Number only for Dine-in)
  const orderTypeSelect = document.getElementById("orderType");
  const tableNumberGroup = document.getElementById("tableNumberGroup");
  const tableNumberInput = document.getElementById("tableNumber");

  function syncOrderTypeField() {
    if (!orderTypeSelect || !tableNumberGroup) return;
    const isDineIn = orderTypeSelect.value === "Dine-in";
    tableNumberGroup.style.display = isDineIn ? "flex" : "none";
    if (tableNumberInput) {
      tableNumberInput.required = isDineIn;
    }
  }

  if (orderTypeSelect) {
    orderTypeSelect.addEventListener("change", syncOrderTypeField);
    syncOrderTypeField();
  }

  // Submit Checkout Order to Flask & Open WhatsApp
  const checkoutForm = document.getElementById("checkoutForm");
  const errorBox = document.getElementById("checkoutErrorBox");
  const placeOrderBtn = document.getElementById("placeOrderBtn");

  if (checkoutForm) {
    checkoutForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (errorBox) errorBox.style.display = "none";

      const { items } = getCartMetrics();
      if (items.length === 0) {
        if (errorBox) {
          errorBox.textContent = "Your cart is empty.";
          errorBox.style.display = "flex";
        }
        return;
      }

      const payload = {
        customer_name: document.getElementById("custName").value.trim(),
        customer_phone: document.getElementById("custPhone").value.trim(),
        order_type: orderTypeSelect.value,
        table_number: tableNumberInput ? tableNumberInput.value.trim() : "",
        special_instructions: document.getElementById("specialInstructions").value.trim(),
        items: items.map((item) => ({ id: item.id, quantity: item.quantity })),
      };

      if (placeOrderBtn) {
        placeOrderBtn.disabled = true;
        placeOrderBtn.textContent = "Saving Order...";
      }

      try {
        let res = await fetch(orderEndpoint, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
          },
          body: JSON.stringify(payload),
        });

        // Refresh CSRF token once automatically if stale
        if (res.status === 400) {
          const checkData = await res.clone().json().catch(() => ({}));
          if ((checkData.error || "").toLowerCase().includes("security token")) {
            const tokenRes = await fetch("/api/csrf-token");
            if (tokenRes.ok) {
              const tokenJson = await tokenRes.json();
              csrfToken = tokenJson.csrf_token || csrfToken;
              res = await fetch(orderEndpoint, {
                method: "POST",
                headers: {
                  "Content-Type": "application/json",
                  "X-CSRFToken": csrfToken,
                },
                body: JSON.stringify(payload),
              });
            }
          }
        }

        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.error || "Could not submit your order.");
        }

        // Clear cart cleanly after persisting order in SQLite
        cart = {};
        saveCart();
        syncAllUI();
        checkoutForm.reset();
        syncOrderTypeField();

        // Show Order Saved + WhatsApp Handoff View
        if (checkoutView) checkoutView.style.display = "none";
        if (confirmView) confirmView.style.display = "block";
        if (drawerTitle) drawerTitle.textContent = "Order Reference";

        document.getElementById("confirmOrderRef").textContent = data.order_ref;
        document.getElementById("confirmNoticeText").textContent = data.notice;
        document.getElementById("confirmMessagePreview").textContent = data.whatsapp_message;

        const waBtn = document.getElementById("confirmWhatsappBtn");
        const noWaWarn = document.getElementById("noWhatsappWarning");

        if (data.has_whatsapp_number && data.whatsapp_url) {
          waBtn.href = data.whatsapp_url;
          waBtn.style.display = "inline-flex";
          noWaWarn.style.display = "none";
          window.open(data.whatsapp_url, "_blank", "noopener");
        } else {
          waBtn.style.display = "none";
          noWaWarn.style.display = "flex";
        }
      } catch (err) {
        if (errorBox) {
          errorBox.textContent = err.message || "Unable to place order right now.";
          errorBox.style.display = "flex";
        }
      } finally {
        if (placeOrderBtn) {
          placeOrderBtn.disabled = false;
          placeOrderBtn.textContent = "Place Order & Open WhatsApp";
        }
      }
    });
  }

  // Copy formatted WhatsApp message & Start New Order
  const copyMsgBtn = document.getElementById("copyOrderMsgBtn");
  if (copyMsgBtn) {
    copyMsgBtn.addEventListener("click", async () => {
      const msgText = document.getElementById("confirmMessagePreview")?.textContent || "";
      try {
        await navigator.clipboard.writeText(msgText);
        copyMsgBtn.textContent = "Copied!";
        setTimeout(() => {
          copyMsgBtn.textContent = "Copy Order Message";
        }, 1800);
      } catch {
        // Clipboard unavailable
      }
    });
  }

  const newOrderBtn = document.getElementById("startNewOrderBtn");
  if (newOrderBtn) {
    newOrderBtn.addEventListener("click", closeCartDrawer);
  }

  // Initial UI sync
  syncAllUI();
});

