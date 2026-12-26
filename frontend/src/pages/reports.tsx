import { useEffect, useState } from 'react';

type Report = {
  name: string;
  path: string;
  type: string;
  size_kb: number;
};

type ReportResult = {
  status: string;
  report_path: string;
  sheets: string[];
  revenue: number;
  profit: number;
  profit_margin_percent: number;
};

export default function Reports() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<ReportResult | null>(null);

  async function loadReports() {
    setLoading(true);
    setError('');

    try {
      const response = await fetch('http://127.0.0.1:8000/reports');

      if (!response.ok) {
        throw new Error('Failed to fetch reports');
      }

      const data = await response.json();
      setReports(data.reports);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }

  async function generateReport() {
    setGenerating(true);
    setError('');

    try {
      const response = await fetch(
        'http://127.0.0.1:8000/reports/generate',
        { method: 'POST' }
      );

      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || 'Report generation failed');
      }

      const data: ReportResult = await response.json();
      setResult(data);
      await loadReports();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setGenerating(false);
    }
  }

  useEffect(() => {
    loadReports();
  }, []);

  const formatCurrency = (value: number) =>
    new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0,
    }).format(value);

  return (
    <section className="placeholder-page reports-page">
      <span className="page-tag">HYBRID AI AGENT / REPORT CENTER</span>

      <div className="page-heading-row">
        <div>
          <h1>Business Reports</h1>
          <p>Generate and manage reports from your business datasets.</p>
        </div>

        <button
          className="report-generate-btn"
          onClick={generateReport}
          disabled={generating}
        >
          {generating ? 'Generating...' : 'Generate E-commerce Report'}
        </button>
      </div>

      {error && <div className="report-error">{error}</div>}

      {result && (
        <>
          <div className="report-success">
            Report generated successfully · {result.sheets.length} worksheets
          </div>

          <div className="report-metrics">
            <div className="report-metric-card">
              <span>Total Revenue</span>
              <h2>{formatCurrency(result.revenue)}</h2>
            </div>

            <div className="report-metric-card">
              <span>Total Profit</span>
              <h2>{formatCurrency(result.profit)}</h2>
            </div>

            <div className="report-metric-card">
              <span>Profit Margin</span>
              <h2>{result.profit_margin_percent}%</h2>
            </div>
          </div>

          <div className="placeholder-card">
            <h3>Workbook Contents</h3>
            <ul className="workspace-file-list">
              {result.sheets.map((sheet) => (
                <li key={sheet}>
                  <span>?</span>
                  <span>{sheet}</span>
                </li>
              ))}
            </ul>
            <p className="report-path">{result.report_path}</p>
          </div>
        </>
      )}

      <div className="placeholder-card">
        <div className="page-heading-row">
          <div>
            <h3>Existing Reports</h3>
            <p>Reports currently stored in your reports directory.</p>
          </div>

          <button className="nav-item" onClick={loadReports}>
            Refresh
          </button>
        </div>

        {loading && <p>Loading reports...</p>}

        {!loading && reports.length === 0 && (
          <p>No reports found.</p>
        )}

        {!loading && reports.length > 0 && (
          <ul className="workspace-file-list">
            {reports.map((report) => (
              <li key={report.path}>
                <span>?</span>
                <div>
                  <strong>{report.name}</strong>
                  <p>{report.type.toUpperCase()} · {report.size_kb} KB</p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
