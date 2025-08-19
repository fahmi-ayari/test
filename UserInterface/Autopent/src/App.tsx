import React from "react";
import PentesterInterface from "./components/maininterface";
import { BrowserRouter as Router, Route, Routes } from "react-router-dom";
import QuickScanPage from "./components/quickscan";
import DeepScane from "./components/DeepScan"
import OwaspZap from "./components/owaspzap"
import Chatbot from "./components/chatbot";
const App: React.FC = () => {
  return (
    <div>
   

      {/* Your main component */}
      <Router>
      <Routes>
        <Route path="/" element={<PentesterInterface />} />
        <Route path="/quickscan" element={<QuickScanPage />} />
        <Route path="/DeepScan" element={<DeepScane/>}/>
        <Route path="/owaspzap" element={<OwaspZap/>}/>
          <Route path="/chatbot" element={<Chatbot/>}/>
      </Routes>
    </Router>
    </div>
  );
};

export default App;