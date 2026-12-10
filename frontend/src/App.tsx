import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { HomePage } from './pages/HomePage';
import { ExplorePage } from './pages/ExplorePage';
import { ComparePage } from './pages/ComparePage';
import { MarketIntelligencePage } from './pages/MarketIntelligencePage';
import { RiskAnalysisPage } from './pages/RiskAnalysisPage';
import { ResultsPage } from './pages/ResultsPage';
import { ReportsPage } from './pages/ReportsPage';
import { SettingsPage } from './pages/SettingsPage';

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/explore" element={<ExplorePage />} />
          <Route path="/analyze" element={<ExplorePage />} />
          <Route path="/compare" element={<ComparePage />} />
          <Route path="/dashboard" element={<HomePage />} />
          <Route path="/market" element={<MarketIntelligencePage />} />
          <Route path="/risk" element={<RiskAnalysisPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/report/:analysisId" element={<ResultsPage />} />
          <Route path="/results" element={<ResultsPage />} />
          <Route path="/results/:analysisId" element={<ResultsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
