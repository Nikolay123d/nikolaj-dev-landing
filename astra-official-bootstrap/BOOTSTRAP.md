# Owner instructions: create the official independent project

This directory is a staged repository kit. It is **not** a public independent repository yet.

1. Sign in to https://github.com/new as **Nikolay123d** (not another account).
2. Create public repository `astra-os`; description: “Desktop AI companion with local models, voice, memory and deterministic actions”. Do not select a generic open-source license. Initialize with README if convenient.
3. Copy the files in this directory into the new repository root (including hidden `.github` folder and `.gitignore`). Commit on the new repository default branch. The current pre-release URLs in README intentionally continue to point to the existing verified releases until mirrored and tested.
4. In repository About set website to https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/ and topics such as `local-ai`, `desktop-app`, `llama-cpp`, `voice-assistant`, `gguf`, `gtk`, `ai-assistant`. Enable Issues; optionally enable private vulnerability reporting.
5. The included workflow **Import verified historical releases** can be manually run only under `Nikolay123d/astra-os`. It validates original assets against pinned SHA-256 before making immutable prereleases. It does not publish to the old website, make a release stable, or alter the original project.
6. Confirm the new release pages, tags, assets, sizes, digests and downloads. Only then change README links from original releases to the new repository and link the official site to the new project.
7. For RC6 or newer builds, import separately after actual release acceptance. Never represent RC4 or RC5 as stable. Do not publish private profile data or API tokens; do not copy private source from other machines. Attach accepted artifacts and relevant third-party notices.

No paid services are required. If Actions permissions prohibit creating releases, download verified files from the original release pages, compare SHA-256, manually create prerelease tags and attach the files. Do not disable branch security or broad account protections. GitHub Releases allow binaries larger than the normal Git object limit.

The owner may later decide the license for original source. Public documentation and releases do not automatically make all original code open source.
