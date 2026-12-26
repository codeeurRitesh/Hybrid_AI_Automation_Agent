import { useEffect, useState } from 'react';

type FileResponse = {
  files: string[];
  count: number;
};

export default function WorkspaceFiles() {
  const [files, setFiles] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadFiles() {
    setLoading(true);
    setError('');

    try {
      const response = await fetch('http://127.0.0.1:8000/files');

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }

      const data: FileResponse = await response.json();
      setFiles(data.files);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load files');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadFiles();
  }, []);

  return (
    <section className="placeholder-page">
      <span className="page-tag">HYBRID AI AGENT</span>

      <div className="page-heading-row">
        <div>
          <h1>Workspace Files</h1>
          <p>Browse files available inside your agent workspace.</p>
        </div>

        <button className="nav-item" onClick={loadFiles}>
          ? Refresh
        </button>
      </div>

      <div className="placeholder-card">
        <h3>Workspace Overview</h3>
        <p>{files.length} files and resources detected</p>
      </div>

      {loading && <p>Loading workspace files...</p>}

      {error && (
        <div className="placeholder-card">
          <p>Could not load files: {error}</p>
        </div>
      )}

      {!loading && !error && (
        <div className="placeholder-card">
          <h3>Available Files</h3>

          {files.length === 0 ? (
            <p>No files found in the workspace.</p>
          ) : (
            <ul className="workspace-file-list">
              {files.map((file, index) => (
                <li key={`${file}-${index}`}>
                  <span>?</span>
                  <span>{file}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
