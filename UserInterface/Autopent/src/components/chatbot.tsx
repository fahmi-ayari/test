import React, { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import "../styles/chatbot.css";
import "../styles/quickscan.css";

interface Message {
  id: number;
  text: string;
  sender: "user" | "bot";
}
const ChatApp: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState<string>("");
  const navigate = useNavigate();
  const resultsEndRef = useRef<HTMLDivElement>(null);

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  const handleNavigation = (path: string) => {
    navigate(path);
  };

  const handleSend = () => {
    if (!input.trim()) return;

    const newMessage: Message = {
      id: messages.length + 1,
      text: input,
      sender: "user",
    };

    setMessages([...messages, newMessage]);
    setInput("");

    // Example bot response (replace with API call)
    setTimeout(() => {
      const botMessage: Message = {
        id: messages.length + 2,
        text: `I received your message: "${input}"`,
        sender: "bot",
      };
      setMessages((prev) => [...prev, botMessage]);
    }, 500);
  };

  return (
    <div className="app-container">
      <div className={`sidebar ${sidebarOpen ? 'open' : 'closed'}`}>
        <div className="sidebar-header">
          <h3>History</h3>
        </div>
        <nav className="sidebar-nav">
          <button className="nav-option" onClick={() => handleNavigation('/quickscan')}>
            New Chat
          </button>
        </nav>
      </div>

      <main className="main-content">
        <button className="sidebar-toggle" onClick={toggleSidebar}>
          {sidebarOpen ? '◄' : '►'}
        </button>

        <div className="chat-container">
          <div className="chat-main">
            <div className="chat-messages">
              {messages.map((msg) => (
                <div key={msg.id} className={`message ${msg.sender}`}>
                  {msg.text}
                </div>
              ))}
              <div ref={resultsEndRef} />
            </div>
            <div className="chat-input">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Type a message..."
                onKeyDown={(e) => e.key === "Enter" && handleSend()}
              />
              <button onClick={handleSend}>Send</button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default ChatApp;