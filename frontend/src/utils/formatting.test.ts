import { describe, expect, it } from 'vitest';
import { formatNumber, sanitizeUrl, truncateText } from './formatting';

describe('formatting helpers', () => {
  it('formats numbers using the application locale', () => {
    expect(formatNumber(1234567)).toBe('1,234,567');
  });

  it('truncates long text and preserves short text', () => {
    expect(truncateText('short', 10)).toBe('short');
    expect(truncateText('abcdefghijk', 5)).toBe('abcde...');
  });

  it('returns a hostname for valid URLs and preserves invalid input', () => {
    expect(sanitizeUrl('https://example.com/path')).toBe('example.com');
    expect(sanitizeUrl('not a URL')).toBe('not a URL');
  });
});
