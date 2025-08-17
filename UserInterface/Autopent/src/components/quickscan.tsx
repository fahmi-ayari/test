import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import '../styles/quickscan.css';
import TopRightButtons from "./rightbutton";

interface ScanResult {
  section: string;
  content: string;
  port?: string;
  done?: boolean;
}

const QuickScanPage = () => {
  const [target, setTarget] = useState('');
  const [scanResults, setScanResults] = useState<ScanResult[]>([]);
  const [displayedResults, setDisplayedResults] = useState<ScanResult[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [isTyping, setIsTyping] = useState(false);
  const [sessionId, setSessionId] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const navigate = useNavigate();
  const resultsEndRef = useRef<HTMLDivElement>(null);

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  const handleNavigation = (path: string) => {
    navigate(path);
  };

  // Scroll to bottom of results
  useEffect(() => {
    resultsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [displayedResults]);

  // Typewriter effect for results (UNCHANGED)
  useEffect(() => {
    if (scanResults.length > 0 && displayedResults.length < scanResults.length) {
      setIsTyping(true);
      const timer = setTimeout(() => {
        setDisplayedResults(scanResults.slice(0, displayedResults.length + 1));
        setIsTyping(displayedResults.length + 1 < scanResults.length);
      }, 20);

      return () => clearTimeout(timer);
    }
  }, [scanResults, displayedResults]);

  // Polling results based on sessionId (UPDATED)
  useEffect(() => {
    if (!sessionId) return;

    setErrorMsg('');
    setIsLoading(true);

    const interval = setInterval(async () => {
      try {
        const res = await fetch(`http://localhost:5000/get-results?session_id=${sessionId}`);
        const data = await res.json();

        if (res.ok && data.status === 'success') {
          setScanResults(data.results || []);
          if (data.complete) {
            clearInterval(interval);
            setIsLoading(false);
          }
        } else {
          clearInterval(interval);
          setIsLoading(false);
          setErrorMsg(data.message || 'Failed to get results');
        }
      } catch {
        clearInterval(interval);
        setIsLoading(false);
        setErrorMsg('Error fetching results');
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [sessionId]);

  // Keep your existing formatContent function UNCHANGED
  const formatContent = (content: string) => {
    return content.split('\n\n').map((paragraph, i) => {
      if (!paragraph.trim()) return null;

      if (paragraph.startsWith('## ')) {
        return (
          <h4 key={i} className="section-header">
            {paragraph.substring(3)}
          </h4>
        );
      }

      if (paragraph.startsWith('* ')) {
        const items = paragraph.split('\n* ');
        return (
          <ul key={i} className="bullet-list">
            {items.map((item, j) => (
              <li key={j} className="bullet-point">
                {item.replace('* ', '')}
              </li>
            ))}
          </ul>
        );
      }

      if (paragraph.match(/^\d+\.\s/)) {
        const items = paragraph.split('\n');
        return (
          <ol key={i} className="numbered-list">
            {items.map((item, j) => (
              <li key={j} className="numbered-point">
                {item.replace(/^\d+\.\s/, '')}
              </li>
            ))}
          </ol>
        );
      }

      if (paragraph.startsWith('```') && paragraph.endsWith('```')) {
        return (
          <pre key={i} className="code-block">
            <code>{paragraph.slice(3, -3)}</code>
          </pre>
        );
      }

      const lines = paragraph.split('\n');
      return (
        <div key={i} className="paragraph">
          {lines.map((line, j) => (
            <React.Fragment key={j}>
              {j > 0 && <br />}
              {line}
            </React.Fragment>
          ))}
        </div>
      );
    });
  };

  // Updated handleScan: just start scan, store sessionId, reset states (MINIMAL changes)
  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg('');
    setIsLoading(true);
    setScanResults([]);
    setDisplayedResults([]);
    setSessionId('');

    try {
      const response = await fetch('http://localhost:5000/quickscan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target }),
      });

      const responseData = await response.json();

      if (!response.ok) {
        throw new Error(responseData.message || 'Scan failed');
      }

      if (responseData.status === 'started' && responseData.session_id) {
        setSessionId(responseData.session_id);
        // Polling useEffect triggers automatically on sessionId change
      } else {
        throw new Error('Unexpected response from server');
      }
    } catch (error) {
      console.error('Scan error:', error);
      setErrorMsg(error instanceof Error ? error.message : 'Scan failed');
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
              <button type="submit" disabled={isLoading || isTyping}>
                {isLoading ? (
                  <>
                    <span className="spinner"></span>
                    Scanning...
                  </>
                ) : isTyping ? (
                  'Receiving results...'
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

          {(displayedResults.length > 0 || isLoading) && (
            <div className="chat-container">
              <div className="chat-header">
                <h3>Scan Results</h3>
              </div>
              <div className="chat-messages">
                {displayedResults.map((result, index) => (
                  <div key={index} className={`result-section ${result.section}`}>
                    {result.section === 'nmap_raw' && (
                      <h4 className="section-header">Nmap Results</h4>
                    )}
                    {result.section === 'nmap_analysis' && (
                      <h4 className="section-header">Analysis</h4>
                    )}
                    {result.section === 'nikto_raw' && result.port && (
                      <h4 className="section-header">Nikto Results (Port {result.port})</h4>
                    )}

                    <div className="message-content">{formatContent(result.content)}</div>
                  </div>
                ))}

                {isTyping && (
                  <div className="typing-indicator">
                    Receiving results
                    <div className="typing-dots">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                  </div>
                )}
                <div ref={resultsEndRef} />
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default QuickScanPage;
