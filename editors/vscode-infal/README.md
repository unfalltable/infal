# Infal for Visual Studio Code (`editors/vscode-infal`)

Zero-dependency VS Code extension for **Infal** (`.infal`, `.infal.md`):

- **4-Language Full-Sentence Controlled Natural Language Highlighting**: Chinese (`程序：`, `定义方法`, `底线：`, `需求`), English (`program:`, `fn`, `policy:`, `req`), Japanese, and Spanish (including `#`-prefixed compatibility directives).
- **Live Language Server (`infal lsp`)**: real-time diagnostics (type, effect, taint, symbolic proof), cursor-aware completion, hover (user + cross-file + stdlib/capability docs), go-to-definition across `#引入`/`#import`, and 1-hunk `repairPatch` Quick-Fix CodeActions.

## Local Install (Zero `npm install` Required)

Copy or symlink this folder into your VS Code extensions directory, or launch directly with:

```bash
code --extensionDevelopmentPath=editors/vscode-infal
```

Configure `infal.binaryPath` in VS Code Settings if `infal` is not on your `PATH`.
