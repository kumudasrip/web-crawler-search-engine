import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Header from './components/Header';
import HomePage from './pages/HomePage';
import SearchResultsPage from './pages/SearchResultsPage';
import AnalyticsPage from './pages/AnalyticsPage';
import CrawlPage from './pages/CrawlPage';
import PageDetailsPage from './pages/PageDetailsPage';
import './App.css';

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        <Header />
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/search" element={<SearchResultsPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/crawl" element={<CrawlPage />} />
          <Route path="/page/:pageId" element={<PageDetailsPage />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
