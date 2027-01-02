/**
 * Keeps a game's sound alive when the browser refuses to restart it.
 *
 * A phone call, another app's audio or the lock screen leaves the AudioContext
 * `interrupted` or `suspended`. Until that is over `resume()` REJECTS with an
 * `InvalidStateError`: "Cannot resume an interrupted AudioContext" on Chrome,
 * "Failed to start the audio device" on Safari. Phaser (3.90 and 4.2.1) handles
 * neither consequence:
 *
 *  - its sound manager calls `resume()` on EVERY FRAME while the context is down
 *    and ignores the promise, so each refusal is an unhandled rejection;
 *  - its first-touch unlock removes its own listeners on a refusal and never
 *    unlocks, which leaves the game silent for the rest of the session.
 *
 * Both go through `context.resume`, so that is the one thing replaced. A refusal
 * settles quietly, and the browser is asked again only after a pause, or at once
 * when the player touches the game. Any other error is still reported.
 *
 * Phaser: call once, right after `new Phaser.Game(...)`:
 *
 *   if (game.sound instanceof Phaser.Sound.WebAudioSoundManager) {
 *     const release = installAudioResumeGuard(game.sound.context);
 *     game.events.once(Phaser.Core.Events.DESTROY, release);
 *   }
 *
 * Own Web Audio code: call once, right after creating the context.
 */

/** The part of an `AudioContext` this needs. */
export interface ResumableContext {
  readonly state: string;
  resume(): Promise<void>;
}

/** Pause before asking again after a refusal. Interruptions last seconds. */
const RETRY_MS = 1000;

/** Page events that count as the player touching the game. */
const GESTURES = ['pointerdown', 'pointerup', 'touchend', 'keydown'] as const;

/** The browser's "not now", as opposed to a real fault. */
function isRefusal(error: unknown): boolean {
  return (error as { name?: unknown } | null)?.name === 'InvalidStateError';
}

export class AudioResumeGuard {
  private readonly nativeResume: () => Promise<void>;
  /** Time before which the browser is not asked again. */
  private retryAt = -Infinity;
  private readonly context: ResumableContext;
  private readonly retryMs: number;
  private readonly now: () => number;

  /**
   * Takes over `context.resume`.
   *
   * @param retryMs How long to leave the browser alone after a refusal.
   * @param now     Clock, in ms.
   */
  constructor(
    context: ResumableContext,
    retryMs: number = RETRY_MS,
    now: () => number = () => performance.now(),
  ) {
    this.context = context;
    this.retryMs = retryMs;
    this.now = now;
    this.nativeResume = context.resume.bind(context);
    context.resume = () => this.resume();
  }

  /** Ask again right now, ignoring the pause. Call from a user gesture. */
  retryNow(): void {
    this.retryAt = -Infinity;
    if (this.context.state === 'running' || this.context.state === 'closed') return;
    void this.resume();
  }

  private async resume(): Promise<void> {
    if (this.now() < this.retryAt) return;
    try {
      // Called before any `await`, so a gesture is still on the stack.
      await this.nativeResume();
    } catch (error) {
      if (!isRefusal(error)) throw error;
      this.retryAt = this.now() + this.retryMs;
    }
  }
}

/**
 * Guards `context` and asks for sound again on every touch or key.
 *
 * @returns Removes the listeners.
 */
export function installAudioResumeGuard(
  context: ResumableContext,
  target: EventTarget = window,
): () => void {
  const guard = new AudioResumeGuard(context);
  const retry = (): void => guard.retryNow();
  // Capture, so this runs before Phaser's own unlock listeners on the body.
  for (const name of GESTURES) target.addEventListener(name, retry, { capture: true, passive: true });
  return () => {
    for (const name of GESTURES) target.removeEventListener(name, retry, { capture: true });
  };
}
