<div align="center">

# Astra OS

**A desktop AI companion: local models, voice, persistent personality and deterministic computer actions.**

[![Linux](https://img.shields.io/badge/Linux-1.1.0%20RC5-2ea44f)](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc5) [![Windows](https://img.shields.io/badge/Windows-1.1.0%20beta-0078D4)](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-windows-beta) [![Status](https://img.shields.io/badge/status-experimental-orange)](docs/testing.md)

[Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) · [Downloads and setup](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/#help) · [Русский](README.ru.md) · [Terms and privacy](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html)

<img alt="Astra OS Linux 1.1.0 RC4 chat — real execution" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-chat.png" width="920">

</div>

> Astra OS is an experimental desktop application, not an operating-system distribution. It is not affiliated with Astra Linux or the model vendors.

## What makes Astra different?

- Personality and local memory belong to the application, not to an individual language model.
- Local GGUF inference with llama.cpp; optional connections to compatible local services, or supported cloud APIs when the user explicitly selects that mode.
- Deterministic calculations, time and narrowly defined commands; the language model does not directly execute arbitrary OS commands.
- Animated desktop character, chat interface, local speech recognition and conversation mode.
- The Linux application uses a GTK/WebKit user interface with a separate browser window.
- Profiles and remembered data stay local in local mode, with an explicit choice of cloud or hybrid mode when necessary.

## Download

The current release files are preserved from the original publication. Before downloading, review the [terms and privacy policy](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html). The website provides an explicit acceptance checkbox; optional download statistics are separate.

| Platform | Channel | Download |
| --- | --- | --- |
| Ubuntu 24.04 amd64 | 1.1.0 RC5, experimental | [Linux release](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc5) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |
| Windows x64 | 1.1.0 beta, experimental | [Windows release](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-windows-beta) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |

The release pages contain checksums; see [installation](docs/installation.md) for verification. Linux model weights are downloaded separately on request. The Windows installer is approximately 102.6 MB.

## Inside Astra

<p align="center">
<img alt="Astra desktop avatar" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-desktop.png" width="470">
<img alt="Astra model manager" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-manager.png" width="470">
</p>

<p align="center">
<img alt="Astra persona settings" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-persona.png" width="470">
<img alt="Astra browser" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-browser.png" width="470">
</p>

Screenshots above are genuine public RC4 Linux test captures. They are not conceptual renders. For RC5, see the [real browser](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/download/v1.1.0-linux-rc5/Qwen3-1.7B-Q8_0-browser.png) and [full-screen playback](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/download/v1.1.0-linux-rc5/Qwen3-1.7B-Q8_0-fullscreen.png) screenshots from the native test.

## Hardware guidance

| Configuration | Planning minimum | Comfortable target |
| --- | --- | --- |
| Linux + Qwen3 1.7B Q8 | 8 GB RAM | 12–16 GB RAM |
| Linux + Qwen3 8B Q4_K_M | 16 GB RAM | 24–32 GB RAM |

Use a modern 64-bit CPU; four or more CPU threads are a reasonable starting point for 1.7B, and eight or more for 8B. Allow at least 4 GB / 10 GB of free storage respectively. GPU acceleration may help with a supported inference backend; exact GPU requirements and VRAM compatibility have not been independently verified. These are planning estimates, not certified minimums. RC5 measured RSS of 4209.7 / 9477.0 MiB in the two native runs, respectively. Leave headroom for the operating system, browser tabs and other processes. Comparable Windows requirements remain unverified.

## Evidence, not promises

RC5 passed **46/46 expected native WebKit outcomes** (42 successful actions and four safe refusals), 23 per real Qwen3 1.7B / 8B model configuration. Browser actions invoked the language model **zero times**. Median core command time was **5 ms** and median complete command time **81.5 ms** in the fixture. The real LLM probe took 875 ms / 3118 ms respectively; these are single ordinary probes, not an accuracy benchmark.

[RC5 release evidence](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc5) · [Test notes and limitations](docs/testing.md). Some actions, physical microphones, real third-party sites, and the Groq API have not been verified by this suite. Historical RC4 scored **88/100** in a separate strict 100-request local benchmark, not a directly comparable test of browser skills.

## Start here

- [Installation and safe update](docs/installation.md)
- [Design and trust boundaries](docs/architecture.md)
- [Release and test policy](docs/testing.md)
- [Contributing and issue reporting](CONTRIBUTING.md)
- [Security and private reports](SECURITY.md)
- [Copyright and third-party notices](NOTICE.md)

## License and attribution

© 2026 Nikolaj Yurchik — original Astra OS application and materials. Third-party components retain their own licenses. This repository does **not** declare an MIT or other blanket open-source license over the original application. See [NOTICE.md](NOTICE.md) and the [published terms](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html).

If Astra is useful, you can star the repository to follow future releases. Stars do not unlock features and no purchase is required.

