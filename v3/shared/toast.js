/* Short floating notice at the bottom of the screen, shared by the app and the design system page */
function show_toast(message) {
  const toast = document.querySelector("#toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toast.hide_timer);
  toast.hide_timer = setTimeout(() => toast.classList.remove("show"), 1600);
}
