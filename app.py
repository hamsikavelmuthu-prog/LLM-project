import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from dotenv import load_dotenv  # pyright: ignore[reportMissingImports]
from groq import Groq  # pyright: ignore[reportMissingImports]

DEFAULT_MODEL = "openai/gpt-oss-20b"
HOST = "127.0.0.1"
DEFAULT_PORT = 8501

STYLE_INSTRUCTIONS = {
    "Bullet Points": "Summarize the following text into clear, concise bullet points.",
    "Short Paragraph": "Summarize the following text into a short, easy-to-read paragraph (3-4 sentences).",
    "Detailed Summary": "Provide a thorough yet concise summary covering all key ideas and takeaways.",
}

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI Text Summariser</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #f5f7fb;
      color: #1f2937;
      padding: 32px 16px;
    }
    .container {
      max-width: 760px;
      margin: 0 auto;
      background: #ffffff;
      border-radius: 14px;
      padding: 28px;
      box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
    }
    h1 { margin: 0 0 4px; font-size: 28px; }
    .subtitle { margin: 0 0 22px; color: #6b7280; font-size: 14px; }
    label { display: block; font-weight: 600; margin: 14px 0 6px; font-size: 14px; }
    select, textarea {
      width: 100%;
      padding: 12px;
      border: 1px solid #d1d5db;
      border-radius: 8px;
      font-size: 15px;
      font-family: inherit;
    }
    textarea { min-height: 200px; resize: vertical; line-height: 1.5; }
    select:focus, textarea:focus {
      outline: none;
      border-color: #2563eb;
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
    }
    .actions {
      display: flex;
      gap: 10px;
      margin-top: 16px;
      align-items: center;
    }
    button {
      background: #2563eb;
      color: #ffffff;
      border: none;
      border-radius: 8px;
      padding: 11px 20px;
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
    }
    button:hover { background: #1d4ed8; }
    button:disabled { background: #93c5fd; cursor: not-allowed; }
    .secondary-btn {
      background: #e5e7eb;
      color: #1f2937;
    }
    .secondary-btn:hover { background: #d1d5db; }
    .status { font-size: 14px; color: #6b7280; }
    .error {
      margin-top: 16px;
      padding: 12px 14px;
      background: #fef2f2;
      color: #991b1b;
      border: 1px solid #fecaca;
      border-radius: 8px;
      display: none;
    }
    .output-card {
      margin-top: 22px;
      padding: 16px;
      background: #f9fafb;
      border: 1px solid #e5e7eb;
      border-radius: 10px;
      display: none;
    }
    .output-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
    }
    .output-header h2 { margin: 0; font-size: 17px; }
    .summary-text {
      margin: 0;
      white-space: pre-wrap;
      line-height: 1.6;
      font-size: 15px;
      user-select: text;
      -webkit-user-select: text;
    }
  </style>
</head>
<body>
  <div class="container">
    <h1>AI Text Summariser</h1>
    <p class="subtitle">Powered by Groq</p>

    <label for="style">Summary Style</label>
    <select id="style">
      <option value="Bullet Points">Bullet Points</option>
      <option value="Short Paragraph">Short Paragraph</option>
      <option value="Detailed Summary">Detailed Summary</option>
    </select>

    <label for="text">Paste the text you want to summarize</label>
    <textarea id="text" placeholder="Paste an article, notes, or paragraph here..."></textarea>

    <div class="actions">
      <button id="summarizeBtn" onclick="summarize()">Summarize</button>
      <button class="secondary-btn" onclick="clearAll()">Clear</button>
      <span class="status" id="status"></span>
    </div>

    <div class="error" id="errorBox"></div>

    <div class="output-card" id="outputCard">
      <div class="output-header">
        <h2>Summary</h2>
        <button class="secondary-btn" id="copyBtn" onclick="copySummary()">Copy</button>
      </div>
      <p class="summary-text" id="summaryText"></p>
    </div>
  </div>

  <script>
    async function summarize() {
      const text = document.getElementById("text").value;
      const style = document.getElementById("style").value;
      const btn = document.getElementById("summarizeBtn");
      const status = document.getElementById("status");
      const errorBox = document.getElementById("errorBox");
      const outputCard = document.getElementById("outputCard");
      const summaryText = document.getElementById("summaryText");

      errorBox.style.display = "none";
      if (!text.trim()) {
        errorBox.textContent = "Please enter some text to summarize.";
        errorBox.style.display = "block";
        return;
      }

      btn.disabled = true;
      status.textContent = "Generating summary...";
      outputCard.style.display = "none";

      try {
        const res = await fetch("/summarize", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, style })
        });
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.error || "Failed to generate summary.");
        }
        summaryText.textContent = data.summary;
        outputCard.style.display = "block";
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.style.display = "block";
      } finally {
        btn.disabled = false;
        status.textContent = "";
      }
    }

    function clearAll() {
      document.getElementById("text").value = "";
      document.getElementById("errorBox").style.display = "none";
      document.getElementById("outputCard").style.display = "none";
    }

    async function copySummary() {
      const summary = document.getElementById("summaryText").textContent;
      const copyBtn = document.getElementById("copyBtn");
      let copied = false;

      if (navigator.clipboard && window.isSecureContext) {
        try {
          await navigator.clipboard.writeText(summary);
          copied = true;
        } catch (e) {
          copied = false;
        }
      }

      if (!copied) {
        const helper = document.createElement("textarea");
        helper.value = summary;
        helper.style.position = "fixed";
        helper.style.left = "-9999px";
        document.body.appendChild(helper);
        helper.focus();
        helper.select();
        try {
          copied = document.execCommand("copy");
        } catch (e) {
          copied = false;
        }
        document.body.removeChild(helper);
      }

      copyBtn.textContent = copied ? "Copied!" : "Press Ctrl+C";
      setTimeout(() => {
        copyBtn.textContent = "Copy";
      }, 2000);
    }
  </script>
