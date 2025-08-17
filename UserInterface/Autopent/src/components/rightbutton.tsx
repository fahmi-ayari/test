import React from 'react';
import '../styles/rightbutton.css'; 
import { useNavigate } from 'react-router-dom';

const TopRightButtons = () => {
  const navigate = useNavigate();

  const handleNavigation = (path: string) => {
    navigate(path);
  };

  return (
    <div className="top-right-buttons">
      {/* Root "/" navigates to /maininterface */}
      <button 
        className="top-button contact-btn"  
        onClick={() => handleNavigation('/')}
      >
        $ /
      </button>

      <button 
        className="top-button whoami-btn"
        onClick={() => handleNavigation('/whoami')}
      >
        $ Wh0We4re
      </button>

      <button 
        className="top-button contact-btn"
        onClick={() => handleNavigation('/contact')}
      >
        $ C0nt4ct
      </button>
    </div>
  );
};

export default TopRightButtons;
