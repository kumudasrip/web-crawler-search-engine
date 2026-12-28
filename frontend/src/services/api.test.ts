import { afterEach, describe, expect, it, vi } from 'vitest';
import apiService from './api';

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('api service', () => {
  it('sends the selected search mode and pagination parameters', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ query: 'crawler', results: [] }), { status: 200 }),
    );
    vi.stubGlobal('fetch', fetchMock);

    await apiService.search('crawler', 5, 10, 'or');

    const [requestUrl, request] = fetchMock.mock.calls[0];
    expect(requestUrl).toContain('/search?q=crawler&limit=5&offset=10&mode=or');
    expect(request.method).toBe('GET');
  });

  it('posts a crawl request and returns the queued job response', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ job_id: 7, status: 'pending', message: 'queued' }), { status: 200 }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const response = await apiService.startCrawl({
      seed_urls: ['https://example.com'],
      max_depth: 1,
      max_pages: 10,
    });

    expect(response.status).toBe('pending');
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      seed_urls: ['https://example.com'],
      max_depth: 1,
      max_pages: 10,
    });
  });

  it('uses the API error envelope for cancellation failures', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ error: { message: 'Crawl is already completed' } }), { status: 409 }),
      ),
    );

    await expect(apiService.cancelCrawl(7)).rejects.toThrow('Crawl is already completed');
  });
});
