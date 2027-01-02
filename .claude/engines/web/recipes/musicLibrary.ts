/**
 * Fetches and decodes music tracks one at a time, and forgets them again.
 *
 * Two things it exists to keep apart from the scenes:
 *
 *  - **Lifetime.** Music loaded through a Phaser scene's own loader dies with
 *    the scene: a shutdown empties the loader and drops its listeners. A player
 *    who changed level before the music arrived had a download that never
 *    finished and never restarted, so no music for the whole session. Nothing
 *    here belongs to a scene; keep the instance on the game, not in a scene.
 *  - **Memory.** A track is under 1 MB on the wire and about 35 MB decoded.
 *    Release a finished one; it comes back from the HTTP cache.
 *
 * With Phaser: `fetch` is `fetch(url).then(r => r.arrayBuffer())` (reject when
 * `!r.ok`), `decode` is the sound context's `decodeAudioData`, `store` and
 * `drop` are `game.cache.audio.add(key, buffer)` and `.remove(key)`.
 *
 * No Phaser import: which failure is retried is the part worth testing.
 */

/** What the library needs from the browser and the engine. */
export interface MusicLibraryDeps<Buffer> {
  /** Get the encoded file. A rejection means "not now" and may be retried. */
  fetch(key: string): Promise<ArrayBuffer>;
  /** Decode it. A rejection means this device cannot play it, ever. */
  decode(data: ArrayBuffer): Promise<Buffer>;
  /** Make a decoded track playable under `key`. */
  store(key: string, buffer: Buffer): void;
  /** Undo `store`. */
  drop(key: string): void;
}

export class MusicLibrary<Buffer> {
  private readonly ready = new Set<string>();
  private readonly broken = new Set<string>();
  private readonly loading = new Map<string, Promise<boolean>>();

  private readonly deps: MusicLibraryDeps<Buffer>;

  constructor(deps: MusicLibraryDeps<Buffer>) {
    this.deps = deps;
  }

  /** Whether `key` can be played right now. */
  has(key: string): boolean {
    return this.ready.has(key);
  }

  /**
   * Whether this device failed to decode `key`. Such a track is never fetched
   * again: it would cost the player the same megabyte for the same failure.
   */
  isBroken(key: string): boolean {
    return this.broken.has(key);
  }

  /**
   * Get `key` ready to play. Resolves whether it is; never rejects.
   *
   * Calls that overlap share one download. After a failed DOWNLOAD the next
   * call tries again.
   */
  ensure(key: string): Promise<boolean> {
    if (this.ready.has(key)) return Promise.resolve(true);
    if (this.broken.has(key)) return Promise.resolve(false);
    let pending = this.loading.get(key);
    if (!pending) {
      pending = this.load(key).finally(() => this.loading.delete(key));
      this.loading.set(key, pending);
    }
    return pending;
  }

  /** Free a track's memory. Does nothing for one that is not held. */
  release(key: string): void {
    if (this.ready.delete(key)) this.deps.drop(key);
  }

  private async load(key: string): Promise<boolean> {
    let data: ArrayBuffer;
    try {
      data = await this.deps.fetch(key);
    } catch (error) {
      console.warn(`Music track "${key}" failed to load; continuing without it.`, error);
      return false;
    }
    try {
      this.deps.store(key, await this.deps.decode(data));
    } catch (error) {
      console.warn(`Music track "${key}" cannot be decoded on this device.`, error);
      this.broken.add(key);
      return false;
    }
    this.ready.add(key);
    return true;
  }
}

/**
 * The track after `current` that can be played, wrapping round.
 *
 * `null` for `current` starts from the top. Returns `current` itself when it is
 * the only one left, and `null` when none is.
 */
export function nextTrack<Key extends string>(
  playlist: readonly Key[],
  current: Key | null,
  isBroken: (key: Key) => boolean,
): Key | null {
  const start = current === null ? 0 : playlist.indexOf(current) + 1;
  for (let i = 0; i < playlist.length; i += 1) {
    const key = playlist[(start + i) % playlist.length];
    if (!isBroken(key)) return key;
  }
  return null;
}
