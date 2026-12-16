// Zero-dependency VS Code Language Server (LSP) client for Infal (`infal lsp`).
// Connects over stdio JSON-RPC (`Content-Length` framing) and wires live diagnostics,
// completion, hover, go-to-definition, and 1-hunk repairPatch quick-fix code actions.

"use strict";

const vscode = require("vscode");
const { spawn } = require("child_process");

class InfalLspBridge {
  constructor(binaryPath, cwd, outputChannel, diagCollection) {
    this.binaryPath = binaryPath;
    this.cwd = cwd;
    this.output = outputChannel;
    this.diags = diagCollection;
    this.proc = null;
    this.buf = Buffer.alloc(0);
    this.nextId = 1;
    this.pending = new Map();
    this.initialized = false;
  }

  start() {
    if (this.proc) {
      return;
    }
    this.proc = spawn(this.binaryPath, ["lsp"], {
      cwd: this.cwd,
      stdio: ["pipe", "pipe", "pipe"],
    });
    this.proc.stdout.on("data", (chunk) => this._onData(chunk));
    this.proc.stderr.on("data", (chunk) => {
      this.output.append(chunk.toString("utf8"));
    });
    this.proc.on("exit", (code) => {
      this.output.appendLine(`[infal-lsp] exited with code ${code}`);
      for (const [, entry] of this.pending) {
        entry.reject(new Error(`infal lsp exited (${code})`));
      }
      this.pending.clear();
      this.proc = null;
      this.initialized = false;
    });
  }

  async initialize(rootUri) {
    this.start();
    const res = await this.request("initialize", {
      processId: process.pid,
      rootUri: rootUri || null,
      capabilities: {
        textDocument: {
          completion: { completionItem: { snippetSupport: false } },
          hover: { contentFormat: ["markdown", "plaintext"] },
          codeAction: { codeActionLiteralSupport: { codeActionKind: { valueSet: ["quickfix"] } } },
        },
      },
    });
    this.notify("initialized", {});
    this.initialized = true;
    return res;
  }

  _send(msg) {
    if (!this.proc || !this.proc.stdin.writable) {
      return;
    }
    const body = Buffer.from(JSON.stringify(msg), "utf8");
    const header = Buffer.from(`Content-Length: ${body.length}\r\n\r\n`, "ascii");
    this.proc.stdin.write(Buffer.concat([header, body]));
  }

  notify(method, params) {
    this._send({ jsonrpc: "2.0", method, params });
  }

  request(method, params) {
    return new Promise((resolve, reject) => {
      if (!this.proc) {
        reject(new Error("infal lsp process not running"));
        return;
      }
      const id = this.nextId++;
      this.pending.set(id, { resolve, reject });
      this._send({ jsonrpc: "2.0", id, method, params });
    });
  }

  _onData(chunk) {
    this.buf = Buffer.concat([this.buf, chunk]);
    while (true) {
      const sep = this.buf.indexOf("\r\n\r\n");
      if (sep === -1) {
        return;
      }
      const headerStr = this.buf.slice(0, sep).toString("ascii");
      const m = /Content-Length:\s*(\d+)/i.exec(headerStr);
      if (!m) {
        this.buf = this.buf.slice(sep + 4);
        continue;
      }
      const len = parseInt(m[1], 10);
      const total = sep + 4 + len;
      if (this.buf.length < total) {
        return;
      }
      const bodyStr = this.buf.slice(sep + 4, total).toString("utf8");
      this.buf = this.buf.slice(total);
      try {
        this._handleMessage(JSON.parse(bodyStr));
      } catch (err) {
        this.output.appendLine(`[infal-lsp] JSON parse error: ${err.message}`);
      }
    }
  }

  _handleMessage(msg) {
    if (msg.id !== undefined && this.pending.has(msg.id)) {
      const entry = this.pending.get(msg.id);
      this.pending.delete(msg.id);
      if (msg.error) {
        entry.reject(new Error(msg.error.message || "LSP error"));
      } else {
        entry.resolve(msg.result);
      }
      return;
    }
    if (msg.method === "textDocument/publishDiagnostics" && msg.params) {
      const uri = vscode.Uri.parse(msg.params.uri);
      const list = (msg.params.diagnostics || []).map((d) => {
        const range = new vscode.Range(
          new vscode.Position(d.range.start.line, d.range.start.character),
          new vscode.Position(d.range.end.line, d.range.end.character)
        );
        const sev =
          d.severity === 2
            ? vscode.DiagnosticSeverity.Warning
            : d.severity === 3
            ? vscode.DiagnosticSeverity.Information
            : vscode.DiagnosticSeverity.Error;
        const diag = new vscode.Diagnostic(range, d.message, sev);
        diag.source = d.source || "infal";
        if (d.code !== undefined) {
          diag.code = d.code;
        }
        return diag;
      });
      this.diags.set(uri, list);
    }
  }

  async stop() {
    if (!this.proc) {
      return;
    }
    try {
      await this.request("shutdown", null);
      this.notify("exit", null);
    } catch (_) {
      // ignore shutdown race
    }
    if (this.proc) {
      this.proc.kill();
      this.proc = null;
    }
  }
}

let bridge = null;

