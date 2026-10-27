/**
 * Triggers a device vibration if supported.
 * @param pattern - Time in ms (e.g., 50) or array for patterns (e.g., [50, 50, 50])
 */
export function vibrate(pattern: number | number[] = 50): void {
  if (typeof window !== 'undefined' && 'vibrate' in navigator) {
    try {
      navigator.vibrate(pattern);
    } catch (e) {
      // Ignore errors on unsupported devices
    }
  }
}