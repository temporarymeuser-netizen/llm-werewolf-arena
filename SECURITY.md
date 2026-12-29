# Security and data handling

Use the latest main branch for fixes. Report sensitive issues privately through [GitHub security advisories](https://github.com/temporarymeuser-netizen/llm-werewolf-arena/security/advisories/new). If private reporting is unavailable, open an issue requesting a private contact channel without sharing details of the vulnerability.

Include the commit ID, provider type, a minimal synthetic example and the affected visibility boundary. Do not attach credentials, private reports, raw API responses or personal messages. Revoke any exposed credentials at the provider.

Only use trusted configuration files and Python extensions. A provider configuration selects both the destination and the environment variable sent as a credential. Player models receive seat-specific information. The judge receives the completed transcript including private messages. Use offline mode for a local smoke test and obtain consent before sending human text to a remote provider.
