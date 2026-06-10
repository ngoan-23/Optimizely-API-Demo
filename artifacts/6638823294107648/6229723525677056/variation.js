// Target: 4th section.content__wrapper — p.mgnb2 two-line clamp + expand
// Scope: otp-6638823294107648
(function () {
  var ROOT = "otp-6638823294107648";
  if (window["__" + ROOT + "_v2"]) return;
  window["__" + ROOT + "_v2"] = true;

  var sections = document.querySelectorAll("section.content__wrapper");
  if (sections.length < 4) return;

  var target = sections[3];
  target.classList.add(ROOT);

  target.querySelectorAll("p.mgnb2").forEach(function (paragraph) {
    paragraph.classList.add(ROOT + "__clamp-text");
    paragraph.setAttribute("role", "button");
    paragraph.setAttribute("tabindex", "0");
    paragraph.setAttribute("aria-expanded", "false");

    function toggle() {
      var expanded = paragraph.classList.toggle(ROOT + "__is-expanded");
      paragraph.setAttribute("aria-expanded", expanded ? "true" : "false");
    }

    paragraph.addEventListener("click", toggle);
    paragraph.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        toggle();
      }
    });
  });
})();
