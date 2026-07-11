(function () {
    const loader = document.getElementById("pageLoader");
    function hideLoader() {
        if (loader) loader.classList.add("hide");
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", hideLoader, { once: true });
    } else {
        hideLoader();
    }
    window.addEventListener("pageshow", hideLoader);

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
        const initialStep = Number.parseInt(form.dataset.initialStep || "1", 10);
        let current = Number.isNaN(initialStep)
            ? 0
            : Math.min(Math.max(initialStep - 1, 0), steps.length - 1);

        function controlsFor(step) {
            return Array.from(step.querySelectorAll("input, select, textarea")).filter(
                (control) => !control.disabled && control.type !== "hidden"
            );
        }

        function validateFileInput(input) {
            if (input.type !== "file") return;
            const files = Array.from(input.files || []);
            const allowedTypes = ["image/jpeg", "image/png", "image/webp"];
            input.setCustomValidity("");
            if (input.required && files.length === 0) {
                input.setCustomValidity("Kamida 1 ta rasm yuklang.");
                return;
            }
            if (files.length > 10) {
                input.setCustomValidity("Maksimum 10 ta rasm yuklash mumkin.");
                return;
            }
            const invalidFile = files.find((file) => !allowedTypes.includes(file.type));
            if (invalidFile) {
                input.setCustomValidity("Faqat JPG, PNG yoki WEBP rasm yuklang.");
                return;
            }
            const oversizedFile = files.find((file) => file.size > 5 * 1024 * 1024);
            if (oversizedFile) {
                input.setCustomValidity("Rasm hajmi 5MB dan oshmasin.");
            }
        }

        function firstInvalidControl(step) {
            for (const control of controlsFor(step)) {
                validateFileInput(control);
                if (!control.checkValidity()) return control;
            }
            return null;
        }

        function showInvalid(control, stepIndex) {
            current = stepIndex;
            render();
            window.requestAnimationFrame(() => {
                control.focus({ preventScroll: true });
                control.reportValidity();
                control.scrollIntoView({ behavior: "smooth", block: "center" });
            });
        }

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
            const invalid = firstInvalidControl(steps[current]);
            if (invalid) {
                showInvalid(invalid, current);
                return;
            }
            current = Math.min(steps.length - 1, current + 1);
            render();
        });
        form.addEventListener("submit", (event) => {
            for (let index = 0; index < steps.length; index += 1) {
                const invalid = firstInvalidControl(steps[index]);
                if (invalid) {
                    event.preventDefault();
                    showInvalid(invalid, index);
                    return;
                }
            }
            if (submit) {
                submit.disabled = true;
                submit.textContent = "Yuborilmoqda...";
            }
        });
        render();
    });

    document.querySelectorAll('input[type="file"][data-preview]').forEach((input) => {
        const target = document.querySelector(input.dataset.preview);
        if (!target) return;
        let objectUrls = [];

        function clearPreview() {
            objectUrls.forEach((url) => URL.revokeObjectURL(url));
            objectUrls = [];
            target.innerHTML = "";
        }

        input.addEventListener("change", () => {
            clearPreview();
            Array.from(input.files || []).slice(0, 10).forEach((file) => {
                const imageUrl = URL.createObjectURL(file);
                objectUrls.push(imageUrl);

                const figure = document.createElement("figure");
                const img = document.createElement("img");
                const caption = document.createElement("figcaption");
                img.src = imageUrl;
                img.alt = file.name;
                img.loading = "lazy";
                img.decoding = "async";
                caption.textContent = file.name;
                figure.append(img, caption);
                target.appendChild(figure);
            });
        });
    });
})();
