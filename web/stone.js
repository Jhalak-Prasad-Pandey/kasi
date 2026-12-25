/*
 * Draws answers as streaks on a touchstone: gold above the line if right, red below it if wrong.
 */
const Stone = (() => {
  "use strict";

  const GOLDS = ["#e3b23c", "#efc250", "#cf9f33", "#e8b944"];
  const WRONG = "#f0654f";
  const CHALK = "#f1f3f2";
  const SIDE = 18; // free space at the left and right end, in pixels
  const RUBBING_TIME = 650; // milliseconds

  const pictures = new Map(); // canvas -> what it shows, for drawing it again after a resize
  const animations = new Map(); // canvas -> running animation frame

  /** A fixed number between 0 and 1 for each i, so that a stone always looks the same. */
  function grain(i) {
    const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
    return x - Math.floor(x);
  }

  /**
   * picture.streaks: true (right) or false (wrong) for each answer, in the order to draw them
   * picture.cut:     draw a chalk line after this many streaks, or null for no line
   * picture.dim:     whether the streaks after the line fade (they go to a person)
   * picture.slots:   room for this many streaks (default: as many as there are)
   */
  function draw(canvas, picture, shown = 1) {
    const { streaks, cut = null, dim = false, slots = streaks.length } = picture;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    const pen = canvas.getContext("2d");
    pen.scale(ratio, ratio);

    for (let i = 0; i < (width * height) / 700; i++) {
      pen.fillStyle = `rgb(255 255 255 / ${0.02 + 0.06 * grain(i)})`;
      pen.fillRect(width * grain(i + 0.3), height * grain(i + 0.6), 1.2, 1.2);
    }

    const step = (width - 2 * SIDE) / slots;
    const top = height > 150 ? 42 : 14; // the tall stone has words above the streaks
    const line = top + (height - top - 14) * 0.62;
    const last = Math.round(streaks.length * shown);
    const middle = (i) => SIDE + (i + 0.5) * step;

    pen.fillStyle = "rgb(241 243 242 / 0.28)";
    pen.fillRect(SIDE, line - 0.5, width - 2 * SIDE, 1);

    // Right and wrong streaks are equally thick: neither may look more common than it is.
    const thickness = Math.min(7, Math.max(1.2, step > 4 ? step * 0.8 : step));
    for (const right of [true, false]) {
      for (let i = 0; i < last; i++) {
        if (streaks[i] !== right) continue;
        const reach = 0.9 + 0.1 * grain(i);
        const length = right ? (line - top - 4) * reach : (height - 14 - line - 4) * reach;
        pen.globalAlpha = dim && cut !== null && i >= cut ? 0.3 : 0.82 + 0.18 * grain(i + 7);
        pen.fillStyle = right ? GOLDS[Math.floor(4 * grain(i + 3))] : WRONG;
        pen.fillRect(
          middle(i) - thickness / 2,
          right ? line - 4 - length : line + 4,
          thickness,
          length,
        );
      }
    }
    pen.globalAlpha = 1;
    if (cut !== null && shown === 1) {
      pen.fillStyle = CHALK;
      pen.fillRect(SIDE + cut * step - 1, 8, 2, height - 16);
    }
  }

  /** Show a picture. With `rub` the streaks appear from left to right. */
  function show(canvas, picture, rub = false) {
    pictures.set(canvas, picture);
    cancelAnimationFrame(animations.get(canvas));
    if (!rub || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      draw(canvas, picture);
      return;
    }
    const started = performance.now();
    const frame = (now) => {
      const time = Math.min(1, Math.max(0, (now - started) / RUBBING_TIME));
      draw(canvas, picture, 1 - (1 - time) ** 3);
      if (time < 1) animations.set(canvas, requestAnimationFrame(frame));
    };
    animations.set(canvas, requestAnimationFrame(frame));
  }

  /** The streak at this horizontal position of the pointer, or null. */
  function streakAt(canvas, clientX) {
    const { streaks } = pictures.get(canvas);
    const box = canvas.getBoundingClientRect();
    const i = Math.floor(((clientX - box.left - SIDE) / (box.width - 2 * SIDE)) * streaks.length);
    return i >= 0 && i < streaks.length ? i : null;
  }

  /** Where the chalk line stands, in pixels from the left edge. */
  function linePosition(canvas) {
    const { streaks, cut } = pictures.get(canvas);
    return SIDE + (cut / streaks.length) * (canvas.clientWidth - 2 * SIDE);
  }

  const onResize = new ResizeObserver((entries) => {
    for (const { target } of entries) if (pictures.has(target)) draw(target, pictures.get(target));
  });

  return {
    show(canvas, picture, rub) {
      if (!pictures.has(canvas)) onResize.observe(canvas);
      show(canvas, picture, rub);
    },
    streakAt,
    linePosition,
  };
})();
