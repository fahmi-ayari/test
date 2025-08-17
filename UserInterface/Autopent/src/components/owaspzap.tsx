import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import '../styles/quickscan.css';
import TopRightButtons from "./rightbutton";

const QuickScanPage = () => {
  const [target, setTarget] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const navigate = useNavigate();

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  const handleNavigation = (path: string) => {
    navigate(path);
  };

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg('');
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:5000/scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target }),
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.error || 'Scan failed');
      }

      // Handle file.html download
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'report.html';
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);

    } catch (error) {
      console.error('Scan error:', error);
      setErrorMsg(error instanceof Error ? error.message : 'Scan failed');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="app-container">
      <TopRightButtons />
      <div className={`sidebar ${sidebarOpen ? 'open' : 'closed'}`}>
        <div className="sidebar-header">
          <h3>History</h3>
        </div>
        <nav className="sidebar-nav">
          <button className="nav-option" onClick={() => handleNavigation('/quickscan')}>
            NewChat
          </button>
        </nav>
      </div>

      <main className="main-content">
        <button className="sidebar-toggle" onClick={toggleSidebar}>
          {sidebarOpen ? '◄' : '►'}
        </button>

        <div className="centered-form">
          <h1 className="scan-title">Start Scanning</h1>

          <form onSubmit={handleScan} className="scan-form">
            <div className="input-container">
              <input
                type="text"
                value={target}
                onChange={(e) => setTarget(e.target.value)}
                placeholder="Enter target IP/Domain"
                required
              />
              <button type="submit" disabled={isLoading}>
                {isLoading ? (
                  <>
                    <span className="spinner"></span>
                    Scanning...
                  </>
                ) : (
                  'Start Scan'
                )}
              </button>
            </div>
          </form>

          {errorMsg && (
            <div className="error-message" style={{ color: 'red', marginTop: '1rem' }}>
              {errorMsg}
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default QuickScanPage;
