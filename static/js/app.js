window.googleTranslateElementInit = function () {
  if (!window.google || !google.translate) return;
  new google.translate.TranslateElement({
    pageLanguage: "en",
    includedLanguages: "en,hi,kn",
    autoDisplay: false
  }, "google_translate_element");
  const saved = localStorage.getItem("lunelle-language") || "en";
  const picker = document.getElementById("siteLanguage");
  if (picker) picker.value = saved;
  if (saved !== "en") applySiteLanguage(saved);
};

function applySiteLanguage(language) {
  localStorage.setItem("lunelle-language", language);
  const picker = document.getElementById("siteLanguage");
  if (picker) picker.value = language;
  const setGoogleLanguage = function () {
    const combo = document.querySelector(".goog-te-combo");
    if (!combo) return false;
    combo.value = language;
    combo.dispatchEvent(new Event("change"));
    return true;
  };
  if (!setGoogleLanguage()) {
    let attempts = 0;
    const retry = window.setInterval(function () {
      attempts += 1;
      if (setGoogleLanguage() || attempts > 20) window.clearInterval(retry);
    }, 300);
  }
}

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

  const languagePicker = document.getElementById("siteLanguage");
  if (languagePicker) {
    const savedLanguage = localStorage.getItem("lunelle-language") || "en";
    languagePicker.value = savedLanguage;
    languagePicker.addEventListener("change", () => applySiteLanguage(languagePicker.value));
    if (savedLanguage !== "en") applySiteLanguage(savedLanguage);
  }

  if ("serviceWorker" in navigator && location.protocol === "https:") {
    navigator.serviceWorker.register("/sw.js").catch(() => {
      console.info("LUNELLE offline helper could not be registered.");
    });
  }
});
