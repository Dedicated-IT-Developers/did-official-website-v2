document.addEventListener("DOMContentLoaded", function () {
  const gridViewBtn = document.getElementById("grid-view-btn");
  const listViewBtn = document.getElementById("list-view-btn");
  const projectsContainer = document.getElementById("projects-container");
  const filterButtons = document.querySelectorAll(".filter-button");
  const projectCards = Array.from(document.querySelectorAll(".project-card"));
  const searchInput = document.getElementById("search-projects");
  const sortSelect = document.getElementById("sort-projects");
  const emptyState = document.getElementById("projects-empty-state");

  if (!projectsContainer) return;

  let activeFilter = "all";
  let searchTerm = "";

  function applyFilters() {
    let visibleCount = 0;

    projectCards.forEach((card) => {
      const category = (card.dataset.category || "").toLowerCase();
      const searchableText = `${card.dataset.sortName || ""} ${card.textContent}`.toLowerCase();
      const matchesCategory = activeFilter === "all" || category.includes(activeFilter);
      const isVisible = matchesCategory && searchableText.includes(searchTerm);

      card.classList.toggle("hidden", !isVisible);
      if (isVisible) visibleCount += 1;
    });

    if (emptyState) emptyState.classList.toggle("hidden", visibleCount > 0);
  }

  if (gridViewBtn && listViewBtn) {
    gridViewBtn.addEventListener("click", function () {
      projectsContainer.classList.remove("list-view");
      projectsContainer.classList.add("grid-view", "md:grid-cols-2", "lg:grid-cols-4");
      gridViewBtn.classList.add("active");
      listViewBtn.classList.remove("active");
    });

    listViewBtn.addEventListener("click", function () {
      projectsContainer.classList.remove("grid-view", "md:grid-cols-2", "lg:grid-cols-4");
      projectsContainer.classList.add("list-view");
      listViewBtn.classList.add("active");
      gridViewBtn.classList.remove("active");
    });
  }

  filterButtons.forEach((button) => {
    button.addEventListener("click", function () {
      activeFilter = this.dataset.filter || "all";
      filterButtons.forEach((filterButton) => filterButton.classList.remove("active"));
      this.classList.add("active");
      applyFilters();
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", function () {
      searchTerm = this.value.trim().toLowerCase();
      applyFilters();
    });
  }

  if (sortSelect) {
    sortSelect.addEventListener("change", function () {
      const sortValue = this.value;

      projectCards.sort((a, b) => {
        const nameA = a.dataset.sortName || "";
        const nameB = b.dataset.sortName || "";
        const yearA = Number(a.dataset.sortYear || 0);
        const yearB = Number(b.dataset.sortYear || 0);

        switch (sortValue) {
          case "newest":
            return yearB - yearA || nameA.localeCompare(nameB);
          case "oldest":
            return yearA - yearB || nameA.localeCompare(nameB);
          case "name-asc":
            return nameA.localeCompare(nameB);
          case "name-desc":
            return nameB.localeCompare(nameA);
          default:
            return 0;
        }
      });

      projectCards.forEach((card) => projectsContainer.appendChild(card));
      applyFilters();
    });
  }

  applyFilters();
});
