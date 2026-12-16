# Infal for Visual Studio Code (`editors/vscode-infal`)

Zero-dependency VS Code extension for **Infal** (`.infal`, `.infal.md`, `.pons`):

- **4-Language Controlled Natural Language Highlighting**: Chinese (`#方法`, `#底线`, `#需求`), English (`#fn`, `#policy`, `#req`), Japanese (`#関数`, `#方針`, `#要件`), and Spanish (`#funcion`, `#politica`, `#requisito`).
- **Live Language Server (`infal lsp`)**: real-time diagnostics (type, effect, taint, symbolic proof), cursor-aware completion, hover (user + cross-file + stdlib/capability docs), go-to-definition across `#引入`/`#import`, and 1-hunk `repairPatch` Quick-Fix CodeActions.

## Local Install (Zero `npm install` Required)

Copy or symlink this folder into your VS Code extensions directory, or launch directly with:

```bash
code --extensionDevelopmentPath=editors/vscode-infal
```

Configure `infal.binaryPath` in VS Code Settings if `infal` is not on your `PATH`.
