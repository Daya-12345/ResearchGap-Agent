/**
 * Date and time formatting utilities.
 *
 * Ensures all API timestamps are parsed as UTC instants (even if SQLite omitted the 'Z' suffix)
 * and formatted accurately according to the user's browser local timezone.
 *
 * No manual hour adjustments or hardcoded timezones.
 */

export function parseApiDate(dateStr: string | Date | null | undefined): Date | null {
  if (!dateStr) return null;
  if (dateStr instanceof Date) return isNaN(dateStr.getTime()) ? null : dateStr;

  let s = String(dateStr).trim();
  if (!s) return null;

  // If the ISO string lacks timezone information (no trailing 'Z' and no [+-]HH:MM offset)
  // we append 'Z' because all backend timestamps are created via datetime.now(timezone.utc).
  if (!s.endsWith('Z') && !/[+-]\d{2}(?::?\d{2})?$/.test(s)) {
    s += 'Z';
  }

  const d = new Date(s);
  return isNaN(d.getTime()) ? null : d;
}

/**
 * Format date & time in the user's local timezone.
 * Example: "Sep 15, 2026, 05:35 PM" (in local time)
 */
export function formatDateTime(
  dateStr: string | Date | null | undefined,
  options?: Intl.DateTimeFormatOptions
): string {
  const d = parseApiDate(dateStr);
  if (!d) return 'N/A';

  const defaultOptions: Intl.DateTimeFormatOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    ...options,
  };

  return d.toLocaleString(undefined, defaultOptions);
}

/**
 * Format date only in the user's local timezone.
 * Example: "Sep 15, 2026"
 */
export function formatDate(
  dateStr: string | Date | null | undefined,
  options?: Intl.DateTimeFormatOptions
): string {
  const d = parseApiDate(dateStr);
  if (!d) return 'N/A';

  const defaultOptions: Intl.DateTimeFormatOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    ...options,
  };

  return d.toLocaleDateString(undefined, defaultOptions);
}
