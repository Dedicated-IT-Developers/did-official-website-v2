document.querySelectorAll("[data-member-id]").forEach(element => {
    element.addEventListener("click", event => {
        event.preventDefault();
        const modal = document.getElementById(`modal-${element.dataset.memberId}`);
        if (modal) modal.classList.remove("hidden");
    });
});

document.addEventListener("click", event => {
    const close = event.target.closest("[data-close-modal]");
    if (!close) return;
    const modal = document.getElementById(`modal-${close.dataset.closeModal}`);
    if (modal) modal.classList.add("hidden");
});
