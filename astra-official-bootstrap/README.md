<div align="center">

# Astra OS

**A desktop AI companion: local models, voice, persistent personality and deterministic computer actions.**

[![Linux](https://img.shields.io/badge/Linux-1.1.0%20RC4-2ea44f)](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc4) [![Windows](https://img.shields.io/badge/Windows-1.1.0%20beta-0078D4)](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-windows-beta) [![Status](https://img.shields.io/badge/status-experimental-orange)](docs/testing.md)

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
| Ubuntu 24.04 amd64 | 1.1.0 RC4, experimental | [Linux release](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-linux-rc4) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |
| Windows x64 | 1.1.0 beta, experimental | [Windows release](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/tag/v1.1.0-windows-beta) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |

The release pages contain checksums; see [installation](docs/installation.md) for verification. The current Linux package is approximately 64.4 MB, with model weights downloaded separately on request. The Windows installer is approximately 102.6 MB.

## Inside Astra

<p align="center">
<img alt="Astra desktop avatar" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-desktop.png" width="470">
<img alt="Astra model manager" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-manager.png" width="470">
</p>

<p align="center">
<img alt="Astra persona settings" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-persona.png" width="470">
<img alt="Astra browser" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-browser.png" width="470">
</p>

Screenshots above are genuine public RC4 Linux test captures. They are not conceptual renders.

## Hardware guidance

| Configuration | Planning recommendation |
| --- | --- |
| Linux + Qwen3 1.7B Q8 | 8 GB RAM, 64-bit CPU, 4 GB available disk space; 4 CPU threads or more recommended |
| Linux + Qwen3 8B Q4_K_M | 16 GB RAM, modern CPU, 10 GB available disk space; 8 threads helpful |

These are **estimates** based on measured model memory and payload size, not guaranteed compatibility thresholds. Operating system, browser tabs and other processes add overhead. Actual model support depends on architecture and inference backend. Windows-specific hardware minimums are not yet established by comparable measurements.

## Evidence, not promises

RC4 scored **88/100** in a strict 100-request local benchmark using Qwen3 1.7B without cloud fallback. Median response latency was **425 ms** on the test runner. This number is not a speed guarantee on other devices, and 12 prompts were answered incorrectly. [Full report](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/qa-rc4.json) · [Test notes and limitations](docs/testing.md).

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

