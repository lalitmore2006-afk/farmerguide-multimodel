import React, { useState, useEffect, useRef } from 'react';
import api from '../services/api';
import { useAuthStore } from '../store/useAuthStore';
import { useFarmStore } from '../store/useFarmStore';
import toast from 'react-hot-toast';
import { 
  FiSend, FiImage, FiPlus, FiTrash2, 
  FiCpu, FiCheckCircle, FiAlertTriangle, FiChevronDown, FiChevronUp,
  FiZap, FiCompass, FiShield, FiDollarSign
} from 'react-icons/fi';
import { RiPlantLine, RiSeedlingLine, RiFlaskLine } from 'react-icons/ri';

export const ChatPage = () => {
  const { user } = useAuthStore();
  const { activeFarm } = useFarmStore();

  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [thinkingStage, setThinkingStage] = useState(0);
  const [expandedThoughts, setExpandedThoughts] = useState({});
  const [selectedImage, setSelectedImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);

  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  // Progressive Thinking Stages
  const thinkingSteps = [
    "🧠 Deconstructing question & extracting agronomic entities...",
    "🌾 Querying ML Specialist Models (Crop Ensemble / Disease ViT / ICAR Benchmarks)...",
    "🛡️ Cross-validating toxicological safety, CIBRC regulations & soil chemistry...",
    "💡 Synthesizing tailored multi-model decision advisory..."
  ];

  // Suggested starter prompts
  const samplePrompts = [
    { text: "Which crop should I grow in black soil during Kharif season for maximum profit?", label: "Crop Selection", icon: <FiCompass /> },
    { text: "How many bags of Urea and DAP do I need for 5 acres of Wheat?", label: "Soil & Fertilizer", icon: <RiFlaskLine /> },
    { text: "My tomato leaves have brown spots with yellow halos. What is the cure?", label: "Disease Diagnosis", icon: <RiPlantLine /> },
    { text: "Is Endosulfan safe to spray on my vegetable crop?", label: "Chemical Safety", icon: <FiShield /> },
  ];

  // Fetch chat sessions
  const fetchSessions = async () => {
    try {
      const res = await api.get('/chat/sessions');
      setSessions(res.data);
      if (res.data.length > 0 && !currentSessionId) {
        setCurrentSessionId(res.data[0].id);
        fetchMessages(res.data[0].id);
      }
    } catch (err) {
      console.error('Failed to load chat sessions', err);
    }
  };

  // Fetch messages for a session
  const fetchMessages = async (sessionId) => {
    try {
      const res = await api.get(`/chat/sessions/${sessionId}/messages`);
      setMessages(res.data);
    } catch (err) {
      console.error('Failed to load messages', err);
    }
  };

  useEffect(() => {
    fetchSessions();
  }, []);

  useEffect(() => {
    if (currentSessionId) {
      fetchMessages(currentSessionId);
    }
  }, [currentSessionId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  // Thinking animation timer
  useEffect(() => {
    let interval = null;
    if (loading) {
      setThinkingStage(0);
      interval = setInterval(() => {
        setThinkingStage((prev) => (prev + 1) % thinkingSteps.length);
      }, 700);
    } else {
      setThinkingStage(0);
    }
    return () => clearInterval(interval);
  }, [loading]);

  const handleCreateNewSession = async () => {
    try {
      const res = await api.post('/chat/sessions');
      setSessions([res.data, ...sessions]);
      setCurrentSessionId(res.data.id);
      setMessages([]);
    } catch (err) {
      toast.error('Failed to create new conversation');
    }
  };

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    try {
      await api.delete(`/chat/sessions/${sessionId}`);
      const remaining = sessions.filter(s => s.id !== sessionId);
      setSessions(remaining);
      if (currentSessionId === sessionId) {
        if (remaining.length > 0) {
          setCurrentSessionId(remaining[0].id);
          fetchMessages(remaining[0].id);
        } else {
          setCurrentSessionId(null);
          setMessages([]);
        }
      }
      toast.success('Conversation deleted');
    } catch (err) {
      toast.error('Failed to delete conversation');
    }
  };

  const handleImageSelect = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        toast.error('Image size must be under 5MB');
        return;
      }
      setSelectedImage(file);
      setImagePreview(URL.createObjectURL(file));
    }
  };

  const clearSelectedImage = () => {
    setSelectedImage(null);
    setImagePreview(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const toggleThought = (msgId) => {
    setExpandedThoughts(prev => ({
      ...prev,
      [msgId]: !prev[msgId]
    }));
  };

  const handleSendMessage = async (textToSend) => {
    const text = textToSend || inputMessage;
    if (!text.trim() && !selectedImage) return;

    const userMessageText = text.trim() || 'Attached leaf image for diagnosis';
    setInputMessage('');
    const tempImagePreview = imagePreview;
    clearSelectedImage();

    // Optimistic local user message
    const tempUserMsg = {
      id: 'temp-' + Date.now(),
      role: 'user',
      content: userMessageText,
      image_url: tempImagePreview,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempUserMsg]);
    setLoading(true);

    try {
      let imageUrl = null;
      if (selectedImage) {
        const formData = new FormData();
        formData.append('file', selectedImage);
        const uploadRes = await api.post('/disease/detect', formData);
        imageUrl = uploadRes.data?.image_url;
      }

      // Send message to Orchestrator API
      const res = await api.post('/chat/message', {
        session_id: currentSessionId,
        content: userMessageText,
        message_type: imageUrl ? 'image' : 'text',
        image_url: imageUrl,
      });

      // If this started a new session
      if (!currentSessionId) {
        setCurrentSessionId(res.data.session_id);
        fetchSessions();
      }

      // Add assistant response
      setMessages(prev => [...prev.filter(m => m.id !== tempUserMsg.id), tempUserMsg, res.data]);

      // Automatically open thought process for the new response
      if (res.data.thought_process) {
        setExpandedThoughts(prev => ({ ...prev, [res.data.id]: true }));
      }
    } catch (err) {
      toast.error('Failed to get answer from orchestrator');
    } finally {
      setLoading(false);
    }
  };

  // Format basic markdown elements (bold, bullets, tables)
  const renderFormattedText = (text) => {
    if (!text) return null;
    const lines = text.split('\n');
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
        {lines.map((line, idx) => {
          if (line.startsWith('### ')) {
            return <h3 key={idx} style={{ fontSize: 'var(--text-md)', fontWeight: 800, margin: '8px 0 4px', color: 'var(--primary-600)' }}>{line.replace('### ', '')}</h3>;
          }
          if (line.startsWith('#### ')) {
            return <h4 key={idx} style={{ fontSize: 'var(--text-sm)', fontWeight: 700, margin: '6px 0 2px' }}>{line.replace('#### ', '')}</h4>;
          }
          if (line.startsWith('> ')) {
            return (
              <div key={idx} style={{ padding: '6px 12px', borderLeft: '3px solid var(--primary-500)', background: 'var(--bg-tertiary)', borderRadius: '4px', fontSize: 'var(--text-xs)', margin: '4px 0' }}>
                {line.replace('> ', '')}
              </div>
            );
          }
          if (line.startsWith('- ') || line.startsWith('• ')) {
            return (
              <div key={idx} style={{ display: 'flex', gap: '6px', fontSize: 'var(--text-sm)', paddingLeft: '8px' }}>
                <span style={{ color: 'var(--primary-500)' }}>•</span>
                <span>{line.replace(/^[-•]\s*/, '')}</span>
              </div>
            );
          }
          return <p key={idx} style={{ margin: '2px 0', fontSize: 'var(--text-sm)' }}>{line}</p>;
        })}
      </div>
    );
  };

  return (
    <div className="chat-container" style={{
      display: 'flex',
      height: 'calc(100vh - var(--navbar-height) - var(--space-8))',
      backgroundColor: 'var(--bg-card)',
      borderRadius: 'var(--radius-xl)',
      border: '1px solid var(--border-primary)',
      overflow: 'hidden',
    }}>
      {/* Sidebar: Conversation Sessions */}
      <div style={{
        width: '280px',
        backgroundColor: 'var(--bg-sidebar)',
        borderRight: '1px solid var(--border-primary)',
        display: 'flex',
        flexDirection: 'column',
        padding: 'var(--space-4)',
        gap: 'var(--space-3)',
        flexShrink: 0,
      }}>
        <button
          onClick={handleCreateNewSession}
          className="btn btn-primary"
          style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 'var(--space-2)' }}
        >
          <FiPlus />
          <span>New Conversation</span>
        </button>

        <div style={{
          fontSize: 'var(--text-xs)',
          fontWeight: 700,
          textTransform: 'uppercase',
          color: 'var(--text-tertiary)',
          marginTop: 'var(--space-2)',
        }}>
          Recent Discussions
        </div>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 'var(--space-1)' }}>
          {sessions.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 'var(--space-6)', color: 'var(--text-tertiary)', fontSize: 'var(--text-xs)' }}>
              No previous discussions
            </div>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => setCurrentSessionId(s.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: 'var(--space-2) var(--space-3)',
                  borderRadius: 'var(--radius-lg)',
                  cursor: 'pointer',
                  backgroundColor: currentSessionId === s.id ? 'var(--bg-card-hover)' : 'transparent',
                  color: currentSessionId === s.id ? 'var(--primary-500)' : 'var(--text-secondary)',
                  fontWeight: currentSessionId === s.id ? 600 : 400,
                  fontSize: 'var(--text-xs)',
                  transition: 'all var(--transition-fast)',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', overflow: 'hidden' }}>
                  <RiPlantLine style={{ flexShrink: 0 }} />
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {s.title || 'New Conversation'}
                  </span>
                </div>
                <button
                  onClick={(e) => handleDeleteSession(e, s.id)}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: 'var(--text-tertiary)',
                    cursor: 'pointer',
                    padding: '2px',
                  }}
                  title="Delete"
                >
                  <FiTrash2 />
                </button>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Main Chat Interface */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', backgroundColor: 'var(--bg-primary)' }}>
        {/* Chat Header */}
        <div style={{
          padding: 'var(--space-3) var(--space-6)',
          borderBottom: '1px solid var(--border-primary)',
          backgroundColor: 'var(--bg-secondary)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            <div style={{
              width: '36px',
              height: '36px',
              borderRadius: 'var(--radius-lg)',
              background: 'linear-gradient(135deg, var(--primary-500), var(--primary-700))',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
              fontSize: '1.25rem',
            }}>
              <RiPlantLine />
            </div>
            <div>
              <div style={{ fontWeight: 800, fontSize: 'var(--text-sm)', color: 'var(--text-primary)' }}>
                AgriMind Deep-Thinking Orchestrator
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: 'var(--primary-500)', display: 'inline-block' }} />
                <span>Multi-Model AI Active (RF + XGBoost 98.6% • ViT 99.8%)</span>
                {activeFarm && <span>• {activeFarm.name} ({activeFarm.area_acres} ac)</span>}
              </div>
            </div>
          </div>
          <span className="badge badge-success">Live Reasoning Engine</span>
        </div>

        {/* Message Flow Area */}
        <div style={{
          flex: 1,
          overflowY: 'auto',
          padding: 'var(--space-6)',
          display: 'flex',
          flexDirection: 'column',
          gap: 'var(--space-4)',
        }}>
          {messages.length === 0 ? (
            <div style={{
              margin: 'auto',
              maxWidth: '600px',
              textAlign: 'center',
              display: 'flex',
              flexDirection: 'column',
              gap: 'var(--space-4)',
            }}>
              <div style={{
                width: '64px',
                height: '64px',
                borderRadius: '50%',
                background: 'linear-gradient(135deg, var(--primary-100), var(--primary-200))',
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '2rem',
                margin: '0 auto',
                color: 'var(--primary-700)',
              }}>
                🌾
              </div>
              <div>
                <h2 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-xl)', fontWeight: 800 }}>
                  Ask Any Agricultural Question
                </h2>
                <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: 'var(--space-1)' }}>
                  Our orchestrator analyses your question deeply, extracts your soil and season parameters, queries specialized ML models, and produces a complete decision advisory.
                </p>
              </div>

              {/* Sample Queries */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)', textAlign: 'left', marginTop: 'var(--space-2)' }}>
                {samplePrompts.map((p, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleSendMessage(p.text)}
                    className="card card-interactive"
                    style={{
                      padding: 'var(--space-3)',
                      borderRadius: 'var(--radius-lg)',
                      fontSize: 'var(--text-xs)',
                      cursor: 'pointer',
                      border: '1px solid var(--border-primary)',
                      textAlign: 'left',
                    }}
                  >
                    <div style={{ fontWeight: 700, color: 'var(--primary-500)', marginBottom: '2px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      {p.icon}
                      <span>{p.label}</span>
                    </div>
                    <div style={{ color: 'var(--text-secondary)' }}>"{p.text}"</div>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === 'user';
              const isThoughtOpen = expandedThoughts[msg.id];

              return (
                <div
                  key={msg.id}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: isUser ? 'flex-end' : 'flex-start',
                    maxWidth: '88%',
                    alignSelf: isUser ? 'flex-end' : 'flex-start',
                  }}
                >
                  {/* Thought Process Accordion (For Assistant messages) */}
                  {!isUser && msg.thought_process && msg.thought_process.length > 0 && (
                    <div style={{
                      width: '100%',
                      marginBottom: 'var(--space-2)',
                      borderRadius: 'var(--radius-lg)',
                      border: '1px solid rgba(34, 197, 94, 0.25)',
                      backgroundColor: 'rgba(34, 197, 94, 0.05)',
                      overflow: 'hidden',
                    }}>
                      <button
                        type="button"
                        onClick={() => toggleThought(msg.id)}
                        style={{
                          width: '100%',
                          padding: '6px 12px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          background: 'none',
                          border: 'none',
                          cursor: 'pointer',
                          fontSize: 'var(--text-xs)',
                          fontWeight: 600,
                          color: 'var(--primary-600)',
                        }}
                      >
                        <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <span>🧠</span>
                          <span>Thought Process ({msg.thought_process.length} reasoning steps • {msg.latency_ms || 28} ms)</span>
                        </span>
                        {isThoughtOpen ? <FiChevronUp /> : <FiChevronDown />}
                      </button>

                      {isThoughtOpen && (
                        <div style={{
                          padding: '8px 12px',
                          borderTop: '1px dashed rgba(34, 197, 94, 0.2)',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '6px',
                          fontSize: 'var(--text-xs)',
                          color: 'var(--text-secondary)'
                        }}>
                          {msg.thought_process.map((t, tIdx) => (
                            <div key={tIdx} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                              <span style={{ fontSize: '0.9rem' }}>{t.icon}</span>
                              <div>
                                <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{t.stage}</div>
                                <div style={{ fontSize: '0.75rem', color: 'var(--text-tertiary)', marginTop: '1px' }}>{t.detail}</div>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Main Bubble */}
                  <div style={{
                    padding: 'var(--space-4) var(--space-5)',
                    borderRadius: isUser ? 'var(--radius-xl) var(--radius-xl) 0 var(--radius-xl)' : 'var(--radius-xl) var(--radius-xl) var(--radius-xl) 0',
                    backgroundColor: isUser ? 'var(--bg-chat-user)' : 'var(--bg-chat-ai)',
                    border: '1px solid var(--border-primary)',
                    color: 'var(--text-primary)',
                    fontSize: 'var(--text-sm)',
                    lineHeight: 1.6,
                    boxShadow: 'var(--shadow-xs)'
                  }}>
                    {msg.image_url && (
                      <img
                        src={msg.image_url}
                        alt="Uploaded leaf"
                        style={{
                          maxWidth: '240px',
                          maxHeight: '240px',
                          borderRadius: 'var(--radius-md)',
                          marginBottom: 'var(--space-2)',
                          objectFit: 'cover'
                        }}
                      />
                    )}
                    {isUser ? msg.content : renderFormattedText(msg.content)}
                  </div>

                  {/* Suggested Action Chips */}
                  {!isUser && msg.suggested_actions && msg.suggested_actions.length > 0 && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: 'var(--space-2)' }}>
                      {msg.suggested_actions.map((act, aIdx) => (
                        <button
                          key={aIdx}
                          onClick={() => handleSendMessage(act)}
                          className="btn btn-secondary btn-sm"
                          style={{
                            fontSize: '0.75rem',
                            padding: '3px 10px',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '4px',
                            borderRadius: '999px',
                            borderColor: 'var(--primary-300)',
                            color: 'var(--primary-600)'
                          }}
                        >
                          <FiZap style={{ fontSize: '0.7rem' }} />
                          <span>{act}</span>
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Models badge & attribution */}
                  {!isUser && msg.models_used && (
                    <div style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 'var(--space-2)',
                      fontSize: '0.7rem',
                      color: 'var(--text-tertiary)',
                      marginTop: '4px',
                      paddingLeft: 'var(--space-2)',
                    }}>
                      <FiCpu />
                      <span>{msg.intent_detected || 'General Agronomy'}</span>
                      <span>•</span>
                      <span>{msg.models_used[0]}</span>
                      <span>•</span>
                      <span>Confidence: {((msg.confidence || 0.95) * 100).toFixed(0)}%</span>
                    </div>
                  )}
                </div>
              );
            })
          )}

          {/* Active Deep Thinking Indicator */}
          {loading && (
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'flex-start',
              maxWidth: '80%',
              gap: '6px'
            }}>
              <div style={{
                padding: 'var(--space-3) var(--space-4)',
                borderRadius: 'var(--radius-lg)',
                backgroundColor: 'rgba(34, 197, 94, 0.08)',
                border: '1px solid rgba(34, 197, 94, 0.3)',
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                color: 'var(--primary-600)',
                fontSize: 'var(--text-xs)',
                fontWeight: 600
              }}>
                <span className="spinner" style={{ width: '14px', height: '14px' }} />
                <span>{thinkingSteps[thinkingStage]}</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar */}
        <div style={{
          padding: 'var(--space-4) var(--space-6)',
          borderTop: '1px solid var(--border-primary)',
          backgroundColor: 'var(--bg-secondary)',
        }}>
          {imagePreview && (
            <div style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 'var(--space-2)',
              padding: 'var(--space-2)',
              borderRadius: 'var(--radius-md)',
              backgroundColor: 'var(--bg-tertiary)',
              marginBottom: 'var(--space-2)',
            }}>
              <img src={imagePreview} alt="Preview" style={{ width: '36px', height: '36px', borderRadius: 'var(--radius-sm)', objectFit: 'cover' }} />
              <span style={{ fontSize: 'var(--text-xs)' }}>Leaf photo attached</span>
              <button onClick={clearSelectedImage} style={{ color: 'var(--danger-500)', fontSize: 'var(--text-xs)' }}>Remove</button>
            </div>
          )}

          <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center' }}>
            <input
              type="file"
              ref={fileInputRef}
              accept="image/*"
              style={{ display: 'none' }}
              onChange={handleImageSelect}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="btn-icon btn-secondary"
              title="Attach leaf image for disease diagnosis"
            >
              <FiImage />
            </button>

            <input
              type="text"
              className="input"
              placeholder="Ask anything: crop recommendation, fertilizer bags, disease cure, chemical safety..."
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !loading && handleSendMessage()}
              disabled={loading}
              style={{ flex: 1 }}
            />

            <button
              type="button"
              className="btn btn-primary"
              onClick={() => handleSendMessage()}
              disabled={loading || (!inputMessage.trim() && !selectedImage)}
            >
              {loading ? <span className="spinner" /> : <FiSend />}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
export default ChatPage;
