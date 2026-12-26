import { useState } from 'react';
import AIChatConversationTemplate from './pages/ai-chat';
import WorkspaceFiles from './pages/workspace-files';
import Reports from './pages/reports';
import './dashboard.css';

type Page = 'AI Chat' | 'Workspace Files' | 'Reports' | 'Analytics' | 'Settings';

const pages: Page[] = [
  'AI Chat',
  'Workspace Files',
  'Reports',
  'Analytics',
  'Settings',
];

export default function App() {
  const [activePage, setActivePage] = useState<Page>('AI Chat');

  return (
    <div className="dashboard">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">AI</div>
          <div>
            <h2>Hybrid Agent</h2>
            <span>Automation Workspace</span>
          </div>
        </div>

        <p className="nav-label">WORKSPACE</p>

        <nav>
          {pages.map((page) => (
            <button
              key={page}
              className={`nav-item ${activePage === page ? 'active' : ''}`}
              onClick={() => setActivePage(page)}
            >
              <span className="nav-icon">
                {page === 'AI Chat' && '✦'}
                {page === 'Workspace Files' && '▤'}
                {page === 'Reports' && '▧'}
                {page === 'Analytics' && '▥'}
                {page === 'Settings' && '⚙'}
              </span>
              {page}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span className="status-dot" />
          <span>Agent Workspace</span>
          <small>API connected</small>
        </div>
      </aside>

      <main className="main-panel">
        {activePage === 'AI Chat' && <AIChatConversationTemplate />}
        {activePage === 'Workspace Files' && <WorkspaceFiles />}
        {activePage === 'Reports' && <Reports />}

        {activePage !== 'AI Chat' &&
          activePage !== 'Workspace Files' &&
          activePage !== 'Reports' && (
            <section className="placeholder-page">
              <span className="page-tag">HYBRID AI AGENT</span>
              <h1>{activePage}</h1>
              <p>This section is ready for integration with your Python agent.</p>
              <div className="placeholder-card">
                <h3>{activePage} module</h3>
                <p>Next, we'll connect this page to real workspace data.</p>
              </div>
            </section>
          )}
      </main>
    </div>
  );
}
