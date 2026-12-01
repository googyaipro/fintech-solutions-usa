try {
  const storedScheme = localStorage.getItem("color-scheme");
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta && (storedScheme === "light" || storedScheme === "dark")) {
    meta.setAttribute("content", storedScheme);
  }
} catch {
  // Ignore blocked storage access; page falls back cleanly to system color-scheme.
}
