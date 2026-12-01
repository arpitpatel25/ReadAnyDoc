// "What happens to a page": the step crossing the middle of the screen drives the sticky stage.
(() => {
  const stage = document.querySelector(".flow .stage");
  if (!stage) return;
  const steps = [...document.querySelectorAll(".flow-steps li")];
  const rail = [...document.querySelectorAll(".flow .rail button")];
  const views = [...stage.querySelectorAll(".pv")];

  // Each word on the page gets its own box for the "cite" step.
  let n = 0;
  stage.querySelectorAll(".pg-1 .gw").forEach((el) => {
    el.innerHTML = el.textContent.split(/(\s+)/)
      .map((t) => (/^\s+$/.test(t) || !t ? t : `<span class="wd" style="--i:${n++}">${t}</span>`)).join("");
  });

  const show = (k) => {
    if (stage.dataset.step === String(k) && views.some((v) => v.classList.contains("on"))) return;
    stage.dataset.step = k;
    steps.forEach((s) => s.classList.toggle("on", s.dataset.step === String(k)));
    rail.forEach((b) => {
      b.classList.toggle("on", b.dataset.go === String(k));
      b.classList.toggle("done", +b.dataset.go < k);
    });
    views.forEach((v) => v.classList.toggle("on", v.dataset.for.split(" ").includes(String(k))));
  };

  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => e.isIntersecting && show(+e.target.dataset.step));
  }, { rootMargin: matchMedia("(max-width:920px)").matches ? "-68% 0px -24% 0px" : "-45% 0px -45% 0px" });
  steps.forEach((s) => io.observe(s));

  rail.forEach((b) => b.addEventListener("click", () => {
    const s = steps.find((x) => x.dataset.step === b.dataset.go);
    const narrow = matchMedia("(max-width:920px)").matches;
    const y = s.getBoundingClientRect().top + scrollY - innerHeight / 2 + (narrow ? s.offsetHeight / 4 : s.offsetHeight / 2);
    scrollTo({ top: y, behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" });
  }));

  show(1);
})();
