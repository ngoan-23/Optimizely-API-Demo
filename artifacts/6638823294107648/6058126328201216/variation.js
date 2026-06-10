// Target: 5th section.content__wrapper — accordion | Scope: otp-6638823294107648
(function () {
  var ROOT = "otp-6638823294107648";
  if (window["__" + ROOT + "_v1"]) return;
  window["__" + ROOT + "_v1"] = true;

  var sections = document.querySelectorAll("section.content__wrapper");
  if (sections.length < 5) return;

  var target = sections[4];
  target.classList.add(ROOT);

  target.querySelectorAll("h3.content__subhead").forEach(function (h3, index) {
    var ul = h3.nextElementSibling;
    if (!ul || !ul.matches("ul.list-disc.mgnb2")) return;

    var panelId = ROOT + "-acc-" + index;
    h3.classList.add(ROOT + "__accordion-head");
    h3.setAttribute("role", "button");
    h3.setAttribute("tabindex", "0");
    h3.setAttribute("aria-expanded", "false");
    h3.setAttribute("aria-controls", panelId);

    ul.id = panelId;
    ul.classList.add(ROOT + "__accordion-panel");
    ul.setAttribute("aria-hidden", "true");
    ul.hidden = true;

    function toggle() {
      var open = h3.getAttribute("aria-expanded") === "true";
      h3.setAttribute("aria-expanded", open ? "false" : "true");
      ul.setAttribute("aria-hidden", open ? "true" : "false");
      ul.hidden = open;
    }

    h3.addEventListener("click", toggle);
    h3.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        toggle();
      }
    });
  });
})();
