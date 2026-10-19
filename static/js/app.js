(() => {
  "use strict";
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");
  const csrfToken =
    document.querySelector('meta[name="csrf-token"]')?.content || "";
  const toastStack = document.getElementById("toastStack");
  function toast(message, type = "") {
    if (!toastStack) return;
    const item = document.createElement("div");
    item.className = `toast ${type}`;
    item.setAttribute("role", "status");
    item.textContent = message;
    toastStack.append(item);
    window.setTimeout(() => item.remove(), 6000);
  }
  document.querySelectorAll(".toast").forEach((item) => {
    window.setTimeout(() => item.remove(), 8000);
  });

  async function toggleAction(button) {
    if (button.disabled) return;
    button.disabled = true;
    try {
      const response = await fetch(button.dataset.url, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
        },
      });
      if (response.status === 429)
        throw new Error("Biroz kuting va qayta urinib ko'ring.");
      const data = await response.json();
      if (response.status === 401 && data.login_url) {
        window.location.assign(
          `${data.login_url}?next=${encodeURIComponent(window.location.pathname + window.location.search)}`,
        );
        return;
      }
      if (!response.ok || !data.ok)
        throw new Error("Amal bajarilmadi. Qayta urinib ko'ring.");
      document.querySelectorAll(".js-like, .js-favorite").forEach((item) => {
        if (item.dataset.url !== button.dataset.url) return;
        item.classList.toggle("active", data.active);
        item.setAttribute("aria-pressed", String(data.active));
        const count =
          item.dataset.countTarget &&
          document.querySelector(item.dataset.countTarget);
        if (count) count.textContent = data.count;
      });
      if (button.classList.contains("js-favorite"))
        toast(
          data.active
            ? "E'lon saqlandi."
            : "E'lon saqlanganlardan olib tashlandi.",
        );
    } catch (error) {
      toast(
        error instanceof TypeError
          ? "Internet aloqasini tekshirib, qayta urinib ko'ring."
          : error.message,
        "error",
      );
    } finally {
      button.disabled = false;
    }
  }

  async function share(button) {
    const url = button.dataset.url || window.location.href;
    try {
      if (navigator.share) await navigator.share({ url });
      else if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(url);
        toast("Havola nusxalandi.");
      } else {
        toast("Havolani brauzer manzil satridan nusxalashingiz mumkin.");
      }
    } catch (error) {
      if (error.name !== "AbortError")
        toast("Havolani ulashib bo'lmadi. Qayta urinib ko'ring.", "error");
    }
  }

  const modalTriggers = new WeakMap();
  document.querySelectorAll("dialog.modal").forEach((dialog) => {
    dialog.addEventListener("close", () => {
      document.body.classList.remove("modal-open");
      const trigger = modalTriggers.get(dialog);
      trigger?.setAttribute("aria-expanded", "false");
      trigger?.focus({ preventScroll: true });
    });
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) {
        const bounds = dialog.getBoundingClientRect();
        if (
          event.clientX < bounds.left ||
          event.clientX > bounds.right ||
          event.clientY < bounds.top ||
          event.clientY > bounds.bottom
        )
          dialog.close();
      }
    });
  });
  document.addEventListener("click", (event) => {
    if (!(event.target instanceof Element)) return;
    const action = event.target.closest(".js-like, .js-favorite");
    const shareButton = event.target.closest(".js-share");
    const open = event.target.closest("[data-open-modal]");
    const close = event.target.closest("[data-close-modal]");
    const toggle = event.target.closest("[data-password-toggle]");
    if (action) toggleAction(action);
    if (shareButton) share(shareButton);
    if (open) {
      const dialog = document.querySelector(open.dataset.openModal);
      if (dialog instanceof HTMLDialogElement) {
        modalTriggers.set(dialog, open);
        dialog.showModal();
        open.setAttribute("aria-expanded", "true");
        document.body.classList.add("modal-open");
      }
    }
    if (close) close.closest("dialog")?.close();
    if (toggle) {
      const input = document.getElementById(toggle.dataset.passwordToggle);
      if (!input) return;
      const visible = input.type === "password";
      input.type = visible ? "text" : "password";
      toggle.setAttribute("aria-pressed", String(visible));
      toggle.setAttribute(
        "aria-label",
        visible ? "Parolni yashirish" : "Parolni ko'rsatish",
      );
    }
  });
  window.addEventListener("pageshow", () => {
    document.querySelectorAll("[data-original-text]").forEach((button) => {
      button.disabled = false;
      button.textContent = button.dataset.originalText;
    });
  });

  // Pointer-only perspective. Touch scrolling and reduced-motion preferences remain native.
  document.querySelectorAll("[data-tilt]").forEach((element) => {
    let frame = 0;
    let coordinates = null;
    function reset() {
      window.cancelAnimationFrame(frame);
      frame = 0;
      element.style.removeProperty("--rx");
      element.style.removeProperty("--ry");
    }
    element.addEventListener(
      "pointermove",
      (event) => {
        if (
          reducedMotion.matches ||
          !finePointer.matches ||
          event.pointerType === "touch"
        )
          return;
        coordinates = { x: event.clientX, y: event.clientY };
        if (frame) return;
        frame = window.requestAnimationFrame(() => {
          const rect = element.getBoundingClientRect();
          const amount = Number(element.dataset.tilt) || 2;
          element.style.setProperty(
            "--rx",
            `${(-(coordinates.y - rect.top - rect.height / 2) / rect.height) * amount}deg`,
          );
          element.style.setProperty(
            "--ry",
            `${((coordinates.x - rect.left - rect.width / 2) / rect.width) * amount}deg`,
          );
          frame = 0;
        });
      },
      { passive: true },
    );
    element.addEventListener("pointerleave", reset);
    element.addEventListener("pointercancel", reset);
    reducedMotion.addEventListener("change", reset);
    finePointer.addEventListener("change", reset);
  });
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver((entries) =>
      entries.forEach((entry) => {
        entry.target.classList.toggle("motion-paused", !entry.isIntersecting);
      }),
    );
    document
      .querySelectorAll(".hero-art, .auth-emblem")
      .forEach((element) => observer.observe(element));
  }
  document.addEventListener("visibilitychange", () =>
    document.body.classList.toggle("motion-paused", document.hidden),
  );
  const categorySelect = document.querySelector("#adForm #id_category");
  const categoryKinds = document.getElementById("category-kinds");
  if (categorySelect && categoryKinds) {
    const kinds = JSON.parse(categoryKinds.textContent);
    const syncCategoryFields = () => {
      const kind = kinds[categorySelect.value] || "general";
      document.querySelectorAll("[data-category-kind]").forEach((group) => {
        const visible = group.dataset.categoryKind === kind;
        group.hidden = !visible;
        group.querySelectorAll("input, select, textarea").forEach((input) => {
          input.disabled = !visible;
        });
      });
      const condition = document.getElementById("id_condition");
      if (condition) {
        condition.disabled = kind === "job" || kind === "service";
        condition.closest(".form-field").hidden = condition.disabled;
      }
    };
    categorySelect.addEventListener("change", syncCategoryFields);
    syncCategoryFields();
  }
  document.querySelectorAll(".stepper-form").forEach((form) => {
    form.classList.add("is-enhanced");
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
      return Array.from(
        step.querySelectorAll("input, select, textarea"),
      ).filter((control) => !control.disabled && control.type !== "hidden");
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
      const invalidFile = files.find(
        (file) => !allowedTypes.includes(file.type),
      );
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
        control.scrollIntoView({
          behavior: reducedMotion.matches ? "instant" : "smooth",
          block: "center",
        });
      });
    }

    function render() {
      steps.forEach((step, index) =>
        step.classList.toggle("active", index === current),
      );
      dots.forEach((dot, index) =>
        dot.classList.toggle("active", index <= current),
      );
      if (prev) prev.hidden = current === 0;
      if (next) next.hidden = current === steps.length - 1;
      if (submit) submit.hidden = current !== steps.length - 1;
      const label = form.querySelector("[data-step-label]");
      const count = form.querySelector("[data-step-count]");
      if (label)
        label.textContent =
          steps[current].querySelector("h2")?.textContent || "";
      if (count) count.textContent = `${current + 1} / ${steps.length}`;
    }

    function focusCurrentStep() {
      const heading = steps[current].querySelector("h2");
      if (!heading) return;
      heading.setAttribute("tabindex", "-1");
      heading.focus({ preventScroll: true });
      heading.scrollIntoView({
        behavior: reducedMotion.matches ? "instant" : "smooth",
        block: "start",
      });
    }

    prev?.addEventListener("click", () => {
      current = Math.max(0, current - 1);
      render();
      focusCurrentStep();
    });
    next?.addEventListener("click", () => {
      const invalid = firstInvalidControl(steps[current]);
      if (invalid) {
        showInvalid(invalid, current);
        return;
      }
      current = Math.min(steps.length - 1, current + 1);
      render();
      focusCurrentStep();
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
        submit.dataset.originalText = submit.textContent;
        submit.disabled = true;
        submit.textContent = "Yuborilmoqda...";
      }
    });
    render();
  });

  document
    .querySelectorAll('input[type="file"][data-preview]')
    .forEach((input) => {
      const target = document.querySelector(input.dataset.preview);
      if (!target) return;
      let objectUrls = [];

      function clearPreview() {
        objectUrls.forEach((url) => URL.revokeObjectURL(url));
        objectUrls = [];
        target.replaceChildren();
      }

      input.addEventListener("change", () => {
        clearPreview();
        Array.from(input.files || [])
          .slice(0, 10)
          .forEach((file) => {
            if (
              !["image/jpeg", "image/png", "image/webp"].includes(file.type) ||
              file.size > 5 * 1024 * 1024
            )
              return;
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
