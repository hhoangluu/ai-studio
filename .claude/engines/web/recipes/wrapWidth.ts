/**
 * Narrowest wrap width, in ems, that always holds one glyph.
 *
 * One em covers the widest letter or CJK glyph of a normal face; the half
 * more covers symbols and emoji, which fall back to wider fonts.
 */
const MIN_WRAP_EMS = 1.5;

/**
 * A word-wrap width Phaser's advanced wrap can always satisfy.
 *
 * `useAdvancedWrap` THROWS — "wordWrapWidth < a single character" — when even
 * one letter does not fit, and the throw abandons the page half-built. Label
 * sizes have a readable floor while their boxes shrink with the screen, so a
 * viewport that is briefly a few pixels tall (a portal frame collapsing or
 * rotating) gets there. Below this width the text could not be read anyway;
 * what matters is that the page is whole and redraws on the next resize.
 *
 * @param width    Width the layout would like, in device pixels.
 * @param fontSize Rendered font size, in device pixels.
 */
export function safeWrapWidth(width: number, fontSize: number): number {
  return Math.max(1, width, Math.ceil(fontSize * MIN_WRAP_EMS));
}
