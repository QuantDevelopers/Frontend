import { describe, expect, it } from 'vitest';
import { normalizePersianText } from './normalizePersian';

describe('normalizePersianText', () => {
  it('converts Arabic ي/ك and Arabic-Indic ٤/٥/٦ digits to Persian', () => {
    expect(normalizePersianText('شركت كيميا')).toBe('شرکت کیمیا');
    expect(normalizePersianText('ضريب ٤٥٦')).toBe('ضریب ۴۵۶');
  });

  it('leaves already normalized Persian text unchanged', () => {
    expect(normalizePersianText('اهرم ۱۴۰۵')).toBe('اهرم ۱۴۰۵');
  });
});
