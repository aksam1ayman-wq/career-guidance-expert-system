// Multi-step assessment: navigation, progress bar, validation and answer persistence (localStorage).
(function () {
  var form = document.getElementById("assessment-form");
  if (!form) return;
  var panels = Array.prototype.slice.call(form.querySelectorAll(".step-panel"));
  var steps = Array.prototype.slice.call(document.querySelectorAll(".wizard-step"));
  var bar = document.getElementById("wizard-bar");
  var label = document.getElementById("wizard-label");
  var prev = document.getElementById("btn-prev"), next = document.getElementById("btn-next"), submit = document.getElementById("btn-submit");
  var KEY = "career-assessment-v1";
  var current = parseInt(form.dataset.startStep || "0", 10);

  function save() {
    var data = {};
    new FormData(form).forEach(function (v, k) {
      if (k === "_csrf") return;
      if (k in data) { data[k] = [].concat(data[k], v); } else { data[k] = v; }
    });
    try { localStorage.setItem(KEY, JSON.stringify({ data: data, step: current })); } catch (e) {}
  }
  function restore() {
    if (form.dataset.hasValues === "1") return; // server re-rendered with the submitted values
    try {
      var saved = JSON.parse(localStorage.getItem(KEY) || "null");
      if (!saved) return;
      Object.keys(saved.data).forEach(function (name) {
        var values = [].concat(saved.data[name]);
        var fields = form.querySelectorAll('[name="' + name + '"]');
        fields.forEach(function (f) {
          if (f.type === "checkbox" || f.type === "radio") { f.checked = values.indexOf(f.value) !== -1; }
          else { f.value = values[0]; }
        });
      });
      current = Math.min(saved.step || 0, panels.length - 1);
    } catch (e) {}
  }
  function show(i) {
    current = i;
    panels.forEach(function (p, idx) { p.classList.toggle("active", idx === i); });
    steps.forEach(function (s, idx) { s.classList.toggle("active", idx === i); s.classList.toggle("done", idx < i); });
    var pct = Math.round(((i + 1) / panels.length) * 100);
    bar.style.width = pct + "%"; bar.setAttribute("aria-valuenow", pct);
    label.textContent = "Step " + (i + 1) + " of " + panels.length + " (" + pct + "%)";
    prev.classList.toggle("invisible", i === 0);
    next.classList.toggle("d-none", i === panels.length - 1);
    submit.classList.toggle("d-none", i !== panels.length - 1);
    window.scrollTo({ top: form.offsetTop - 120, behavior: "smooth" });
    save();
  }
  function setError(group, message) {
    var box = group.querySelector(".field-error");
    if (!box) { box = document.createElement("div"); box.className = "field-error"; group.appendChild(box); }
    box.textContent = message;
    group.classList.add("is-invalid-group");
  }
  function clearErrors(panel) {
    panel.querySelectorAll(".is-invalid-group").forEach(function (g) { g.classList.remove("is-invalid-group"); });
    panel.querySelectorAll(".field-error[data-js]").forEach(function (e) { e.remove(); });
    panel.querySelectorAll(".form-control.is-invalid,.form-select.is-invalid").forEach(function (e) { e.classList.remove("is-invalid"); });
  }
  function validate(i) {
    var panel = panels[i], ok = true;
    clearErrors(panel);
    panel.querySelectorAll("[data-required]").forEach(function (group) {
      var inputs = group.querySelectorAll("input,select");
      var filled;
      var first = inputs[0];
      if (first.tagName === "SELECT" || first.type === "text") { filled = first.value.trim() !== ""; }
      else { filled = Array.prototype.some.call(inputs, function (x) { return x.checked; }); }
      if (!filled) {
        ok = false;
        var msg = group.dataset.message || "This answer is required.";
        if (first.tagName === "SELECT" || first.type === "text") {
          first.classList.add("is-invalid");
          var e = group.querySelector(".field-error[data-js]") || document.createElement("div");
          e.className = "field-error"; e.setAttribute("data-js", "1"); e.textContent = msg; group.appendChild(e);
        } else {
          var box = group.querySelector(".field-error[data-js]") || document.createElement("div");
          box.className = "field-error"; box.setAttribute("data-js", "1"); box.textContent = msg; group.appendChild(box);
          group.classList.add("is-invalid-group");
        }
      }
    });
    var age = panel.querySelector('input[name="age"]');
    if (age && age.value !== "" && (isNaN(age.value) || age.value < 14 || age.value > 90)) {
      ok = false; age.classList.add("is-invalid");
      var ae = document.createElement("div"); ae.className = "field-error"; ae.setAttribute("data-js", "1");
      ae.textContent = "Age must be a whole number between 14 and 90."; age.parentNode.appendChild(ae);
    }
    if (!ok) {
      var firstBad = panel.querySelector(".is-invalid, .is-invalid-group, .field-error[data-js]");
      if (firstBad) firstBad.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    return ok;
  }
  next.addEventListener("click", function () { if (validate(current)) show(current + 1); });
  prev.addEventListener("click", function () { show(Math.max(0, current - 1)); });
  steps.forEach(function (s, idx) {
    s.addEventListener("click", function () {
      if (idx <= current) { show(idx); return; }
      for (var i = current; i < idx; i++) { if (!validate(i)) { show(i); return; } }
      show(idx);
    });
  });
  form.addEventListener("change", save);
  form.addEventListener("input", save);
  form.addEventListener("submit", function (e) {
    for (var i = 0; i < panels.length; i++) { if (!validate(i)) { e.preventDefault(); show(i); return; } }
    try { localStorage.removeItem(KEY); } catch (err) {}
  });
  restore();
  if (form.dataset.startStep) current = parseInt(form.dataset.startStep, 10);
  show(current);
})();
