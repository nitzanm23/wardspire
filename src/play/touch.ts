/**
 * WardSpire: touch controls for phones and tablets.
 *
 * A stick on the left moves, and four buttons on the right jump, attack, use the special and
 * dash. They don't send key presses: they keep what is held in window.wardspireTouch, and the
 * game reads it every step, as it reads held keys (python/src/wardspire/web.py). Menus need
 * nothing extra, since a tap on the canvas is a click there.
 */

export type Action =
  "left" | "right" | "up" | "down" | "jump" | "attack" | "special" | "dash";

export type TouchState = Record<Action, boolean> & { pause: boolean };

// How far the stick must lean, as a share of its reach, before it counts.
const DEAD_ZONE = 0.32;

/** A state with nothing held. */
export function emptyState(): TouchState {
  return {
    left: false,
    right: false,
    up: false,
    down: false,
    jump: false,
    attack: false,
    special: false,
    dash: false,
    pause: false,
  };
}

/**
 * The directions a stick holds, from how far it leans on each axis, between -1 and 1. Both
 * axes can count at once, so the stick moves diagonally in the arena.
 */
export function stickDirections(
  x: number,
  y: number,
): Pick<TouchState, "left" | "right" | "up" | "down"> {
  return {
    left: x < -DEAD_ZONE,
    right: x > DEAD_ZONE,
    up: y < -DEAD_ZONE,
    down: y > DEAD_ZONE,
  };
}

/** Wires the stick and the buttons to a state the game reads. */
export function startTouch(root: HTMLElement, state: TouchState): void {
  const stick = root.querySelector<HTMLElement>("[data-stick]")!;
  const knob = root.querySelector<HTMLElement>("[data-knob]")!;
  let stickPointer: number | null = null;

  const moveStick = (event: PointerEvent): void => {
    const box = stick.getBoundingClientRect();
    const reach = box.width / 2;
    let x = (event.clientX - box.left - reach) / reach;
    let y = (event.clientY - box.top - reach) / reach;
    const length = Math.hypot(x, y);
    if (length > 1) {
      x /= length;
      y /= length;
    }
    Object.assign(state, stickDirections(x, y));
    knob.style.transform = `translate(${x * reach * 0.6}px, ${y * reach * 0.6}px)`;
  };
  const releaseStick = (): void => {
    stickPointer = null;
    Object.assign(state, stickDirections(0, 0));
    knob.style.transform = "";
  };

  stick.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    stickPointer = event.pointerId;
    stick.setPointerCapture(event.pointerId);
    moveStick(event);
  });
  stick.addEventListener("pointermove", (event) => {
    if (event.pointerId === stickPointer) moveStick(event);
  });
  stick.addEventListener("pointerup", releaseStick);
  stick.addEventListener("pointercancel", releaseStick);

  for (const button of root.querySelectorAll<HTMLElement>("[data-hold]")) {
    const action = button.dataset.hold as Action;
    const press = (held: boolean) => (event: PointerEvent) => {
      event.preventDefault();
      state[action] = held;
      button.classList.toggle("held", held);
      if (held) button.setPointerCapture(event.pointerId);
    };
    button.addEventListener("pointerdown", press(true));
    button.addEventListener("pointerup", press(false));
    button.addEventListener("pointercancel", press(false));
  }
  root
    .querySelector<HTMLElement>("[data-pause]")!
    .addEventListener("click", () => {
      state.pause = true;
    });
  // A long press would open the browser's menu over the buttons.
  root.addEventListener("contextmenu", (event) => event.preventDefault());
}
