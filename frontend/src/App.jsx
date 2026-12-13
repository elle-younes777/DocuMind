
import { useState, useEffect, useRef } from "react";
import "./App.css";

const API = import.meta.env.DEV
  ? "http://127.0.0.1:8000"
  : "";

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, options);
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
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  const [viewer, setViewer] = useState(null);
  const [pageLoading, setPageLoading] = useState(false);
  const [pageError, setPageError] = useState("");

  const fileInput = useRef(null);
  const chatEnd = useRef(null);

  useEffect(() => {
    request("/documents")
      .then(setDocuments)
      .catch((error) => setError(error.message));
  }, []);

  useEffect(() => {
    chatEnd.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, busy]);

  async function uploadDocument(event) {
    const file = event.target.files[0];

    if (!file || busy || pageLoading) return;

    setBusy("Uploading document...");
    setError("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const document = await request("/documents", {
        method: "POST",
        body: formData
      });

      setDocuments((previous) => [document, ...previous]);
      setSelectedDocument(document);
      setMessages([]);
      setQuestion("");
      setViewer(null);
      setPageError("");

    } catch (error) {
      setError(error.message);

    } finally {
      setBusy("");
      event.target.value = "";
    }
  }

  async function selectDocument(document) {
    if (busy || pageLoading) return;

    setSelectedDocument(document);
    setMessages([]);
    setQuestion("");
    setViewer(null);
    setPageError("");
    setError("");
    setBusy("Loading conversation...");

    try {
      const history = await request(
        `/documents/${document.id}/messages`
      );

      setMessages(history);

    } catch (error) {
      setError(error.message);

    } finally {
      setBusy("");
    }
  }

  async function removeDocument(document) {
    if (busy || pageLoading) return;

    if (!window.confirm(`Delete ${document.filename}?`)) {
      return;
    }

    setBusy("Deleting document...");
    setError("");

    try {
      await request(`/documents/${document.id}`, {
        method: "DELETE"
      });

      setDocuments((previous) =>
        previous.filter((item) => item.id !== document.id)
      );

      if (selectedDocument?.id === document.id) {
        setSelectedDocument(null);
        setMessages([]);
        setQuestion("");
        setViewer(null);
      }

    } catch (error) {
      setError(error.message);

    } finally {
      setBusy("");
    }
  }

  async function clearConversation() {
    if (!selectedDocument || busy) return;

    if (!window.confirm("Clear this conversation permanently?")) {
      return;
    }

    setBusy("Clearing conversation...");
    setError("");

    try {
      await request(
        `/documents/${selectedDocument.id}/messages`,
        { method: "DELETE" }
      );

      setMessages([]);
      setQuestion("");

    } catch (error) {
      setError(error.message);

    } finally {
      setBusy("");
    }
  }

  async function openPage(page) {
    if (!selectedDocument || pageLoading) return;

    if (page < 1 || page > selectedDocument.total_pages) {
      return;
    }

    setPageLoading(true);
    setPageError("");

    try {
      const data = await request(
        `/documents/${selectedDocument.id}/pages/${page}`
      );

      setViewer(data);

    } catch (error) {
      setPageError(error.message);

    } finally {
      setPageLoading(false);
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
      { role: "user", content: currentQuestion }
    ]);

    setQuestion("");
    setBusy("Analyzing your document...");
    setError("");

    const formData = new FormData();
    formData.append("question", currentQuestion);

    try {
      const data = await request(
        `/documents/${selectedDocument.id}/ask`,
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

      setQuestion(currentQuestion);

    } finally {
      setBusy("");
    }
  }

  function renderAnswer(message) {
    if (message.role !== "assistant") {
      return message.content;
    }

    const parts = message.content.split(
      /(\[Page\s+\d+\])/gi
    );

    return parts.map((part, index) => {
      const match = part.match(
        /^\[Page\s+(\d+)\]$/i
      );

      if (!match) return part;

      const page = Number(match[1]);

      if (!message.sources?.includes(page)) {
        return part;
      }

      return (
        <button
          key={index}
          className="inline-citation"
          disabled={pageLoading}
          onClick={() => openPage(page)}
        >
          Page {page}
        </button>
      );
    });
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
          disabled={!!busy || pageLoading}
          onClick={() => fileInput.current.click()}
        >
          + Upload PDF
        </button>

        <input
          ref={fileInput}
          type="file"
          accept=".pdf"
          onChange={uploadDocument}
          hidden
        />

        <p className="section-label">
          YOUR DOCUMENTS ({documents.length})
        </p>

        <div className="document-list">
          {documents.length === 0 && (
            <p className="muted">No saved documents</p>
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
                disabled={!!busy || pageLoading}
                onClick={() => selectDocument(document)}
              >
                <span>PDF</span>
                <p>{document.filename}</p>
                <small>{document.total_pages} pages</small>
              </button>

              <button
                className="delete-button"
                disabled={!!busy || pageLoading}
                onClick={() => removeDocument(document)}
                aria-label={`Delete ${document.filename}`}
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
          DocuMind v0.7.0
          <small>Intelligence upgrade</small>
        </div>
      </aside>

      <main className="main">
        <header className="header">
          <div className="header-title">
            <h3>Document Assistant</h3>
            <span>
              {selectedDocument
                ? selectedDocument.filename
                : "AI Workspace"}
            </span>
          </div>

          {selectedDocument && (
            <div className="header-actions">
              <button
                className="secondary-button"
                disabled={pageLoading || !!busy}
                onClick={() => openPage(1)}
              >
                View document
              </button>

              <button
                className="secondary-button"
                disabled={!!busy || !messages.length}
                onClick={clearConversation}
              >
                Clear chat
              </button>
            </div>
          )}
        </header>

        <div className="chat">

          {!messages.length && !busy && (
            <div className="welcome">
              <div className="welcome-icon">D</div>

              <h1>Your documents, reimagined.</h1>

              <p>
                {selectedDocument
                  ? "Explore your document with intelligent answers."
                  : "Upload or select a PDF to get started."}
              </p>

              <div className="suggestions">
                {[
                  "What is this document about?",
                  "Summarize the main ideas.",
                  "Explain the key concepts."
                ].map((suggestion) => (
                  <button
                    key={suggestion}
                    disabled={!selectedDocument || !!busy}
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

              <p>{renderAnswer(message)}</p>

              {message.sources?.length > 0 && (
                <div className="sources">
                  <small>Source references</small>

                  {message.sources.map((page) => (
                    <button
                      key={page}
                      disabled={pageLoading}
                      onClick={() => openPage(page)}
                    >
                      Page {page} ↗
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}

          {busy && (
            <div className="loading">
              <span className="spinner" />
              {busy}
            </div>
          )}

          <div ref={chatEnd} />
        </div>

        {pageError && (
          <p className="error-text">{pageError}</p>
        )}

        <form
          className="question-form"
          onSubmit={askQuestion}
        >
          <input
            value={question}
            maxLength={2000}
            onChange={(event) =>
              setQuestion(event.target.value)
            }
            placeholder={
              selectedDocument
                ? "Ask your document..."
                : "Select a document first..."
            }
            disabled={!selectedDocument || !!busy}
          />

          <button
            type="submit"
            aria-label="Send question"
            disabled={
              !selectedDocument ||
              !question.trim() ||
              !!busy
            }
          >
            ↑
          </button>
        </form>

        <footer>
          AI-generated answers may contain mistakes.
          Verify important information using sources.
        </footer>
      </main>

      {(viewer || pageLoading) && (
        <aside className="source-panel">

          <div className="source-header">
            <div>
              <h3>Source viewer</h3>
              <small>Extracted document text</small>
            </div>

            <button
              className="close-viewer"
              disabled={pageLoading}
              onClick={() => setViewer(null)}
              aria-label="Close source viewer"
            >
              ×
            </button>
          </div>

          {pageLoading && (
            <div className="loading">Loading page...</div>
          )}

          {viewer && (
            <>
              <div className="page-navigation">
                <button
                  disabled={viewer.page <= 1 || pageLoading}
                  onClick={() => openPage(viewer.page - 1)}
                >
                  ‹
                </button>

                <span>
                  Page {viewer.page} of {viewer.total_pages}
                </span>

                <button
                  disabled={
                    viewer.page >= viewer.total_pages ||
                    pageLoading
                  }
                  onClick={() => openPage(viewer.page + 1)}
                >
                  ›
                </button>
              </div>

              <div className="page-paper">
                <div className="paper-heading">
                  {selectedDocument?.filename}
                </div>

                <p>
                  {viewer.text.trim()
                    ? viewer.text
                    : "No extractable text on this page."}
                </p>

                <div className="paper-number">
                  {viewer.page}
                </div>
              </div>
            </>
          )}

        </aside>
      )}
    </div>
  );
}

export default App;
