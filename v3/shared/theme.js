/* Day/night theme toggle shared by the v3 app and its design system page */
// Same key the inline script in each page's <head> reads, so the page paints in the right theme from the start
const NIGHT_STORAGE_KEY = "pest_v3_noche";
const THEME_COLORS = { day: "#fdf7fa", night: "#0d0a18" };

const is_night_mode = () => document.documentElement.classList.contains("night");

function toggle_night_mode() {
  const night = document.documentElement.classList.toggle("night");
  localStorage.setItem(NIGHT_STORAGE_KEY, night ? "1" : "0");
  paint_night_buttons();
  document.dispatchEvent(new Event("themechange"));
}

function paint_night_buttons() {
  const night = is_night_mode();
  document.querySelectorAll("[data-night-toggle]").forEach((button) => {
    button.innerHTML = night ? ICONS.sun : ICONS.moon;
    button.title = night ? "Modo día" : "Modo noche";
  });
  document.querySelector('meta[name="theme-color"]').content = night ? THEME_COLORS.night : THEME_COLORS.day;
}

document.addEventListener("click", (event) => {
  if (event.target.closest("[data-night-toggle]")) toggle_night_mode();
});
paint_night_buttons();
