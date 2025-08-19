import React, { useState, useEffect, useRef } from "react";
import "../styles/DeepScan.css";
import { FaComments, FaPlus, FaHistory } from "react-icons/fa";
import Message from "./Message";

const ChatbotPage: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [messages, setMessages] = useState<{ sender: string; text: string }[]>([]);
  const [displayedText, setDisplayedText] = useState<string[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);

  const chatWindowRef = useRef<HTMLDivElement>(null);

  const BACKEND_URL = "http://localhost:5000"; // or your server IP

  // Start session when component loads
  useEffect(() => {
    fetch(`${BACKEND_URL}/start-session`, {
      method: "POST",
    })
      .then((res) => res.json())
      .then((data) => {
        setSessionId(data.session_id);
      });
  }, []);

  // Poll for results if session exists and loading
  useEffect(() => {
    if (!sessionId || !loading) return;

    const interval = setInterval(async () => {
      try {
        const res = await fetch(`${BACKEND_URL}/get-deepscan-results/${sessionId}`);
        const data = await res.json();

        const newBotMessages = data.results
          .map((r: any) => r.output)
          .filter((output: string) => !displayedText.includes(output));

        if (newBotMessages.length > 0) {
          setDisplayedText((prev) => [...prev, ...newBotMessages]);
        }

        if (data.complete) {
          setLoading(false);
          clearInterval(interval);
        }
      } catch (err) {
        console.error("Polling error:", err);
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [sessionId, loading, displayedText]);

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

const handleSend = async () => {
  if (!input.trim()) return;

  const userMessage = { sender: "user", text: input };
  setMessages((prev) => [...prev, userMessage]);
  setDisplayedText((prev) => [...prev, `<strong></strong> ${input}`]);
  setInput("");
  setLoading(true);

  try {
    const res = await fetch(`${BACKEND_URL}/deepscan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target: input }),
    });

    if (!res.ok) {
      throw new Error("Failed to start DeepScan");
    }

    const data = await res.json();

    // ✅ Update session ID with the one returned from DeepScan
    setSessionId(data.session_id);

  } catch (err) {
    console.error("Error starting DeepScan:", err);
    setDisplayedText((prev) => [
      ...prev,
      "<span style='color:red;'>Error starting scan.</span>",
    ]);
    setLoading(false);
  }
};


  return (
    <div className="chatbot-container">
      {sidebarOpen && (
        <div className="chat-sidebar">
          <div className="sidebar-header">
          </div>
          <div className="new-chat" onClick={() => window.location.reload()}>
            <FaPlus /> New Chat
          </div>
          <div className="chat-history">
            <div className="chat-item">
              <FaHistory /> Previous Chat
            </div>
          </div>
        </div>
      )}
      <button className="sidebar-toggle" onClick={toggleSidebar}>
        {sidebarOpen ? "Hide" : "Show"}
      </button>

      <div className="chat-main">
        <div className="chat-header">L3t's_H4ck_T0geTher!!</div>

        <div className="chat-window" ref={chatWindowRef}>
          <div className="chat-content" style={{ whiteSpace: "pre-wrap" }}>
           {displayedText.map((text, index) => {
  const isUser = text.startsWith("<strong></strong>");
  return (
    <div
      key={index}
      className={`chat-message ${isUser ? "user" : "bot"}`}
    >
      <div
        className="message-content"
        dangerouslySetInnerHTML={{ __html: text }}
      />
    </div>
  );
})}

            {loading && (
              <span className="loading-dots">
                <span>.</span>
                <span>.</span>
                <span>.</span>
              </span>
            )}
          </div>
        </div>

        <div className="input-area">
          <input
            type="text"
            placeholder="Type a target..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") handleSend();
            }}
          />
          <button onClick={handleSend}>Send</button>
        </div>
      </div>
    </div>
  );
};

export default ChatbotPage;