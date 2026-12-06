const canvas = document.getElementById("ambientRhythm");
const context = canvas.getContext("2d");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const pointer = { x: -1000, y: -1000 };
let width = 0;
let height = 0;
let elapsed = 0;
let previousFrame = null;
let animationId = null;
const collisions = new Map();

function resize() {
  width = window.innerWidth;
  height = window.innerHeight;
  const ratio = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  collisions.clear();
}

function draw() {
  context.clearRect(0, 0, width, height);
  const rowGap = width < 600 ? 62 : 82;
  const step = width < 600 ? 105 : 135;
  const travel = reducedMotion.matches ? 0 : elapsed * 0.045;
  const rows = Math.ceil(height / rowGap);

  for (let row = 0; row <= rows; row++) {
    const y = row * rowGap + rowGap / 2;
    const offset = (row % 3) * step / 3;
    const collision = collisions.get(row);
    context.fillStyle = "rgba(205, 178, 228, 0.13)";
    context.fillRect(0, y, width, 1);

    const firstColumn = Math.floor((-offset - travel) / step) - 2;
    const lastColumn = Math.ceil((width - offset - travel) / step) + 1;
    const columns = [];
    for (let column = firstColumn; column <= lastColumn; column++) columns.push(column);
    if (collision && !columns.includes(collision.column)) columns.push(collision.column);
    for (const column of columns) {
      let x = column * step + offset + travel;
      let drop = 0;
      let angle = 0;
      const variation = Math.abs(Math.sin(row * 1.4 + column * 2.3));
      const baseDuration = 30 + variation * 38;
      if (collision) {
        if (column === collision.column) {
          x = collision.x;
        } else if (column < collision.column) {
          const impactTime = collision.start +
            (collision.x - (column * step + offset + collision.travel) - baseDuration) / 0.045;
          if (elapsed >= impactTime) {
            const seconds = (elapsed - impactTime) / 1000;
            x = collision.x - baseDuration + 26 * (1 - Math.exp(-seconds * 2.5));
            drop = 55 * seconds + 240 * seconds * seconds;
            angle = 1.25 * (1 - Math.exp(-seconds * 3));
          }
        }
      }
      const distance = Math.hypot(x - pointer.x, y - pointer.y);
      const proximity = Math.max(0, 1 - distance / 180);
      const duration = baseDuration + proximity * 16;
      const opacity = 0.38 + proximity * 0.5;
      context.save();
      context.translate(x, y + drop);
      context.rotate(angle);
      context.fillStyle = row % 3 === 1
        ? `rgba(232, 177, 145, ${opacity})`
        : `rgba(191, 165, 237, ${opacity})`;
      context.fillRect(0, -3, duration, 6);
      context.beginPath();
      context.arc(0, 0, 4 + proximity * 2, 0, Math.PI * 2);
      context.fill();
      context.fillStyle = `rgba(248, 231, 239, ${opacity * 0.7})`;
      context.fillRect(duration - 1, -5, 2, 10);
      context.restore();
    }
  }
}

function tick(timestamp) {
  if (previousFrame !== null) elapsed += Math.min(timestamp - previousFrame, 50);
  previousFrame = timestamp;
  draw();
  animationId = requestAnimationFrame(tick);
}

function updateMotion() {
  if (animationId !== null) cancelAnimationFrame(animationId);
  animationId = null;
  previousFrame = null;
  if (document.hidden) return;
  if (reducedMotion.matches) draw();
  else animationId = requestAnimationFrame(tick);
}

window.addEventListener("resize", () => { resize(); draw(); });
window.addEventListener("pointermove", (event) => {
  if (!reducedMotion.matches) {
    pointer.x = event.clientX;
    pointer.y = event.clientY;
  }
}, { passive: true });
window.addEventListener("pointerdown", (event) => {
  if (reducedMotion.matches || event.button !== 0 ||
      event.target.closest("button, input, select, summary, a, .card, .profile-context, .bench-context, nav, .language")) return;
  const rowGap = width < 600 ? 62 : 82;
  const step = width < 600 ? 105 : 135;
  const row = Math.round((event.clientY - rowGap / 2) / rowGap);
  const y = row * rowGap + rowGap / 2;
  if (Math.abs(event.clientY - y) > 16 || row < 0) return;
  const offset = (row % 3) * step / 3;
  const existing = collisions.get(row);
  if (existing && event.clientX >= existing.x - 8 &&
      event.clientX <= existing.x + existing.duration + 20) {
    collisions.delete(row);
    return;
  }
  const travel = elapsed * 0.045;
  const column = Math.floor((event.clientX - offset - travel) / step);
  const x = column * step + offset + travel;
  const duration = 30 + Math.abs(Math.sin(row * 1.4 + column * 2.3)) * 38;
  if (event.clientX < x - 8 || event.clientX > x + duration + 12) return;
  collisions.set(row, { x, column, duration, travel, start: elapsed });
});
document.addEventListener("pointerleave", () => { pointer.x = -1000; pointer.y = -1000; });
document.addEventListener("visibilitychange", updateMotion);
reducedMotion.addEventListener("change", updateMotion);
resize();
updateMotion();
