import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";

import { sendChatMessage } from "../api";
import type { TabKey } from "../App";

interface UiMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  suggestedTab?: string | null;
}

interface XHiringChatbotProps {
  activeTab: TabKey;
  onNavigate: (tab: TabKey) => void;
}

const WELCOME_TEXT =
  "Hello! I am the X Hiring AI Assistant. I can help explain your deterministic match score, guide you through Smart Copilot auto-tailoring, prep you in Interview Coach, or help you navigate the platform. What would you like to know?";

const QUICK_PROMPTS = [
  "How does X Hiring calculate my match score?",
  "How does Smart Copilot auto-tailor resumes?",
  "How should I prepare for technical interviews?",
  "How do I rank roles by weighted skills?",
];

const QUICK_NAV: Array<{ label: string; icon: string; tab: TabKey }> = [
  { label: "Analyzer", icon: "📄", tab: "analyzer" },
  { label: "Copilot", icon: "🤖", tab: "copilot" },
  { label: "Coach", icon: "🎤", tab: "coach" },
  { label: "Explorer", icon: "🧭", tab: "explorer" },
];

function formatTime(): string {
  const now = new Date();
  return now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function renderFormattedLine(line: string, keyPrefix: string) {
  const parts = line.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={`${keyPrefix}-${idx}`}>{part.slice(2, -2)}</strong>;
    }
    return <span key={`${keyPrefix}-${idx}`}>{part}</span>;
  });
}

function FormattedChatText({ content }: { content: string }) {
  const lines = content.split("\n");
  const blocks: Array<{ type: "list"; items: string[] } | { type: "para"; text: string }> = [];

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith("- ") || line.startsWith("* ")) {
      const last = blocks[blocks.length - 1];
      if (last && last.type === "list") {
        last.items.push(line.slice(2));
      } else {
        blocks.push({ type: "list", items: [line.slice(2)] });
      }
    } else {
      blocks.push({ type: "para", text: line });
    }
  }

  return (
    <div className="xh-chat-formatted">
      {blocks.map((block, bIdx) =>
        block.type === "list" ? (
          <ul key={`blk-${bIdx}`} className="xh-chat-list">
            {block.items.map((item, iIdx) => (
              <li key={`li-${bIdx}-${iIdx}`}>
                {renderFormattedLine(item, `li-${bIdx}-${iIdx}`)}
              </li>
            ))}
          </ul>
        ) : (
          <p key={`blk-${bIdx}`} className="xh-chat-para">
            {renderFormattedLine(block.text, `p-${bIdx}`)}
          </p>
        )
      )}
    </div>
  );
}

