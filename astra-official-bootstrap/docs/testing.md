# Release evidence and known limitations

| Version | Status | Evidence |
| --- | --- | --- |
| Linux 1.1.0 RC5 | Experimental release candidate | [GitHub assets and test report](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc5) |
| Linux 1.1.0 RC4 | Experimental release candidate | [GitHub assets](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc4), [CI log](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52426641089), [report](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/qa-rc4.json) |
| Windows x64 1.1.0 beta | Experimental release | [GitHub assets](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-windows-beta) |

## RC5 browser command verification

Real Qwen3 1.7B Q8 and 8B Q4_K_M model configurations, native WebKit browser fixture:

- **46/46 expected outcomes**, 23 per configuration.
- 42 successful actions, four safe refusals; these are capability-and-safety tests, not language-model accuracy tests.
- Browser actions made zero language-model calls.
- Median deterministic core command time: **5 ms**. Median end-to-end command time: **81.5 ms**.
- Measured RSS: **4209.7 MiB** and **9477.0 MiB**, respectively.
- One ordinary model-response probe per configuration: 875 ms / 3118 ms. Do not extrapolate this to all requests.
- Verify the observed page state; safe refusal is a successful test outcome when the expected behavior is refusal.

See `browser-qa.json`, `parser.json` and the real browser/fullscreen screenshots in the [RC5 release assets](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc5). Results concern the controlled fixture; actual websites may use other DOMs, access controls, or players. Physical audio hardware and real Groq calls are not covered by this suite.

## RC4 historical local benchmark

Qwen3 1.7B Q8, real 100-request test, no cloud or API key:
- 88/100 strictly accepted; 12 incorrect.
- Previous comparable RC2 score: 52/100.
- Median total response: 424.5 ms; median first token: 307 ms; p95 response: 789 ms.
- Median process RSS: 2278 MiB; peak RSS: 2309 MiB. This is inference process memory, not total system requirement.
- Actual installed GTK/X11 test, browser opening, independent desktop avatar, memory, deterministic calculations, synthetic voice test.

Qwen3 8B Q4_K_M was separately smoke-tested in a model-switch sequence. On the available CPU, this manager test observed approximately 7.57 GB process RSS and short responses of 3.405–8.098 seconds. It was **not** the same 100-request benchmark. No accuracy percentage is asserted for 8B.

## Not verified by this report

Physical microphone, Wayland, a real GPU, external Linux chessboard integration, GPT-OSS 120B/Groq API calls, server-side unique-IP counts, arbitrary real websites, and Windows installation on the current Linux test machine are not verified. Some synthetic voices also fail recognition. Browser and voice interactions vary by site, hardware and permissions. Do not advertise complete support based only on screenshots.

## Release gate

- Preserve original binaries and source archive and attach SHA-256.
- Separate a release candidate from a stable release.
- Check installation from the actual package, model/runtime startup, app entry point, action results and negative/security cases.
- Publish exact tests, hardware, sample size and limitations. Model scores are not interchangeable with deterministic skill tests.
- Never overwrite a historical release silently; create a new tag when changing a package.
