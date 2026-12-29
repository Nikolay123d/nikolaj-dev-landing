# Architecture and trust boundaries

Astra OS is a model-independent desktop shell. The application stores persona and memory separately from language models; replacing a model should not replace the identity. Its design separates:

1. **User interface:** GTK/WebKit on Linux, chat, model settings and animated desktop character.
2. **Local profile:** stored preferences, memory and chat history, with protection using the system keyring. Local search and bounded context assembly avoid repeatedly sending full chat history into a model.
3. **Deterministic skills:** bounded computations and structured actions. A result should come from the tool or verified observation rather than an invented language-model completion.
4. **Model manager:** a local llama.cpp process for GGUF weights, plus discovery of supported local services. Cloud and hybrid routing are separate user choices.
5. **Browser and voice:** separately managed browser/speech capability, restricted by application policies. RC5 adds a native deterministic browser command path for the verified WebKit fixture. The same browser skill outcome does not establish support for arbitrary web sites, pages or media controls. Do not equate opening an HTTPS page with verified support for every web application.

## Privacy and consent

Local mode does not require sending the chat to a cloud model. Other local services may have their own network behavior. Cloud and hybrid modes can send relevant requests and context to third-party providers. Internet is still needed for external websites and downloads.

Access to sites and OS resources must be explicitly permitted. Do not hand over passwords, payment information or security codes to the application. No automatic application can safely guarantee correct interpretation of every instruction. Website download statistics are optional and distinct from application use.

See [terms and privacy](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html).
