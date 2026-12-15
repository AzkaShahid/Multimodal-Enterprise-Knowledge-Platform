
import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  Plus,
  Send,
  BrainCircuit,
  MessageSquare,
  Trash2,
  FileText,
  ChevronDown,
  LoaderCircle,
  Sparkles,
} from "lucide-react";

import toast from "react-hot-toast";

import {
  getConversations,
  createConversation,
  getMessages,
  sendMessage,
  deleteConversation,
} from "../api/nexusApi";

import { getErrorMessage } from "../api/client";

import {
  PageHeader,
  StatusBadge,
  Loading,
} from "../components/UI";

const suggestions = [
  "How many annual leave days do employees receive?",
  "Does purchase order PO-2026-104 meet the expense approval policy?",
  "Which products are below their reorder levels?",
  "How often are database backups performed?",
];

function SourceCard({ source }) {
  return (
    <details className="source-card">
      <summary>
        <FileText size={15} />

        <span className="source-id">
          {source.citation_id}
        </span>

        <span className="source-name">
          {source.filename}
        </span>

        <ChevronDown size={15} />
      </summary>

      <div className="source-content">
        <small>{source.citation}</small>

        <div className="source-tags">
          <span>
            {source.extraction_method || "NATIVE"}
          </span>

          {source.ocr_confidence != null && (
            <span>
              OCR confidence:{" "}
              {(source.ocr_confidence * 100).toFixed(1)}%
            </span>
          )}

          {source.ocr_review_required && (
            <span>Review recommended</span>
          )}
        </div>

        <p>{source.text}</p>
      </div>
    </details>
  );
}

