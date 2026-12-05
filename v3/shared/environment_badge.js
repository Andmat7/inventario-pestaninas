/* Strip at the top of every page that says which environment it talks to, so local, dev and prod never get mixed up */
const ENVIRONMENT_BADGES = {
  local: { label: "LOCAL · pruebas en tu computador", background: "#6b6478", color: "#ffffff" },
  dev: { label: "DEV · pruebas en AWS", background: "#f5b400", color: "#2a2000" },
  prod: { label: "PRODUCCIÓN · datos reales", background: "#c62828", color: "#ffffff" },
};

async function show_environment_badge() {
  // Without a server the strip stays hidden: the page is then offline and the app shows its own errors
  const stage = await read_stage().catch(() => null);
  const badge_style = ENVIRONMENT_BADGES[stage];
  if (!badge_style) return;
  const strip = document.createElement("div");
  strip.textContent = badge_style.label;
  Object.assign(strip.style, {
    background: badge_style.background,
    color: badge_style.color,
    textAlign: "center",
    fontSize: "12px",
    fontWeight: "700",
    letterSpacing: ".06em",
    padding: "4px 8px",
  });
  document.body.prepend(strip);
}

async function read_stage() {
  const response = await fetch("/api/health");
  return (await response.json()).stage;
}

show_environment_badge();
