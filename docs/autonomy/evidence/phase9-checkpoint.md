# Phase 9 real director benchmark

The existing CLIPPS preview and offline fallback remain usable without Ollama. Phase 9 uses one optional model, [Qwen2.5 1.5B Instruct](https://ollama.com/library/qwen2.5:1.5b), Q4_K_M, Apache 2.0, tag digest prefix `65ec06548149`, model download 986 MB. Ollama's [Windows instructions](https://docs.ollama.com/windows) specify at least 4 GB for the runtime in addition to model storage. Record the tag digest and Ollama version for every experiment. The hosted run uses the official Linux distribution and explicitly binds its local API to loopback.

The target Windows GPU was visible as GTX 1660 SUPER with 6144 MiB and driver 616.56. One idle-before-test reading showed 2665 MiB already allocated. This managed session has no installed Ollama executable or cached weights and cannot install to E:. The GPU reading is a preflight observation, not inference VRAM.

## Physical Windows replay

Use the [isolated Windows preview instructions](../../../WINDOWS_PREVIEW.md). Python and FFmpeg binaries at the E: paths in that guide were confirmed present. Leave the existing installation intact. Once the preview starts, use its disconnected browser workflow first. For the separate model experiment, extract the official Windows standalone Ollama distribution into `E:\CLIPPS-Preview\Ollama` and open PowerShell:

```powershell
$env:OLLAMA_MODELS = 'E:\CLIPPS-Preview\ollama-models'
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_NUM_PARALLEL = '1'
& 'E:\CLIPPS-Preview\Ollama\ollama.exe' serve
```

In a second PowerShell window, while connected, run:

```powershell
& 'E:\CLIPPS-Preview\Ollama\ollama.exe' pull qwen2.5:1.5b
& 'E:\CLIPPS-Preview\Ollama\ollama.exe' list
```

After staging finishes, disconnect before production. Run the same interview twice using the same clip count and default settings, once with the environment variable clear and again with `$env:CLIPPS_DIRECTOR_OLLAMA_MODEL = 'qwen2.5:1.5b'` set before starting CLIPPS. Relaunch between runs. Use playback and clip-scoped Feedback → Revision for the selected model result if it delivered one. Keep the original transcript and project folders from both runs. In a separate shell record GPU usage once per second:

```powershell
nvidia-smi --query-gpu=timestamp,memory.used,memory.total --format=csv -l 1
```

Log the idle GPU reading and peak during the director stage. Ollama's load, prompt evaluation, generation and total duration are reported in nanoseconds in the job or plan. The same report records prompt and completion token counts. Capture Ollama process working set during the stage, including model-runner processes, and record any background GPU workload before comparing results.

## Decision and review limits

The director may now propose the immediately adjacent complete cue before or after a candidate, using only offered cue IDs. Duration, proximity and overlap checks precede rendering. An extension preserves all selected dialogue. Candidates with preplanned assets or unsupported framing stay on their original boundaries. Unverified false-start cuts, new graphics, and replacement names or values remain out of scope for this increment. Original captions and dialogue remain the source record. Review the suspicious monetary value against the audio or an authoritative transcript before any correction.

Record complete outputs and distinguish an accepted plan, a valid abstention and a fallback. A clip-scoped revision does not approve a general preference. Quality approval requires full independent playback with sound and a held-out recording beyond the development comparison.

## Verified results on December 8, 2026

- [Hosted 90-second attempt](https://github.com/gilronald14/clipps/actions/runs/48036502118) timed out and returned three heuristic fallback Shorts, separately labeled from the three baseline Shorts.
- The [240-second retry](https://github.com/gilronald14/clipps/actions/runs/48037371595) completed real Qwen inference. Ollama reported 1.29 s model load, 108.88 s prompt evaluation, 29.99 s generation and 140.17 s total for 7,568 prompt tokens and 393 generated tokens. Configured context was 8,192 tokens. Validation rejected the response, and the [evidence archive](https://github.com/gilronald14/clipps/actions/runs/48037371595/artifacts/16157084279) contains three baseline and three fallback renders. The baseline took 110.84 s and the attempted director run with cached transcription took 231.75 s including fallback. Neither a model-directed render nor its feedback revision was produced. The process-name RSS sample did not verify model-runner memory. Model RAM, target-PC VRAM and quality gains remain unmeasured.
- The [eight new DeBERTa diagnostics](https://github.com/gilronald14/clipps/actions/runs/48036502093) scored 4/8, tied with lexical overlap. The model falsely approved a price increase after the speaker had attributed the percentage to unit sales. That false approval survived a 0.99 entailment threshold. Production defaults remain unchanged.
- Windows local regression passed 57 tests. [Windows and Linux hosted regressions](https://github.com/gilronald14/clipps/actions/runs/48037371581) passed after the bounded timeout change. Independent full audiovisual review, an actual Windows model run, a model-directed revision, and held-out generalization remain open.
