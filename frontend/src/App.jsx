
import { useState, useRef, useEffect } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

async function request(url, options = {}) {
  const response = await fetch(url, options);

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : `Request failed: ${response.status}`
    );
  }

  return data;
}

function App() {
  const [documents, setDocuments] = useState([]);
  const [selectedDocument, setSelectedDocument] = useState(null);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [managing, setManaging] = useState(false);
  const [error, setError] = useState("");

  const fileInput = useRef(null);
  const chatEnd = useRef(null);

  const busy = loading || uploading || historyLoading || managing;

  useEffect(() => {
    request(`${API}/documents`)
      .then(setDocuments)
      .catch((error) => setError(error.message));
  }, []);

  useEffect(() => {
    chatEnd.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);

  async function handleFile(event) {
    const file = event.target.files[0];

    if (!file || busy) return;

    setUploading(true);
    setError("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const data = await request(`${API}/documents`, {
        method: "POST",
        body: formData
      });

      setDocuments((previous) => [data, ...previous]);
      setSelectedDocument(data);
      setMessages([]);
      setQuestion("");

    } catch (error) {
      setError(error.message);

    } finally {
      setUploading(false);
      event.target.value = "";
    }
  }

  async function selectDocument(document) {
    if (busy) return;

    setSelectedDocument(document);
    setMessages([]);
    setQuestion("");
    setError("");
    setHistoryLoading(true);

    try {
      const data = await request(
        `${API}/documents/${document.id}/messages`
      );

      setMessages(data);

    } catch (error) {
      setError(error.message);

    } finally {
      setHistoryLoading(false);
    }
  }

  async function removeDocument(document) {
    if (busy) return;

    if (!window.confirm(`Delete ${document.filename}?`)) {
      return;
    }

    setManaging(true);
    setError("");

    try {
      await request(
        `${API}/documents/${document.id}`,
        { method: "DELETE" }
      );

      setDocuments((previous) =>
        previous.filter(
          (item) => item.id !== document.id
        )
      );

      if (selectedDocument?.id === document.id) {
        setSelectedDocument(null);
        setMessages([]);
        setQuestion("");
      }

    } catch (error) {
      setError(error.message);

    } finally {
      setManaging(false);
    }
  }

  async function clearConversation() {
    if (!selectedDocument || busy) return;

    if (!window.confirm("Clear this conversation permanently?")) {
      return;
    }

    setManaging(true);
    setError("");

    try {
      await request(
        `${API}/documents/${selectedDocument.id}/messages`,
        { method: "DELETE" }
      );

      setMessages([]);
      setQuestion("");

    } catch (error) {
      setError(error.message);

    } finally {
      setManaging(false);
    }
  }

  async function askQuestion(event) {
    event.preventDefault();

    if (!selectedDocument || !question.trim() || busy) {
      return;
    }

    const currentQuestion = question.trim();

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        content: currentQuestion
      }
    ]);

    setQuestion("");
    setLoading(true);
    setError("");

    const formData = new FormData();
    formData.append("question", currentQuestion);

    try {
      const data = await request(
        `${API}/documents/${selectedDocument.id}/ask`,
        {
          method: "POST",
          body: formData
        }
      );

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.answer,
          sources: data.sources || []
        }
      ]);

    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: "error",
          content: error.message
        }
      ]);

    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">

      <aside className="sidebar">

        <div className="brand">
          <div className="logo">D</div>
          <h2>DocuMind</h2>
        </div>

        <button
          className="upload-button"
          disabled={busy}
          onClick={() => fileInput.current.click()}
        >
          {uploading ? "Uploading..." : "+ Upload PDF"}
        </button>

        <input
          ref={fileInput}
          type="file"
          accept=".pdf"
          onChange={handleFile}
          hidden
        />

        <p className="section-label">
          YOUR DOCUMENTS ({documents.length})
        </p>

        <div className="document-list">

          {documents.length === 0 && (
            <p className="muted">
              No saved documents
            </p>
          )}

          {documents.map((document) => (
            <div
              key={document.id}
              className={`document ${
                selectedDocument?.id === document.id
                  ? "active-document"
                  : ""
              }`}
            >

              <button
                className="document-select"
                disabled={busy}
                onClick={() => selectDocument(document)}
              >
                <span>PDF</span>
                <p>{document.filename}</p>
                <small>
                  {document.total_pages} pages
                </small>
              </button>

              <button
                className="delete-button"
                disabled={busy}
                aria-label={`Delete ${document.filename}`}
                onClick={() => removeDocument(document)}
              >
                ×
              </button>

            </div>
          ))}

        </div>

        {error && (
          <p className="error-text">{error}</p>
        )}

        <div className="sidebar-footer">
          DocuMind v0.6.0
        </div>

      </aside>

      <main className="main">

        <header className="header">

          <h3>Document Assistant</h3>

          <span>
            {selectedDocument
              ? selectedDocument.filename
              : "AI Workspace"}
          </span>

          {selectedDocument && (
            <button
              className="clear-chat"
              disabled={busy || messages.length === 0}
              onClick={clearConversation}
            >
              Clear chat
            </button>
          )}

        </header>

        <div className="chat">

          {historyLoading && (
            <div className="loading">
              Loading conversation...
            </div>
          )}

          {messages.length === 0 && !historyLoading && (
            <div className="welcome">

              <div className="welcome-icon">D</div>

              <h1>Your documents, reimagined.</h1>

              <p>
                {selectedDocument
                  ? "Ask anything about your selected document."
                  : "Upload or select a document to get started."}
              </p>

              <div className="suggestions">
                {[
                  "What is this document about?",
                  "Summarize the main ideas.",
                  "Explain the key concepts."
                ].map((suggestion) => (
                  <button
                    key={suggestion}
                    disabled={!selectedDocument || busy}
                    onClick={() => setQuestion(suggestion)}
                  >
                    {suggestion}
                  </button>
                ))}
              </div>

            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`message ${message.role}`}
            >

              <div className="message-label">
                {message.role === "user"
                  ? "You"
                  : message.role === "error"
                  ? "Error"
                  : "DocuMind AI"}
              </div>

              <p>{message.content}</p>

              {message.sources?.length > 0 && (
                <div className="sources">
                  {message.sources.map((page) => (
                    <span key={page}>
                      Page {page}
                    </span>
                  ))}
                </div>
              )}

            </div>
          ))}

          {loading && (
            <div className="loading">
              Analyzing your document...
            </div>
          )}

          <div ref={chatEnd} />

        </div>

        <form
          className="question-form"
          onSubmit={askQuestion}
        >

          <input
            value={question}
            onChange={(event) =>
              setQuestion(event.target.value)
            }
            placeholder={
              selectedDocument
                ? "Ask your document..."
                : "Select a document first..."
            }
            disabled={!selectedDocument || busy}
          />

          <button
            type="submit"
            aria-label="Send question"
            disabled={
              !selectedDocument ||
              !question.trim() ||
              busy
            }
          >
            ↑
          </button>

        </form>

        <footer>
          AI-generated answers may contain mistakes.
          Verify important information.
        </footer>

      </main>

    </div>
  );
}

export default App;
