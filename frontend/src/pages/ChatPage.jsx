import React, { useState, useEffect, useRef } from 'react';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { AuthImage } from '../components/AuthImage';
import { useFarmStore } from '../store/useFarmStore';
import { Tx, useT } from '../i18n';
import toast from 'react-hot-toast';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { 
  FiSend, FiImage, FiPlus, FiTrash2, 
  FiCpu, FiCheckCircle, FiAlertTriangle, FiChevronDown, FiChevronUp,
  FiZap, FiCompass, FiShield, FiDollarSign, FiInfo
} from 'react-icons/fi';
import { RiPlantLine, RiSeedlingLine, RiFlaskLine } from 'react-icons/ri';

// ─── Assistant answer rendering (GitHub-flavoured markdown; raw HTML is never rendered) ───

// Render a single newline inside a paragraph as a line break, as the previous line-based
// renderer did; backend templates rely on it (e.g. "**Chemical Name:** …\n**Regulatory Status:** …").
// Same transform as the remark-breaks plugin, without adding the dependency.
const remarkLineBreaks = () => (tree) => {
  const splitLines = (node) => {
    if (!Array.isArray(node.children)) return;
    node.children = node.children.flatMap((child) => {
      if (child.type !== 'text' || !/[\r\n]/.test(child.value)) {
        splitLines(child);
        return [child];
      }
      return child.value.split(/\r\n|\r|\n/).flatMap((part, i) => [
        ...(i > 0 ? [{ type: 'break' }] : []),
        ...(part ? [{ type: 'text', value: part }] : []),
      ]);
    });
  };
  splitLines(tree);
};

const markdownRemarkPlugins = [remarkGfm, remarkLineBreaks];

