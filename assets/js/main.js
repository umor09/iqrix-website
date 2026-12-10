/* iQrix Solutions — site behaviour (no dependencies) */
(function () {
  "use strict";

  var header = document.querySelector(".site-header");
  var nav = document.getElementById("site-nav");
  var toggle = document.querySelector(".nav-toggle");

  // Sticky header shadow
  function onScroll() {
    if (header) header.classList.toggle("is-scrolled", window.scrollY > 8);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Mobile menu
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
      document.body.classList.toggle("nav-open", open);
    });
  }

  // Solutions dropdown (click / keyboard; hover handled in CSS on desktop)
  document.querySelectorAll(".nav__item--dropdown").forEach(function (item) {
    var btn = item.querySelector("button");
    if (!btn) return;
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = item.classList.toggle("is-open");
      btn.setAttribute("aria-expanded", String(open));
    });
    item.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        item.classList.remove("is-open");
        btn.setAttribute("aria-expanded", "false");
        btn.focus();
      }
    });
  });
  document.addEventListener("click", function (e) {
    document.querySelectorAll(".nav__item--dropdown.is-open").forEach(function (item) {
      if (!item.contains(e.target)) {
        item.classList.remove("is-open");
        var b = item.querySelector("button");
        if (b) b.setAttribute("aria-expanded", "false");
      }
    });
  });

  // Reveal on scroll
  var reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        // Also reveal anything already scrolled past (fast scroll, End key,
        // anchor jumps) so no content is ever left invisible.
        if (entry.isIntersecting || entry.boundingClientRect.top < 0) {
          entry.target.classList.add("is-visible");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -60px 0px" });
    reveals.forEach(function (el) { io.observe(el); });
    // Safety net: whatever happens, show everything after a short delay once
    // the visitor reaches the end of the page.
    window.addEventListener("scroll", function () {
      if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 4) {
        reveals.forEach(function (el) { el.classList.add("is-visible"); });
      }
    }, { passive: true });
  } else {
    reveals.forEach(function (el) { el.classList.add("is-visible"); });
  }

  // Current year in footer
  document.querySelectorAll("[data-year]").forEach(function (el) {
    el.textContent = new Date().getFullYear();
  });

  // Contact form: static site has no backend yet, so hand the message to the
  // visitor's mail client. When the site goes dynamic, point the form's
  // action at the API endpoint and remove data-mailto.
  var form = document.querySelector("form[data-mailto]");
  if (form) {
    var product = new URLSearchParams(window.location.search).get("product");
    if (product && form.elements.product) form.elements.product.value = product;

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.checkValidity()) { form.reportValidity(); return; }
      var f = form.elements;
      var subject = "Enquiry: " + (f.product.value || "General") + " - " + f.name.value;
      var body = [
        "Name: " + f.name.value,
        "Email: " + f.email.value,
        "Phone: " + (f.phone.value || "-"),
        "Company: " + (f.company.value || "-"),
        "Interested in: " + (f.product.value || "-"),
        "",
        f.message.value
      ].join("\n");
      window.location.href = "mailto:" + form.getAttribute("data-mailto") +
        "?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
      var status = form.querySelector(".form-status");
      if (status) status.classList.add("is-visible");
    });
  }
})();
