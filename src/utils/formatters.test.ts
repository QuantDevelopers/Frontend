import { describe, expect, it } from 'vitest';
import {
  formatBytes,
  formatCompact,
  formatCount,
  formatJalali,
  formatJalaliMonth,
  formatPercent,
  formatPrice,
  formatPriceChange,
  toIsoDay,
  toPersianDigits,
} from './formatters';

describe('formatters', () => {
  it('converts ASCII digits to Persian digits and handles empty/null', () => {
    expect(toPersianDigits(12345)).toBe('۱۲۳۴۵');
    expect(toPersianDigits('09:00:05')).toBe('۰۹:۰۰:۰۵');
    expect(toPersianDigits(null)).toBe('—');
    expect(toPersianDigits('')).toBe('—');
  });

  it('formats prices and counts with Persian thousands separators', () => {
    expect(formatPrice(12480)).toBe('۱۲٬۴۸۰');
    expect(formatPrice(undefined)).toBe('—');
    expect(formatCount(1000)).toBe('۱٬۰۰۰');
    expect(formatCount(null)).toBe('۰');
  });

  it('formats percentages and price changes with sign and color class', () => {
    expect(formatPercent(98.456, 1)).toBe('۹۸٫۵٪');
    expect(formatPercent(-2.5, 1)).toContain('−۲٫۵٪');
    expect(formatPriceChange(3.25).colorClass).toBe('text-emerald-600');
    expect(formatPriceChange(-1.5).colorClass).toBe('text-rose-600');
    expect(formatPriceChange(0).colorClass).toBe('text-slate-500');
    expect(formatPriceChange(null).text).toBe('—');
  });

  it('formats compact numbers and byte sizes', () => {
    expect(formatCompact(2_500_000_000)).toBe('۲٫۵ میلیارد');
    expect(formatCompact(1_200_000)).toBe('۱٫۲ میلیون');
    expect(formatBytes(1536)).toBe('۱٫۵ KB');
    expect(formatBytes(512)).toBe('۵۱۲ B');
  });

  it('normalizes ISO day strings and formats Jalali dates', () => {
    expect(toIsoDay('20240706')).toBe('2024-07-06');
    expect(toIsoDay('2024-07-06T10:00:00Z')).toBe('2024-07-06');
    expect(formatJalali('2023-03-21')).toBe('۱۴۰۲/۰۱/۰۱');
    expect(formatJalaliMonth('2023-03-21')).toBe('فروردین ۱۴۰۲');
    expect(formatJalali(null)).toBe('—');
  });
});
