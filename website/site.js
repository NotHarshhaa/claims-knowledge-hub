// Everything here is an extra. The pages can be read in full without it.

/** Recordings: one button pauses or plays each GIF by swapping it with its last frame. */
for (const film of document.querySelectorAll("[data-film]")) {
  const image = film.querySelector("img");
  const button = film.querySelector("button");
  const still = film.dataset.still;
  const moving = film.dataset.film;
  let playing = !matchMedia("(prefers-reduced-motion: reduce)").matches;
  const label = () => (button.textContent = playing ? "Pause" : "Play");
  button.hidden = false;
  label();
  button.addEventListener("click", () => {
    playing = !playing;
    // The source chosen for reduced motion would win over the image.
    film.querySelector("source")?.remove();
    image.src = playing ? moving : still;
    label();
  });
}

/** Buttons that show one of several things: past claims, screenshots, routes through an analysis. */
for (const group of document.querySelectorAll("[data-pick]")) {
  const buttons = [...group.querySelectorAll("[data-show]")];
  const pick = (chosen) => {
    for (const button of buttons) {
      const on = button === chosen;
      button.setAttribute("aria-pressed", on);
      document.getElementById(button.dataset.show).hidden = !on;
      if (button.dataset.path) document.getElementById(button.dataset.path).classList.toggle("on", on);
    }
  };
  for (const button of buttons) button.addEventListener("click", () => pick(button));
  // Without this script every screenshot is listed. With it, the first one is open.
  if (group.matches(".screens")) {
    group.classList.add("ready");
    pick(buttons[0]);
  }
}

for (const button of document.querySelectorAll("[data-copy]")) {
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Select it";
    }
    setTimeout(() => (button.textContent = "Copy"), 2000);
  });
}

/** On a phone the main links scroll sideways. This keeps the current one in view. */
const menu = document.querySelector(".strap nav");
const current = menu?.querySelector("[aria-current]");
if (current) menu.scrollLeft = current.offsetLeft - (menu.clientWidth - current.offsetWidth) / 2;

/** Marks the section being read in the contents card. */
const links = new Map(
  [...document.querySelectorAll(".contents a")].map((link) => [link.hash.slice(1), link]),
);
if (links.size) {
  const sections = [...links.keys()].map((id) => document.getElementById(id));
  const mark = () => {
    const atEnd = innerHeight + scrollY >= document.documentElement.scrollHeight - 4;
    const passed = sections.filter((section) => section.getBoundingClientRect().top < innerHeight * 0.35);
    const current = atEnd ? sections.at(-1) : (passed.at(-1) ?? sections[0]);
    for (const [id, link] of links) {
      if (id === current.id) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
  };
  addEventListener("scroll", mark, { passive: true });
  mark();
}
