(function () {
    const loader = document.getElementById("pageLoader");
    window.addEventListener("load", function () {
        if (loader) loader.classList.add("hide");
    });

    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
    const toastStack = document.getElementById("toastStack");

    function toast(message, type) {
        if (!toastStack) return;
        const el = document.createElement("div");
        el.className = `toast ${type || ""}`;
        el.textContent = message;
        toastStack.appendChild(el);
        setTimeout(() => el.remove(), 4200);
    }

    document.querySelectorAll(".toast").forEach((el) => {
        setTimeout(() => el.remove(), 5200);
    });

    async function toggleAction(button) {
        const url = button.dataset.url;
        const target = document.querySelector(button.dataset.countTarget);
        button.disabled = true;
        try {
            const response = await fetch(url, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "X-Requested-With": "XMLHttpRequest",
                },
            });
            const data = await response.json();
            if (response.status === 401 && data.login_url) {
                window.location.href = `${data.login_url}?next=${encodeURIComponent(window.location.pathname)}`;
                return;
            }
            if (!response.ok || !data.ok) throw new Error("Xatolik yuz berdi");
            button.classList.toggle("active", data.active);
            if (target) target.textContent = data.count;
        } catch (error) {
            toast(error.message, "error");
        } finally {
            button.disabled = false;
        }
    }

    document.addEventListener("click", function (event) {
        const likeButton = event.target.closest(".js-like");
        const favoriteButton = event.target.closest(".js-favorite");
        const shareButton = event.target.closest(".js-share");
        const openModal = event.target.closest("[data-open-modal]");
        const closeModal = event.target.closest("[data-close-modal]");

        if (likeButton) toggleAction(likeButton);
        if (favoriteButton) toggleAction(favoriteButton);
        if (shareButton) {
            const url = shareButton.dataset.url || window.location.href;
            if (navigator.share) {
                navigator.share({ url }).catch(function () {});
            } else {
                navigator.clipboard.writeText(url);
                toast("Havola nusxalandi", "success");
            }
        }
        if (openModal) {
            const modal = document.querySelector(openModal.dataset.openModal);
            if (modal) modal.classList.add("open");
        }
        if (closeModal) {
            closeModal.closest(".modal")?.classList.remove("open");
        }
        if (event.target.classList.contains("modal")) {
            event.target.classList.remove("open");
        }
    });

    document.querySelectorAll(".stepper-form").forEach((form) => {
        const steps = Array.from(form.querySelectorAll(".form-step"));
        const dots = Array.from(form.querySelectorAll(".step-dots span"));
        const prev = form.querySelector("[data-step-prev]");
        const next = form.querySelector("[data-step-next]");
        const submit = form.querySelector("[data-step-submit]");
        let current = 0;

        function render() {
            steps.forEach((step, index) => step.classList.toggle("active", index === current));
            dots.forEach((dot, index) => dot.classList.toggle("active", index <= current));
            if (prev) prev.style.display = current === 0 ? "none" : "inline-flex";
            if (next) next.style.display = current === steps.length - 1 ? "none" : "inline-flex";
            if (submit) submit.style.display = current === steps.length - 1 ? "inline-flex" : "none";
        }

        prev?.addEventListener("click", () => {
            current = Math.max(0, current - 1);
            render();
        });
        next?.addEventListener("click", () => {
            current = Math.min(steps.length - 1, current + 1);
            render();
        });
        render();
    });

    document.querySelectorAll('input[type="file"][data-preview]').forEach((input) => {
        const target = document.querySelector(input.dataset.preview);
        if (!target) return;
        input.addEventListener("change", () => {
            target.innerHTML = "";
            Array.from(input.files || []).slice(0, 10).forEach((file) => {
                const reader = new FileReader();
                reader.onload = function (event) {
                    const img = document.createElement("img");
                    img.src = event.target.result;
                    img.alt = file.name;
                    target.appendChild(img);
                };
                reader.readAsDataURL(file);
            });
        });
    });
})();
