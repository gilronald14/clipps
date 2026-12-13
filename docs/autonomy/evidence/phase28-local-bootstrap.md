# Local experimental bootstrap (not an accepted release)

Owner requested an immediately usable route before ChatGPT Plus expires. The stable Phase 22 install at E:\CLIPPS-Preview and draft PR #3 are unchanged. The new bootstrap at commit `304bb03b357f1c71c6267db4a41ec1f34655cecd` automates the existing Phase 28 CPU procedure, with the exact Phase 28 source commit `0dfd5543848bbddc0171311499b1021752a2314d`. It is not a new semantic engine or a qualified production package.

Run in ordinary Windows PowerShell with network access and at least 8 GiB free on E:. Review the script before running. The default target must not exist. If it does, inspect it first; do not delete prior development data to force a reinstall. The optional DevelopmentRoot parameter selects a different new top-level E: folder.

```powershell
$setup = 'E:\Clipper-Finals\Setup-Experimental-AI-Preview.ps1'
curl.exe --fail --location --output $setup 'https://raw.githubusercontent.com/gilronald14/clipps/304bb03b357f1c71c6267db4a41ec1f34655cecd/tools/Setup-Experimental-AI-Preview.ps1'
if ($LASTEXITCODE -ne 0) { throw 'Setup script download failed.' }
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -Force
Unblock-File -LiteralPath $setup
& $setup -Launch
```

Copies models and cached speech data to isolated checkout, reuses existing Python and FFmpeg without installing packages, stages and checks the pinned CPU runtime and GGUF using the already hosted-tested helper, checks six local CPU probes and port cleanup, then generates a double-click experimental launcher. The ordinary Studio confirmation path is enabled, automatic unqualified edits remain disabled. The initial model download requires network; subsequent inference is designed to be local. Stop Studio with Ctrl+C from its console. The development workspace and port 8776 are separate from Phase 22.

The added wrapper itself has not been executed on Windows or qualified by CI in this chat; only the underlying Phase 28 staging helper has hosted evidence. Physical CPU/GPU, full browser revision time, independent semantic breadth, sound-on review, professional creative capabilities and reference learning are still open. This shortcut substitute is deliberately labeled development, not the official owner acceptance shortcut. Record local results in phase28-cpu.json and experimental-setup.json; do not treat the health probes as semantic acceptance. No merge, install, model download or local file write has been performed by this GitHub-only change. Hermes can continue from the original research branch with these results, or inspect this separate bootstrap branch if troubleshooting.
