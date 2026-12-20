# Privacy Policy

Last updated: 2026-12-20

## Summary

**Maliang De-AI** provides two distinct execution modes so you stay in full control of where your text is processed:

1. **Local offline tools (zero data transmission, zero API key):**
   - `scan_ai_tics`
   - `extract_fact_lock`
   - `verify_fact_diff`

   These three tools run entirely in memory inside your Dify plugin runtime using only the Python standard library and the bundled `rules.json` pattern table. They **do not collect any user data**, make **zero outbound network requests**, and never persist or log input text.

2. **Optional cloud tools (explicit user opt-in with API key):**
   - `deai_quote`
   - `deai_rewrite`

   These tools are only active when you explicitly configure a Maliang Writer API key (`ml_sk_...`) and invoke them inside a workflow or agent.

## Data processing for optional cloud tools

- **Destination:** Requests are sent exclusively over HTTPS to `https://maliangwriter.com/api/v1/external/v1/*`. No other external hosts or third-party analytics endpoints are contacted.
- **Data sent:** Only the text (or character count for `deai_quote`) provided in the tool input, plus your API key in the `Authorization: Bearer` header.
- **Storage and retention:** The plugin itself does not store, log, or cache user inputs or credentials. On `maliangwriter.com`, API job payloads and rewritten outputs are stored strictly for asynchronous job retrieval for up to 30 days and are automatically expired afterward. They are never published or shared with third parties.
- **Logging:** The plugin does not log user input content or credentials.

## Credentials

- An API key is **optional**. Leave `maliang_api_key` empty if you only use the local offline tools.
- When configured, the key is verified via `GET https://maliangwriter.com/api/v1/external/v1/account` and can be revoked immediately at `https://maliangwriter.com/developer/api-keys`.

## Contact

- Source repository: https://github.com/Deng-m1/maliang-deai
- Privacy and security inquiries: support@maliangwriter.com
- Hosted privacy policy: https://maliangwriter.com/privacy
