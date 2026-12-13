/* Dashboard Interactions: Mobile Sidebar, Modals & QR Copy */
document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("dashboardSidebar");
  const overlay = document.getElementById("sidebarOverlay");
  const mobileBtn = document.getElementById("mobileMenuBtn");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("open");
    if (overlay) overlay.classList.remove("open");
  }

  if (mobileBtn && sidebar) {
    mobileBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      if (overlay) overlay.classList.toggle("open");
    });
  }

  if (overlay) {
    overlay.addEventListener("click", closeSidebar);
  }

  // Generic modal open/close handlers
  document.querySelectorAll("[data-open-modal]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-open-modal");
      const modal = document.getElementById(targetId);
      if (modal) modal.classList.add("open");
    });
  });

  document.querySelectorAll(".close-modal-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-close");
      const modal = document.getElementById(targetId);
      if (modal) modal.classList.remove("open");
    });
  });

  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (event) => {
      if (event.target === backdrop) {
        backdrop.classList.remove("open");
      }
    });
  });

  // Edit Category modal population
  document.querySelectorAll(".edit-category-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.id;
      const form = document.getElementById("editCategoryForm");
      if (!form) return;
      form.action = `/dashboard/categories/${id}/edit`;
      document.getElementById("edit_cat_name").value = btn.dataset.name || "";
      document.getElementById("edit_cat_desc").value = btn.dataset.description || "";
      document.getElementById("edit_cat_order").value = btn.dataset.order || "0";
      document.getElementById("edit_cat_active").checked = btn.dataset.active === "1";
      document.getElementById("editCategoryModal").classList.add("open");
    });
  });

  // Edit Menu Item modal population
  document.querySelectorAll(".edit-item-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.id;
      const form = document.getElementById("editItemForm");
      if (!form) return;
      form.action = `/dashboard/menu/${id}/edit`;
      document.getElementById("edit_name").value = btn.dataset.name || "";
      document.getElementById("edit_price").value = btn.dataset.price || "";
      document.getElementById("edit_category").value = btn.dataset.categoryId || "";
      document.getElementById("edit_dietary").value = btn.dataset.dietary || "veg";
      document.getElementById("edit_desc").value = btn.dataset.description || "";
      document.getElementById("edit_available").checked = btn.dataset.available === "1";
      document.getElementById("edit_featured").checked = btn.dataset.featured === "1";

      const removeWrap = document.getElementById("editRemoveImageWrap");
      const removeCheck = document.getElementById("edit_remove_image");
      if (removeWrap && removeCheck) {
        removeCheck.checked = false;
        removeWrap.style.display = btn.dataset.hasImage === "1" ? "block" : "none";
      }

      document.getElementById("editItemModal").classList.add("open");
    });
  });

  // Copy Public Menu URL on QR page
  const copyBtn = document.getElementById("copyMenuUrlBtn");
  const urlInput = document.getElementById("publicMenuUrlInput");
  if (copyBtn && urlInput) {
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(urlInput.value);
        copyBtn.textContent = "Copied!";
        setTimeout(() => {
          copyBtn.textContent = "Copy Link";
        }, 1800);
      } catch {
        urlInput.select();
        document.execCommand("copy");
        copyBtn.textContent = "Copied!";
        setTimeout(() => {
          copyBtn.textContent = "Copy Link";
        }, 1800);
      }
    });
  }
});