// `node` is the syntax-tree node react-markdown passes to overrides; keep it off the DOM.
const markdownComponents = {
  // External links open in a new tab without giving the opened page access to this one.
  a: ({ node: _node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
  // Wide tables scroll sideways inside the bubble instead of stretching the chat layout.
  table: ({ node: _node, ...props }) => (
    <div className="chat-markdown-table-wrap">
      <table {...props} />
    </div>
  ),
  // Never fetch images named in model output (no automatic requests to arbitrary hosts);
  // show their alt text instead.
  img: ({ alt }) => (alt ? <span>{alt}</span> : null),
};

// One assistant answer. Memoised so re-renders of the page (typing, the thinking
// indicator) do not re-parse the markdown of every message.
const AssistantMarkdown = React.memo(function AssistantMarkdown({ content }) {
  return (
    <div className="chat-markdown">
      <ReactMarkdown remarkPlugins={markdownRemarkPlugins} components={markdownComponents}>
        {typeof content === 'string' ? content : ''}
      </ReactMarkdown>
    </div>
  );
});

// Neutral progress messages shown in order while waiting for the answer; the last one stays
// until the answer arrives. They are not tied to real backend stages; the actual steps are
// shown in each answer's Thought Process.
const thinkingSteps = ['chat.thinking.understand', 'chat.thinking.consult', 'chat.thinking.write'];

// Ids for optimistic messages shown before the server's real id arrives.
let tempIdCounter = 0;
const nextTempId = () => `temp-${++tempIdCounter}`;

export const ChatPage = () => {
  const t = useT();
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

  // Suggested starter prompts
  const samplePrompts = [
    { text: t('chat.samples.cropText'), label: t('chat.samples.cropLabel'), icon: <FiCompass /> },
    { text: t('chat.samples.soilText'), label: t('chat.samples.soilLabel'), icon: <RiFlaskLine /> },
    { text: t('chat.samples.diseaseText'), label: t('chat.samples.diseaseLabel'), icon: <RiPlantLine /> },
    { text: t('chat.samples.safetyText'), label: t('chat.samples.safetyLabel'), icon: <FiShield /> },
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
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load from the API
    fetchSessions();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs once on mount; the handlers are recreated every render
  }, []);

  useEffect(() => {
    if (currentSessionId) {
      fetchMessages(currentSessionId);
    }
     
  }, [currentSessionId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  // Progress indicator: step through thinkingSteps while waiting, then stay on the last step
  // until the answer arrives (it does not loop back to the first).
  useEffect(() => {
    let interval = null;
    if (loading) {
      interval = setInterval(() => {
        setThinkingStage((prev) => (prev < thinkingSteps.length - 1 ? prev + 1 : prev));
      }, 850);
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
      toast.error(getErrorMessage(err, t('chat.createFailed')));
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
      toast.success(t('chat.deleted'));
    } catch (err) {
      toast.error(getErrorMessage(err, t('chat.deleteFailed')));
    }
  };

  const handleImageSelect = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        toast.error(t('chat.imageTooLarge'));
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

    // Shown in the app language; sent to the server in English when the farmer typed nothing.
    const userMessageText = text.trim() || t('chat.attachedImage');
    const outboundDefault = text.trim() || 'Attached leaf image for diagnosis';
    setInputMessage('');
    const tempImagePreview = imagePreview;
    const pendingImage = selectedImage;
    clearSelectedImage();

    // Optimistic local user message
    const tempUserMsg = {
      id: nextTempId(),
      role: 'user',
      content: userMessageText,
      image_url: tempImagePreview,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempUserMsg]);
    setThinkingStage(0);
    setLoading(true);

    try {
      let imageUrl = null;
      let outboundPrompt = outboundDefault;

      if (pendingImage) {
        const formData = new FormData();
        formData.append('file', pendingImage);
        const uploadRes = await api.post('/disease/detect', formData);
        imageUrl = uploadRes.data?.image_url;

        if (uploadRes.data?.is_valid_leaf === false) {
          // Rejected (non-leaf) photo: never ask for a diagnosis or treatment of it.
          toast.error(t('chat.notLeaf'));
          if (!text.trim()) {
            outboundPrompt = 'I attached a photo, but it was not recognised as a crop leaf.';
          }
        } else if (!text.trim() && uploadRes.data?.disease) {
          // Sent in English whatever the app language: the server answers in the user's language.
          outboundPrompt = `I uploaded a photo of my ${uploadRes.data.crop || 'crop'} leaf; the photo model detected: ${uploadRes.data.disease}. Tell me which crop and disease this is, its cause and symptoms, and what I should do now (spray and dose for a 15-litre pump, field care, waiting period before harvest).`;
        }
      }

      // Send message to Orchestrator API
      const res = await api.post('/chat/message', {
        session_id: currentSessionId,
        content: outboundPrompt,
        message_type: imageUrl ? 'image' : 'text',
        image_url: imageUrl,
        farm_id: activeFarm?.id || null,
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
      toast.error(getErrorMessage(err, t('chat.answerFailed')));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-container" style={{
      display: 'flex',
      // Fill the viewport below the Navbar (height var(--header-height)); Layout's <main>
      // pads var(--space-6) top and bottom, so subtract both to avoid an outer scrollbar.
      height: 'calc(100vh - var(--header-height) - 2 * var(--space-6))',
      backgroundColor: 'var(--bg-card)',
      borderRadius: 'var(--radius-xl)',
      border: '1px solid var(--border-primary)',
      overflow: 'hidden',
    }}>
      {/* Sidebar: Conversation Sessions */}
      <div className="chat-sessions" style={{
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
          <span>{t('chat.newConversation')}</span>
        </button>

        <div style={{
          fontSize: 'var(--text-xs)',
          fontWeight: 700,
          textTransform: 'uppercase',
          color: 'var(--text-tertiary)',
          marginTop: 'var(--space-2)',
        }}>
          {t('chat.recent')}
        </div>

        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 'var(--space-1)' }}>
          {sessions.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 'var(--space-6)', color: 'var(--text-tertiary)', fontSize: 'var(--text-xs)' }}>
              {t('chat.noSessions')}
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
                    {s.title || t('chat.newConversation')}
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
                  title={t('chat.delete')}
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
                {t('chat.headerTitle')}
              </div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '6px' }}>
                <span>{t('chat.headerSub')}</span>
                {activeFarm && <span>• {activeFarm.name} ({activeFarm.area_acres} {t('chat.acresShort')})</span>}
              </div>
            </div>
          </div>
          <span className="badge badge-success">{t('chat.liveBadge')}</span>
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
                  {t('chat.emptyTitle')}
                </h2>
                <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: 'var(--space-1)' }}>
                  {t('chat.emptyBody')}
                </p>
              </div>

              {/* Sample Queries */}
              <div className="chat-samples" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)', textAlign: 'left', marginTop: 'var(--space-2)' }}>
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
                          <span>{t('chat.thoughtProcess', { count: msg.thought_process.length, latency: msg.latency_ms != null ? ` • ${msg.latency_ms >= 1000 ? `${(msg.latency_ms / 1000).toFixed(1)} s` : `${msg.latency_ms} ms`}` : '' })}</span>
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
                          {msg.thought_process.map((thought, tIdx) => (
                            <div key={tIdx} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                              <span style={{ fontSize: '0.9rem' }}>{thought.icon}</span>
                              <div>
                                <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}><Tx>{thought.stage}</Tx></div>
                                <div style={{ fontSize: '0.75rem', color: 'var(--text-tertiary)', marginTop: '1px' }}><Tx>{thought.detail}</Tx></div>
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
                      <AuthImage
                        src={msg.image_url}
                        alt={t('chat.uploadedLeaf')}
                        style={{
                          maxWidth: '240px',
                          maxHeight: '240px',
                          borderRadius: 'var(--radius-md)',
                          marginBottom: 'var(--space-2)',
                          objectFit: 'cover'
                        }}
                      />
                    )}
                    {isUser ? msg.content : <AssistantMarkdown content={msg.content} />}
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
                          <span><Tx>{act}</Tx></span>
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Models badge & attribution: only when at least one model was used (the backend can
                      send []). Compare with > 0 so an empty list renders nothing rather than a bare "0". */}
                  {!isUser && msg.models_used?.length > 0 && (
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
                      <span>{msg.intent_detected ? <Tx>{msg.intent_detected}</Tx> : t('chat.generalAgronomy')}</span>
                      <span>•</span>
                      <span>{msg.models_used[0]}</span>
                      {msg.confidence != null && (
                        <>
                          <span>•</span>
                          <span>{t('chat.confidence', { value: (msg.confidence * 100).toFixed(0) })}</span>
                        </>
                      )}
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
                <span>{t(thinkingSteps[thinkingStage])}</span>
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
              <img src={imagePreview} alt={t('chat.preview')} style={{ width: '36px', height: '36px', borderRadius: 'var(--radius-sm)', objectFit: 'cover' }} />
              <span style={{ fontSize: 'var(--text-xs)' }}>{t('chat.photoAttached')}</span>
              <button onClick={clearSelectedImage} style={{ color: 'var(--danger-500)', fontSize: 'var(--text-xs)' }}>{t('chat.remove')}</button>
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
              title={t('chat.attachTitle')}
              aria-label={t('chat.attachTitle')}
            >
              <FiImage />
            </button>

            <input
              type="text"
              className="input"
              placeholder={t('chat.placeholder')}
              value={inputMessage}
              maxLength={4000}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !loading && handleSendMessage()}
              disabled={loading}
              aria-describedby="chat-privacy-notice"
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

          {/* Privacy notice. When LLM keys are configured, the backend sends the message, recent
              chat history and the farm's agronomic values (never the farm name) to the providers
              in LLM_PROVIDER_ORDER (default Groq, then Google Gemini; backend/app/ml/llm_provider.py).
              Keep the provider names here in sync if that order changes. */}
          <p
            id="chat-privacy-notice"
            style={{
              display: 'flex',
              alignItems: 'flex-start',
              gap: '6px',
              marginTop: 'var(--space-2)',
              fontSize: 'var(--text-xs)',
              lineHeight: 1.5,
              color: 'var(--text-secondary)',
            }}
          >
            <FiInfo aria-hidden="true" style={{ flexShrink: 0, marginTop: '3px' }} />
            <span>
              {t('chat.privacy')}
            </span>
          </p>
        </div>
      </div>
    </div>
  );
};
export default ChatPage;