function ChatMessage({ message }) {
  const assistant = message.role === "assistant";

  const metadata = message.metadata || {};

  return (
    <div
      className={`chat-message ${
        assistant ? "assistant-message" : "user-message"
      }`}
    >
      {assistant && (
        <div className="assistant-avatar">
          <BrainCircuit size={19} />
        </div>
      )}

      <div className="message-body">
        <strong className="message-author">
          {assistant ? "Nexus AI" : "You"}
        </strong>

        <div className="message-text">
          {message.content}
        </div>

        {assistant && metadata.status && (
          <div className="message-metadata">
            <StatusBadge value={metadata.status} />

            {metadata.retrieval_mode && (
              <span>{metadata.retrieval_mode}</span>
            )}

            {metadata.timing && (
              <span>
                {metadata.timing.total_seconds}s
              </span>
            )}
          </div>
        )}

        {assistant && message.citations?.length > 0 && (
          <div className="message-sources">
            <h4>
              Evidence sources ({message.citations.length})
            </h4>

            {message.citations.map((source, index) => (
              <SourceCard
                key={`${source.citation_id}-${index}`}
                source={source}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function Assistant() {
  const [conversations, setConversations] =
    useState([]);

  const [selected, setSelected] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState("hybrid");

  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [elapsed, setElapsed] = useState(0);

  const bottomRef = useRef(null);
  const requestRef = useRef(0);
  const temporaryIdRef = useRef(0);

  async function refreshConversations() {
    const result = await getConversations();

    setConversations(result);
  }

  useEffect(() => {
    let ignore = false;

    getConversations()
      .then((result) => {
        if (!ignore) {
          setConversations(result);
        }
      })
      .catch((error) => {
        if (!ignore) {
          toast.error(getErrorMessage(error));
        }
      });

    return () => {
      ignore = true;
    };
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, busy]);

  useEffect(() => {
    if (!busy) return;

    const start = Date.now();

    const timer = setInterval(() => {
      setElapsed(
        Math.floor((Date.now() - start) / 1000)
      );
    }, 1000);

    return () => clearInterval(timer);
  }, [busy]);

  async function openConversation(id) {
    if (busy) return;

    const request = ++requestRef.current;

    setSelected(id);
    setLoading(true);
    setMessages([]);

    try {
      const result = await getMessages(id);

      if (request === requestRef.current) {
        setMessages(result);
      }
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      if (request === requestRef.current) {
        setLoading(false);
      }
    }
  }

  function newConversation() {
    requestRef.current++;

    setSelected(null);
    setMessages([]);
    setQuestion("");
    setLoading(false);
  }

  async function removeConversation(id) {
    if (
      busy ||
      !window.confirm("Delete this conversation?")
    ) return;

    try {
      await deleteConversation(id);

      if (selected === id) {
        newConversation();
      }

      await refreshConversations();

      toast.success("Conversation deleted");
    } catch (error) {
      toast.error(getErrorMessage(error));
    }
  }

  async function ask(text = question) {
    const cleanQuestion = text.trim();

    if (!cleanQuestion || busy || loading) return;

    setBusy(true);
    setQuestion("");

    let conversationId = selected;

    const temporaryId = `pending-${++temporaryIdRef.current}`;

    try {
      if (!conversationId) {
        const conversation = await createConversation(
          cleanQuestion.slice(0, 65)
        );

        conversationId = conversation.id;

        setSelected(conversationId);
      }

      setMessages((previous) => [
        ...previous,
        {
          id: temporaryId,
          role: "user",
          content: cleanQuestion,
        },
      ]);

      const result = await sendMessage(
        conversationId,
        {
          question: cleanQuestion,
          retrieval_mode: mode,
          top_k: 8,
        }
      );

      setMessages((previous) => [
        ...previous,
        {
          id: result.message_id,
          role: "assistant",
          content: result.answer,
          citations: result.sources,
          metadata: {
            status: result.status,
            retrieval_mode: result.retrieval_mode,
            timing: result.timing,
          },
        },
      ]);

      await refreshConversations().catch(() => {});
    } catch (error) {
      toast.error(getErrorMessage(error));

      setMessages((previous) =>
        previous.filter(
          (message) => message.id !== temporaryId
        )
      );

      setQuestion(cleanQuestion);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        title="AI Knowledge Assistant"
        description="Ask questions across your authorized enterprise documents."
      />

      <div className="chat-layout">
        <aside className="conversation-panel">
          <button
            className="btn btn-primary"
            disabled={busy}
            onClick={newConversation}
          >
            <Plus size={17} />
            New conversation
          </button>

          <div className="workspace-label">
            RECENT CONVERSATIONS
          </div>

          <div className="conversation-list">
            {conversations.map((conversation) => (
              <div
                key={conversation.id}
                className={`conversation-item ${
                  selected === conversation.id
                    ? "selected"
                    : ""
                }`}
              >
                <button
                  disabled={busy}
                  onClick={() =>
                    openConversation(conversation.id)
                  }
                >
                  <MessageSquare size={16} />

                  <span>{conversation.title}</span>
                </button>

                <button
                  className="icon-btn"
                  title="Delete conversation"
                  disabled={busy}
                  onClick={() =>
                    removeConversation(conversation.id)
                  }
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </aside>

        <section className="chat-panel">
          <div className="chat-header">
            <div className="chat-heading">
              <BrainCircuit size={20} />

              <div>
                <strong>Nexus Intelligence</strong>
                <small>Evidence-grounded RAG</small>
              </div>
            </div>

            <select
              value={mode}
              disabled={busy}
              onChange={(e) =>
                setMode(e.target.value)
              }
            >
              <option value="semantic">
                Semantic search
              </option>

              <option value="hybrid">
                Hybrid search
              </option>

              <option value="reranked">
                Hybrid + reranking
              </option>
            </select>
          </div>

          <div className="chat-messages">
            {loading ? (
              <Loading text="Loading conversation..." />
            ) : (
              <>
                {!messages.length && !busy && (
                  <div className="chat-welcome">
                    <div className="welcome-icon">
                      <Sparkles size={30} />
                    </div>

                    <h2>What would you like to know?</h2>

                    <p>
                      Ask about company policies,
                      documents and business information.
                    </p>

                    <div className="suggestion-grid">
                      {suggestions.map((item) => (
                        <button
                          key={item}
                          onClick={() => ask(item)}
                        >
                          {item}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {messages.map((message) => (
                  <ChatMessage
                    key={message.id}
                    message={message}
                  />
                ))}

                {busy && (
                  <div className="thinking-state">
                    <LoaderCircle
                      size={19}
                      className="animate-spin"
                    />

                    <div>
                      <strong>
                        Processing your question...
                      </strong>

                      <small>
                        Authorized retrieval and local
                        AI inference · {elapsed}s elapsed
                      </small>
                    </div>
                  </div>
                )}
              </>
            )}

            <div ref={bottomRef} />
          </div>

          <form
            className="chat-composer"
            onSubmit={(event) => {
              event.preventDefault();
              ask();
            }}
          >
            <div className="composer-input">
              <textarea
                rows={2}
                maxLength={4000}
                placeholder="Ask your enterprise knowledge..."
                value={question}
                onChange={(e) =>
                  setQuestion(e.target.value)
                }
                onKeyDown={(event) => {
                  if (
                    event.key === "Enter" &&
                    !event.shiftKey &&
                    !event.nativeEvent.isComposing
                  ) {
                    event.preventDefault();
                    ask();
                  }
                }}
              />

              <button
                className="btn btn-primary"
                aria-label="Send message"
                disabled={
                  busy ||
                  loading ||
                  !question.trim()
                }
              >
                <Send size={19} />
              </button>
            </div>

            <small>
              Responses use authorized documents.
              Verify important information against
              the cited evidence.
            </small>
          </form>
        </section>
      </div>
    </>
  );
}
