import React from "react";
import PentesterInterface from "./components/maininterface";
import { BrowserRouter as Router, Route, Routes } from "react-router-dom";
import QuickScanPage from "./components/quickscan";
import DeepScane from "./components/DeepScan"
const App: React.FC = () => {
  return (
    <div>
   

      {/* Your main component */}
      <Router>
      <Routes>
        <Route path="/" element={<PentesterInterface />} />
        <Route path="/quickscan" element={<QuickScanPage />} />
        <Route path="/DeepScan" element={<DeepScane/>}/>
      </Routes>
    </Router>
    </div>
  );
};

export default App;