</body>
</html>
"""


def summarize_text(text: str, style: str, api_key: str) -> str:
    """Send text to the Groq API and return the generated summary."""
    instruction = STYLE_INSTRUCTIONS.get(style, STYLE_INSTRUCTIONS["Bullet Points"])
    client = Groq(api_key=api_key)
    completion = client.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are a helpful AI assistant that writes accurate, clear summaries.",
            },
            {
                "role": "user",
                "content": f"{instruction}\n\nText:\n{text}",
            },
        ],
        temperature=0.3,
        max_tokens=1024,
    )
    return completion.choices[0].message.content or ""


class SummariserHandler(BaseHTTPRequestHandler):
    """HTTP request handler serving the UI and the /summarize endpoint."""

    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path != "/":
            self.send_error(404, "Not Found")
            return
        body = HTML_PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        if self.path != "/summarize":
            self._send_json(404, {"error": "Endpoint not found."})
            return

        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length)
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON request."})
            return

        text = str(data.get("text", "")).strip()
        style = str(data.get("style", "Bullet Points"))
        if not text:
            self._send_json(400, {"error": "Please enter some text to summarize."})
            return

        # Reload .env per request so key edits take effect without restarting.
        load_dotenv(override=True)
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        if not api_key or api_key == "your_groq_api_key_here":
            self._send_json(400, {"error": "Add your real GROQ_API_KEY in the .env file first."})
            return

        try:
            summary = summarize_text(text, style, api_key)
        except Exception as exc:
            self._send_json(500, {"error": f"Groq API error: {exc}"})
            return

        self._send_json(200, {"summary": summary})

    def log_message(self, format: str, *args) -> None:
        return


def create_server() -> HTTPServer:
    """Bind to DEFAULT_PORT, or fall back to an ephemeral port if it is busy."""
    try:
        return HTTPServer((HOST, DEFAULT_PORT), SummariserHandler)
    except OSError:
        return HTTPServer((HOST, 0), SummariserHandler)


def main() -> None:
    """Start the local web server and open the UI in the default browser."""
    server = create_server()
    url = f"http://{HOST}:{server.server_port}"
    print(f"AI Text Summariser running at {url}")
    print("Press Ctrl+C in this terminal to stop.")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.server_close()


if __name__ == "__main__":
    main()
