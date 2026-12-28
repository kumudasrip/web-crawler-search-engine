import { SearchResponse, PageContent, Analytics, CrawlStatus, CrawlRequest, CrawlResponse, CrawlerMetrics, CancelCrawlResponse, SearchMode } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
const CRAWL_API_KEY = import.meta.env.VITE_CRAWL_API_KEY;

class ApiService {
  private crawlHeaders(): Record<string, string> {
    return CRAWL_API_KEY
      ? { 'Content-Type': 'application/json', 'X-API-Key': CRAWL_API_KEY }
      : { 'Content-Type': 'application/json' };
  }

  async search(query: string, limit: number = 10, offset: number = 0, mode: SearchMode = 'and'): Promise<SearchResponse> {
    const params = new URLSearchParams({
      q: query,
      limit: limit.toString(),
      offset: offset.toString(),
      mode,
    });

    const response = await fetch(`${API_BASE_URL}/search?${params}`, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });

    if (!response.ok) {
      throw new Error(`Search failed: ${response.statusText}`);
    }

    return response.json();
  }

  async getPage(pageId: number): Promise<PageContent> {
    const response = await fetch(`${API_BASE_URL}/page/${pageId}`, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch page: ${response.statusText}`);
    }

    return response.json();
  }

  async getAnalytics(): Promise<Analytics> {
    const response = await fetch(`${API_BASE_URL}/analytics`, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch analytics: ${response.statusText}`);
    }

    return response.json();
  }

  async getCrawlStatus(jobId: number): Promise<CrawlStatus> {
    const response = await fetch(`${API_BASE_URL}/crawl/status/${jobId}`, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch crawl status: ${response.statusText}`);
    }

    return response.json();
  }

  async getCrawlerMetrics(): Promise<CrawlerMetrics> {
    const response = await fetch(`${API_BASE_URL}/crawler/metrics`, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch crawler metrics: ${response.statusText}`);
    }

    return response.json();
  }

  async startCrawl(request: CrawlRequest): Promise<CrawlResponse> {
    const response = await fetch(`${API_BASE_URL}/crawl`, {
      method: 'POST',
      headers: this.crawlHeaders(),
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(`Crawl failed: ${response.statusText}`);
    }

    return response.json();
  }

  async cancelCrawl(jobId: number): Promise<CancelCrawlResponse> {
    const response = await fetch(`${API_BASE_URL}/crawl/${jobId}/cancel`, {
      method: 'POST',
      headers: this.crawlHeaders(),
    });

    if (!response.ok) {
      throw new Error(await this.getErrorMessage(response, 'Failed to cancel crawl'));
    }

    return response.json();
  }

  private async getErrorMessage(response: Response, fallback: string): Promise<string> {
    try {
      const body = await response.json();
      return body.error?.message || fallback;
    } catch {
      return fallback;
    }
  }
}

export default new ApiService();