function mapCompletionKind(k) {
  const table = {
    2: vscode.CompletionItemKind.Method,
    3: vscode.CompletionItemKind.Function,
    5: vscode.CompletionItemKind.Field,
    6: vscode.CompletionItemKind.Variable,
    14: vscode.CompletionItemKind.Keyword,
    15: vscode.CompletionItemKind.Snippet,
    22: vscode.CompletionItemKind.Struct,
  };
  return table[k] || vscode.CompletionItemKind.Text;
}

async function activate(context) {
  const cfg = vscode.workspace.getConfiguration("infal");
  const binaryPath = cfg.get("binaryPath", "infal");
  const folder = vscode.workspace.workspaceFolders && vscode.workspace.workspaceFolders[0];
  const cwd = folder ? folder.uri.fsPath : process.cwd();
  const output = vscode.window.createOutputChannel("Infal LSP");
  const diags = vscode.languages.createDiagnosticCollection("infal");
  context.subscriptions.push(output, diags);

  bridge = new InfalLspBridge(binaryPath, cwd, output, diags);
  try {
    await bridge.initialize(folder ? folder.uri.toString() : null);
  } catch (err) {
    output.appendLine(`[infal-lsp] failed to start '${binaryPath} lsp': ${err.message}`);
    return;
  }

  const syncOpen = (doc) => {
    if (doc.languageId !== "infal") {
      return;
    }
    bridge.notify("textDocument/didOpen", {
      textDocument: {
        uri: doc.uri.toString(),
        languageId: "infal",
        version: doc.version,
        text: doc.getText(),
      },
    });
  };
  vscode.workspace.textDocuments.forEach(syncOpen);

  context.subscriptions.push(
    vscode.workspace.onDidOpenTextDocument(syncOpen),
    vscode.workspace.onDidChangeTextDocument((e) => {
      if (e.document.languageId !== "infal") {
        return;
      }
      bridge.notify("textDocument/didChange", {
        textDocument: { uri: e.document.uri.toString(), version: e.document.version },
        contentChanges: [{ text: e.document.getText() }],
      });
    }),
    vscode.workspace.onDidCloseTextDocument((doc) => {
      if (doc.languageId !== "infal") {
        return;
      }
      diags.delete(doc.uri);
      bridge.notify("textDocument/didClose", {
        textDocument: { uri: doc.uri.toString() },
      });
    })
  );

  const selector = { language: "infal" };

  context.subscriptions.push(
    vscode.languages.registerCompletionItemProvider(
      selector,
      {
        async provideCompletionItems(doc, pos) {
          const items = await bridge.request("textDocument/completion", {
            textDocument: { uri: doc.uri.toString() },
            position: { line: pos.line, character: pos.character },
          });
          if (!Array.isArray(items)) {
            return [];
          }
          return items.map((it) => {
            const ci = new vscode.CompletionItem(it.label, mapCompletionKind(it.kind));
            ci.detail = it.detail || "";
            if (it.insertText) {
              ci.insertText = it.insertText;
            }
            return ci;
          });
        },
      },
      ".",
      "#",
      "：",
      ":"
    ),
    vscode.languages.registerHoverProvider(selector, {
      async provideHover(doc, pos) {
        const res = await bridge.request("textDocument/hover", {
          textDocument: { uri: doc.uri.toString() },
          position: { line: pos.line, character: pos.character },
        });
        if (!res || !res.contents) {
          return null;
        }
        const md = typeof res.contents === "string" ? res.contents : res.contents.value || "";
        return new vscode.Hover(new vscode.MarkdownString(md));
      },
    }),
    vscode.languages.registerDefinitionProvider(selector, {
      async provideDefinition(doc, pos) {
        const res = await bridge.request("textDocument/definition", {
          textDocument: { uri: doc.uri.toString() },
          position: { line: pos.line, character: pos.character },
        });
        if (!res || !res.uri || !res.range) {
          return null;
        }
        return new vscode.Location(
          vscode.Uri.parse(res.uri),
          new vscode.Range(
            new vscode.Position(res.range.start.line, res.range.start.character),
            new vscode.Position(res.range.end.line, res.range.end.character)
          )
        );
      },
    }),
    vscode.languages.registerCodeActionsProvider(selector, {
      async provideCodeActions(doc, range) {
        const res = await bridge.request("textDocument/codeAction", {
          textDocument: { uri: doc.uri.toString() },
          range: {
            start: { line: range.start.line, character: range.start.character },
            end: { line: range.end.line, character: range.end.character },
          },
          context: { diagnostics: [] },
        });
        if (!Array.isArray(res)) {
          return [];
        }
        return res.map((a) => {
          const action = new vscode.CodeAction(a.title, vscode.CodeActionKind.QuickFix);
          action.isPreferred = Boolean(a.isPreferred);
          if (a.edit && a.edit.changes) {
            const wsEdit = new vscode.WorkspaceEdit();
            for (const [uriStr, edits] of Object.entries(a.edit.changes)) {
              const targetUri = vscode.Uri.parse(uriStr);
              for (const ed of edits) {
                wsEdit.replace(
                  targetUri,
                  new vscode.Range(
                    new vscode.Position(ed.range.start.line, ed.range.start.character),
                    new vscode.Position(ed.range.end.line, ed.range.end.character)
                  ),
                  ed.newText
                );
              }
            }
            action.edit = wsEdit;
          }
          return action;
        });
      },
    })
  );
}

async function deactivate() {
  if (bridge) {
    await bridge.stop();
    bridge = null;
  }
}

module.exports = { activate, deactivate };
