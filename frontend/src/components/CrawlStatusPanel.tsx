import React, { useEffect, useState } from 'react';
import { CrawlStatus } from '../types';
import apiService from '../services/api';

interface CrawlStatusPanelProps {
  jobId: number;
}

const CrawlStatusPanel: React.FC<CrawlStatusPanelProps> = ({ jobId }) => {
  const [status, setStatus] = useState<CrawlStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    let active = true;
    const loadStatus = async () => {
      try {
        const nextStatus = await apiService.getCrawlStatus(jobId);
        if (active) {
          setStatus(nextStatus);
          setError(null);
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load crawl status');
      }
    };

    loadStatus();
    const interval = setInterval(() => {
      if (status?.status === 'completed' || status?.status === 'failed' || status?.status === 'cancelled') return;
      loadStatus();
    }, 3000);

    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [jobId, status?.status]);

  const handleCancel = async () => {
    try {
      setCancelling(true);
      await apiService.cancelCrawl(jobId);
      const updated = await apiService.getCrawlStatus(jobId);
      setStatus(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to cancel crawl');
    } finally {
      setCancelling(false);
    }
  };

  const progress = status ? Math.min(100, (status.crawled_count / Math.max(status.max_pages, 1)) * 100) : 0;
  const activeJob = status?.status === 'running' || status?.status === 'pending';

  return (
    <section className="mt-8 rounded-lg border border-blue-100 bg-blue-50 p-6" aria-live="polite">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">Crawl job #{jobId}</h2>
          <p className="mt-1 text-sm text-gray-600">{status ? `Status: ${status.status}` : 'Loading status...'}</p>
          {status && status.attempt_count > 0 && (
            <p className="mt-1 text-xs text-gray-500">Worker attempt {status.attempt_count}</p>
          )}
        </div>
        {activeJob && (
          <button
            type="button"
            onClick={handleCancel}
            disabled={cancelling || status?.cancel_requested}
            className="rounded-md border border-red-300 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {cancelling || status?.cancel_requested ? 'Cancelling…' : 'Cancel crawl'}
          </button>
        )}
      </div>

      <div className="mt-5 h-3 overflow-hidden rounded-full bg-white" role="progressbar" aria-valuenow={Math.round(progress)} aria-valuemin={0} aria-valuemax={100}>
        <div className="h-full rounded-full bg-blue-600 transition-all" style={{ width: `${progress}%` }} />
      </div>
      {status && (
        <div className="mt-4 grid grid-cols-2 gap-3 text-sm text-gray-700 sm:grid-cols-4">
          <span>Discovered: <strong>{status.discovered_count}</strong></span>
          <span>Crawled: <strong>{status.crawled_count}</strong></span>
          <span>Failed: <strong>{status.failed_count}</strong></span>
          <span>Limit: <strong>{status.max_pages}</strong></span>
        </div>
      )}
      {status?.last_error && <p className="mt-4 text-sm text-red-700" role="alert">{status.last_error}</p>}
      {error && <p className="mt-4 text-sm text-red-700" role="alert">{error}</p>}
    </section>
  );
};

export default CrawlStatusPanel;
