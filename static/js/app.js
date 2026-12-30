
document.addEventListener("DOMContentLoaded", () => {

  // Form submission feedback
  document.querySelectorAll("form").forEach(form => {
    form.addEventListener("submit", () => {
      const button = form.querySelector('button[type="submit"]');

      if (button && !button.disabled) {
        button.dataset.originalText = button.textContent;
        button.classList.add("is-submitting");
      }
    });
  });

  // Automatically hide notification messages
  document.querySelectorAll(".flash").forEach(message => {
    window.setTimeout(() => {
      message.classList.add("fade-away");

      window.setTimeout(() => {
        message.remove();
      }, 450);
    }, 4200);
  });

  // Register service worker for supported HTTPS hosting
  if ("serviceWorker" in navigator && location.protocol === "https:") {
    navigator.serviceWorker.register("/sw.js").catch(() => {
      console.info("LUNELLE offline helper could not be registered.");
    });
  }

});
