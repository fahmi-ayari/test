import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import "../styles/PentesterInterface.css";
import TopRightButtons from "./rightbutton" 

const PentesterInterface = () => {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const navigate = useNavigate();

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  const handleNavigation = (path: string) => {
    navigate(path);
  };

  return (

    
    <div className="sidebar-page">
        <TopRightButtons />
      {/* Sidebar */}
      <div className='welcome'>AutoPent AI Agent</div>
      
      <div className={`sidebar ${sidebarOpen ? 'open' : 'closed'}`}>
        <div className="sidebar-header">
          <h3>Menu</h3>
        </div>
        <nav className="sidebar-nav">
          <button 
            className="nav-option" 
            onClick={() => handleNavigation('/quickscan')}
          >
            QuickScan
          </button>
          <button 
            className="nav-option" 
            onClick={() => handleNavigation('/deepscan')}
          >
            DeepScan
          </button>
          <button 
            className="nav-option" 
            onClick={() => handleNavigation('/owaspzap')}
          >
            OWASP ZAP
          </button>
          <button 
            className="nav-option" 
            onClick={() => handleNavigation('/ai-assistant')}
          >
            AI Assistant
          </button>
        </nav>
      </div>

      {/* Main Content */}
      <div className="main-content">
        <button className="sidebar-toggle" onClick={toggleSidebar}>
          {sidebarOpen ? '◄' : '►'}
        </button>
        
      </div>
    </div>
  );
};

export default PentesterInterface;