import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { PageContent } from '../types';
import apiService from '../services/api';

const PageDetailsPage: React.FC = () => {
  const { pageId } = useParams<{ pageId: string }>();
  const [page, setPage] = useState<PageContent | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadPage = async () => {
      if (!pageId) return;
      try {
        setLoading(true);
        setError(null);
        setPage(await apiService.getPage(Number(pageId)));
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load page');
      } finally {
        setLoading(false);
      }
    };
    loadPage();
  }, [pageId]);

  return (
    <main className="mx-auto min-h-screen max-w-4xl px-4 py-10">
      <Link to="/" className="text-sm font-medium text-blue-600 hover:underline">← Back to search</Link>
      {loading && <p className="mt-8 text-gray-600" role="status">Loading page…</p>}
      {error && <p className="mt-8 rounded-md bg-red-50 p-4 text-red-700" role="alert">{error}</p>}
      {page && (
        <article className="mt-8 rounded-lg bg-white p-6 shadow-md sm:p-10">
          <h1 className="text-3xl font-bold text-gray-900">{page.title || 'Untitled page'}</h1>
          <a href={page.url} target="_blank" rel="noreferrer" className="mt-3 block break-all text-sm text-blue-600 hover:underline">{page.url}</a>
          <div className="mt-4 flex flex-wrap gap-4 text-xs text-gray-500">
            <span>HTTP {page.http_status ?? 'unknown'}</span>
            <span>Crawled {new Date(page.crawl_time).toLocaleString()}</span>
          </div>
          <div className="mt-8 whitespace-pre-wrap break-words leading-7 text-gray-800">{page.content}</div>
        </article>
      )}
    </main>
  );
};

export default PageDetailsPage;
