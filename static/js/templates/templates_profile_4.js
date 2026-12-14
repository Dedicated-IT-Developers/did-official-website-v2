document.addEventListener("DOMContentLoaded", () => {
    const skillsNode = document.getElementById("team-skills-data");
    let initialSkills = [];
    if (skillsNode) {
        try {
            const parsed = JSON.parse(skillsNode.textContent);
            initialSkills = Array.isArray(parsed) ? parsed : JSON.parse(parsed || "[]");
        } catch (error) {
            initialSkills = [];
        }
    }

    function renderTags(editor) {
        const list = editor.querySelector(".tag-list");
        const value = editor.querySelector("[data-tag-value]");
        list.replaceChildren();
        editor._tags.forEach((tag, index) => {
            const chip = document.createElement("span");
            chip.className = "bg-red-600 text-white text-sm px-3 py-1 rounded-full flex items-center space-x-2";
            const label = document.createElement("span");
            label.textContent = tag;
            const remove = document.createElement("button");
            remove.type = "button";
            remove.className = "ml-2 focus:outline-none";
            remove.dataset.removeTag = String(index);
            remove.setAttribute("aria-label", `Remove ${tag}`);
            remove.textContent = "✕";
            chip.append(label, remove);
            list.appendChild(chip);
        });
        value.value = JSON.stringify(editor._tags);
    }

    document.querySelectorAll("[data-tag-editor]").forEach(editor => {
        const input = editor.querySelector("[data-tag-entry]");
        const jsonId = editor.dataset.initialTagsId;
        editor._tags = jsonId === "team-skills-data" ? initialSkills.slice() : [];
        renderTags(editor);
        input.addEventListener("keydown", event => {
            if (!["Enter", " ", ","].includes(event.key)) return;
            event.preventDefault();
            const tag = input.value.trim();
            if (tag && !editor._tags.includes(tag)) editor._tags.push(tag);
            input.value = "";
            renderTags(editor);
        });
    });

    document.addEventListener("click", event => {
        const remove = event.target.closest("[data-remove-tag]");
        if (!remove) return;
        const editor = remove.closest("[data-tag-editor]");
        editor._tags.splice(Number(remove.dataset.removeTag), 1);
        renderTags(editor);
    });

    document.addEventListener("click", event => {
        const link = event.target.closest("[data-confirm-delete]");
        if (link && !window.confirm("Are you sure you want to delete this?")) event.preventDefault();
    });

    const dropArea = document.getElementById("drop-area");
    const inputFile = document.getElementById("teamImage");
    const uploadLabel = document.getElementById("upload-label");
    const preview = document.getElementById("preview");
    const removeBtn = document.getElementById("remove-btn");
    if (!dropArea || !inputFile || !uploadLabel || !preview || !removeBtn) return;

    function displayImage(file) {
        if (!file || !file.type.startsWith("image/")) return;
        const reader = new FileReader();
        reader.readAsDataURL(file);
        reader.addEventListener("load", () => {
            preview.src = reader.result;
            preview.classList.remove("hidden");
            uploadLabel.classList.add("hidden");
            removeBtn.classList.remove("hidden");
        }, { once: true });
    }
    removeBtn.addEventListener("click", () => {
        preview.src = "";
        preview.classList.add("hidden");
        uploadLabel.classList.remove("hidden");
        removeBtn.classList.add("hidden");
        inputFile.value = "";
    });
    ["dragover", "dragleave"].forEach(type => dropArea.addEventListener(type, event => {
        event.preventDefault();
        dropArea.classList.toggle("border-blue-500", type === "dragover");
    }));
    dropArea.addEventListener("drop", event => {
        event.preventDefault();
        dropArea.classList.remove("border-blue-500");
        displayImage(event.dataTransfer.files[0]);
    });
    inputFile.addEventListener("change", event => displayImage(event.target.files[0]));
});
