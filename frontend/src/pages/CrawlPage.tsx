import React, { useState } from 'react';
import CrawlStatusPanel from '../components/CrawlStatusPanel';
import apiService from '../services/api';

const CrawlPage: React.FC = () => {
  const [seedText, setSeedText] = useState('https://example.com');
  const [maxDepth, setMaxDepth] = useState(1);
  const [maxPages, setMaxPages] = useState(10);
  const [jobId, setJobId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    const seedUrls = seedText.split(/\r?\n|,/).map((url) => url.trim()).filter(Boolean);
    if (seedUrls.length === 0) {
      setError('Enter at least one website URL.');
      return;
    }
    if (seedUrls.some((url) => !/^https?:\/\//i.test(url))) {
      setError('Every seed URL must start with http:// or https://.');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.startCrawl({ seed_urls: seedUrls, max_depth: maxDepth, max_pages: maxPages });
      setJobId(response.job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start crawl');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="mx-auto min-h-screen max-w-4xl px-4 py-10">
      <div className="rounded-lg bg-white p-6 shadow-md sm:p-8">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">Crawler</p>
        <h1 className="mt-2 text-3xl font-bold text-gray-900">Crawl a website</h1>
        <p className="mt-2 text-gray-600">Enter one or more seed URLs. The crawler stays within the seed domains and respects robots.txt.</p>

        <form onSubmit={handleSubmit} className="mt-8 space-y-5">
          <div>
            <label htmlFor="seed-urls" className="mb-2 block text-sm font-medium text-gray-700">Seed URLs</label>
            <textarea
              id="seed-urls"
              value={seedText}
              onChange={(event) => setSeedText(event.target.value)}
              rows={4}
              placeholder="https://example.com"
              className="w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              aria-describedby="seed-help"
            />
            <p id="seed-help" className="mt-1 text-xs text-gray-500">Use one URL per line or separate URLs with commas.</p>
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label htmlFor="max-depth" className="mb-2 block text-sm font-medium text-gray-700">Maximum depth</label>
              <input id="max-depth" type="number" min={1} max={5} value={maxDepth} onChange={(event) => setMaxDepth(Number(event.target.value))} className="w-full rounded-md border border-gray-300 px-3 py-2" />
            </div>
            <div>
              <label htmlFor="max-pages" className="mb-2 block text-sm font-medium text-gray-700">Maximum pages</label>
              <input id="max-pages" type="number" min={1} max={1000} value={maxPages} onChange={(event) => setMaxPages(Number(event.target.value))} className="w-full rounded-md border border-gray-300 px-3 py-2" />
            </div>
          </div>

          <button type="submit" disabled={loading} className="w-full rounded-md bg-blue-600 px-4 py-3 font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto">
            {loading ? 'Starting crawl…' : 'Start crawl'}
          </button>
          {error && <p className="text-sm text-red-700" role="alert">{error}</p>}
        </form>
      </div>

      {jobId !== null && <CrawlStatusPanel jobId={jobId} />}
    </main>
  );
};

export default CrawlPage;