export function XHiringChatbot({ activeTab, onNavigate }: XHiringChatbotProps) {
  const [launcherExpanded, setLauncherExpanded] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const [messages, setMessages] = useState<UiMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content: WELCOME_TEXT,
      timestamp: formatTime(),
    },
  ]);
  const [input, setInput] = useState("");
  const [thinking, setThinking] = useState(false);
  const [listening, setListening] = useState(false);
  const [speakingId, setSpeakingId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);

  const hasUserMessages = messages.some((m) => m.role === "user");

  useEffect(() => {
    if (chatOpen && typeof messagesEndRef.current?.scrollIntoView === "function") {
      messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, thinking, chatOpen]);

  function handleClearChat() {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setSpeakingId(null);
    setMessages([
      {
        id: `welcome-${Date.now()}`,
        role: "assistant",
        content: WELCOME_TEXT,
        timestamp: formatTime(),
      },
    ]);
  }

  function handleReadAloud(id: string, text: string) {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    if (speakingId === id) {
      setSpeakingId(null);
      return;
    }
    const clean = text.replace(/\*\*/g, "");
    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.onend = () => setSpeakingId(null);
    utterance.onerror = () => setSpeakingId(null);
    setSpeakingId(id);
    window.speechSynthesis.speak(utterance);
  }

  function handleVoiceInput() {
    if (typeof window === "undefined") return;
    const win = window as unknown as {
      SpeechRecognition?: new () => {
        lang: string;
        interimResults: boolean;
        onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
        onerror: (() => void) | null;
        onend: (() => void) | null;
        start: () => void;
      };
      webkitSpeechRecognition?: new () => {
        lang: string;
        interimResults: boolean;
        onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
        onerror: (() => void) | null;
        onend: (() => void) | null;
        start: () => void;
      };
    };
    const SpeechRec = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!SpeechRec) {
      inputRef.current?.focus();
      return;
    }
    const rec = new SpeechRec();
    rec.lang = "en-US";
    rec.interimResults = false;
    setListening(true);
    rec.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript ?? "";
      if (transcript) {
        setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
      }
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    rec.start();
  }

  async function submitMessage(rawText?: string) {
    const trimmed = (rawText ?? input).trim();
    if (!trimmed || thinking) return;

    const userMsg: UiMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: trimmed,
      timestamp: formatTime(),
    };

    const history = messages
      .filter((m) => m.id !== "welcome" && !m.id.startsWith("welcome-"))
      .slice(-10)
      .map((m) => ({ role: m.role, content: m.content }));

    setMessages((prev) => [...prev, userMsg]);
    if (!rawText) {
      setInput("");
    }
    setThinking(true);

    try {
      const response = await sendChatMessage({
        message: trimmed,
        history,
        context_tab: activeTab,
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          content: response.reply,
          timestamp: formatTime(),
          suggestedTab: response.suggested_tab,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `assistant-err-${Date.now()}`,
          role: "assistant",
          content:
            err instanceof Error
              ? `Sorry, I could not reach the assistant right now (${err.message}).`
              : "Sorry, I could not reach the assistant right now.",
          timestamp: formatTime(),
        },
      ]);
    } finally {
      setThinking(false);
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void submitMessage();
    }
  }

  return (
    <div className="xh-chatbot-root">
      {chatOpen && (
        <section
          className="xh-chat-dialog"
          role="dialog"
          aria-label="X Hiring AI Assistant"
        >
          <header className="xh-chat-header">
            <div className="xh-chat-header-left">
              <div className="xh-chat-badge" aria-hidden="true">
                ✨
              </div>
              <div>
                <div className="xh-chat-title">X Hiring AI Assistant</div>
                <div className="xh-chat-subtitle">
                  <span className="xh-pulse-dot" aria-hidden="true" />
                  <span>Every Application Matters</span>
                </div>
              </div>
            </div>
            <div className="xh-chat-header-actions">
              <button
                type="button"
                className="xh-icon-btn"
                title="Clear Chat"
                aria-label="Clear Chat"
                onClick={handleClearChat}
              >
                🗑️
              </button>
              <button
                type="button"
                className="xh-icon-btn"
                title="Close Chat"
                aria-label="Close Chat"
                onClick={() => setChatOpen(false)}
              >
                ✕
              </button>
            </div>
          </header>

          <div className="xh-chat-subbar">
            <span className="xh-chat-subbar-label">DETAILS:</span>
            <div className="xh-chat-subbar-links">
              {QUICK_NAV.map((item) => (
                <button
                  key={item.tab}
                  type="button"
                  className={`xh-subbar-pill ${activeTab === item.tab ? "xh-subbar-pill-active" : ""}`}
                  onClick={() => {
                    onNavigate(item.tab);
                  }}
                >
                  <span>{item.icon}</span>
                  <span>{item.label}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="xh-chat-messages">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`xh-msg-row ${msg.role === "user" ? "xh-msg-row-user" : "xh-msg-row-assistant"}`}
              >
                <div
                  className={`xh-msg-bubble ${msg.role === "user" ? "xh-msg-user" : "xh-msg-assistant"}`}
                >
                  {msg.role === "assistant" ? (
                    <FormattedChatText content={msg.content} />
                  ) : (
                    <span>{msg.content}</span>
                  )}
                </div>
                <div className="xh-msg-meta">
                  <span>{msg.timestamp}</span>
                  {msg.role === "assistant" && (
                    <button
                      type="button"
                      className="xh-read-aloud-btn"
                      onClick={() => handleReadAloud(msg.id, msg.content)}
                    >
                      {speakingId === msg.id ? "⏹ Stop" : "🔈 Read aloud"}
                    </button>
                  )}
                  {msg.role === "assistant" &&
                    msg.suggestedTab &&
                    msg.suggestedTab !== activeTab && (
                      <button
                        type="button"
                        className="xh-read-aloud-btn"
                        onClick={() => onNavigate(msg.suggestedTab as TabKey)}
                      >
                        → Open {msg.suggestedTab}
                      </button>
                    )}
                </div>
              </div>
            ))}

            {!hasUserMessages && (
              <div className="xh-suggestions">
                <div className="xh-suggestions-label">COMMONLY ASKED QUESTIONS:</div>
                {QUICK_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    className="xh-suggestion-btn"
                    onClick={() => void submitMessage(prompt)}
                  >
                    <span>💡</span>
                    <span>{prompt}</span>
                  </button>
                ))}
              </div>
            )}

            {thinking && (
              <div className="xh-msg-row xh-msg-row-assistant">
                <div className="xh-msg-bubble xh-msg-assistant xh-thinking-bubble">
                  <span>X Hiring AI is thinking</span>
                  <span className="xh-thinking-dots" aria-hidden="true">
                    <i />
                    <i />
                    <i />
                  </span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <footer className="xh-chat-footer">
            <div className="xh-chat-input-row">
              <textarea
                ref={inputRef}
                rows={1}
                className="xh-chat-textarea"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={thinking}
                placeholder="Ask about X Hiring, match scores, interviews..."
                aria-label="Chat message input"
              />
              <button
                type="button"
                className={`xh-voice-btn ${listening ? "xh-voice-btn-active" : ""}`}
                onClick={handleVoiceInput}
                disabled={thinking}
                title="Voice input"
                aria-label="Voice input"
              >
                🎤
              </button>
              <button
                type="button"
                className="xh-send-btn"
                onClick={() => void submitMessage()}
                disabled={thinking || !input.trim()}
                title="Send message"
                aria-label="Send message"
              >
                ➤
              </button>
            </div>
            <div className="xh-chat-caption">
              <span>Press Enter to send, Shift+Enter for new line</span>
              <span>X Hiring AI</span>
            </div>
          </footer>
        </section>
      )}

      <div className="xh-launcher-stack">
        {launcherExpanded && !chatOpen && (
          <>
            <button
              type="button"
              className="xh-launcher-action xh-launcher-action-secondary"
              aria-label="Open Smart Copilot"
              title="Open Smart Copilot"
              onClick={() => {
                onNavigate("copilot");
                setLauncherExpanded(false);
              }}
            >
              <span>🤖</span>
              <span className="xh-launcher-tooltip">Smart Copilot</span>
            </button>
            <button
              type="button"
              className="xh-launcher-action xh-launcher-action-primary"
              aria-label="Chat with X Hiring AI"
              title="Chat with X Hiring AI"
              onClick={() => {
                setChatOpen(true);
                setLauncherExpanded(false);
              }}
            >
              <span>💬</span>
              <span className="xh-launcher-tooltip">Chat with X Hiring AI</span>
            </button>
          </>
        )}

        <button
          type="button"
          className="xh-launcher-fab"
          aria-label={
            launcherExpanded || chatOpen
              ? "Close actions launcher"
              : "Open X Hiring actions launcher"
          }
          aria-expanded={launcherExpanded || chatOpen}
          aria-haspopup="true"
          onClick={() => {
            if (chatOpen) {
              setChatOpen(false);
              setLauncherExpanded(false);
            } else {
              setLauncherExpanded((prev) => !prev);
            }
          }}
        >
          <span
            className="xh-launcher-x"
            style={{
              transform: launcherExpanded || chatOpen ? "rotate(180deg)" : "rotate(0deg)",
            }}
          >
            X
          </span>
          {!launcherExpanded && !chatOpen && (
            <span className="xh-online-dot-wrap" aria-hidden="true">
              <span className="xh-online-ping" />
              <span className="xh-online-dot" />
            </span>
          )}
        </button>
      </div>
    </div>
  );
}
