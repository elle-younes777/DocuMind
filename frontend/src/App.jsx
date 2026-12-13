
import { useState, useRef } from "react";
import "./App.css";

function App() {
  const [file, setFile] = useState(null);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const fileInput = useRef(null);

  function handleFile(event) {
    const selectedFile = event.target.files[0];

    if (selectedFile) {
      setFile(selectedFile);
      setMessages([]);
    }
  }

  async function askQuestion(event) {
    event.preventDefault();

    if (!file || !question.trim() || loading) return;

    const currentQuestion = question.trim();

    setMessages((previous) => [
      ...previous,
      { role: "user", content: currentQuestion }
    ]);

    setQuestion("");
    setLoading(true);

    const formData = new FormData();

    formData.append("question", currentQuestion);
    formData.append("file", file);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/ask",
        {
          method: "POST",
          body: formData
        }
      );

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }

      const data = await response.json();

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
          disabled={loading}
          onClick={() => fileInput.current.click()}
        >
          + Upload PDF
        </button>

        <input
          ref={fileInput}
          type="file"
          accept=".pdf"
          onChange={handleFile}
          hidden
        />

        <p className="section-label">
          YOUR DOCUMENT
        </p>

        {file ? (
          <div className="document">
            <span>PDF</span>
            <p>{file.name}</p>
          </div>
        ) : (
          <p className="muted">
            No document uploaded
          </p>
        )}

        <div className="sidebar-footer">
          DocuMind v0.4.0
        </div>

      </aside>

      <main className="main">

        <header className="header">
          <h3>Document Assistant</h3>
          <span>AI Workspace</span>
        </header>

        <div className="chat">

          {messages.length === 0 && (
            <div className="welcome">
              <div className="welcome-icon">D</div>
              <h1>Your documents, reimagined.</h1>
              <p>
                Upload. Ask. Understand.
              </p>

              <div className="suggestions">
                {[
                  "What is this document about?",
                  "Summarize the main ideas.",
                  "Explain the key concepts."
                ].map((suggestion) => (
                  <button
                    key={suggestion}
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
              file
                ? "Ask your document..."
                : "Upload a PDF to get started..."
            }
            disabled={!file || loading}
          />

          <button
            type="submit"
            disabled={
              !file || !question.trim() || loading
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
