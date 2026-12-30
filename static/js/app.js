/* LUNELLE core interactions — English-only interface. */
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("form").forEach(form => {
    form.addEventListener("submit", () => {
      const button = form.querySelector('button[type="submit"]');
      if (button && !button.disabled) button.classList.add("is-submitting");
    });
  });
  document.querySelectorAll(".flash").forEach(message => {
    window.setTimeout(() => {
      message.classList.add("fade-away");
      window.setTimeout(() => message.remove(), 450);
    }, 4200);
  });
  if ("serviceWorker" in navigator && location.protocol === "https:") {
    navigator.serviceWorker.register("/sw.js").catch(() => console.info("LUNELLE offline helper could not be registered."));
  }
});
