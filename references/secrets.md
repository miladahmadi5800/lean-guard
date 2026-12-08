# Secrets: API keys, tokens, passwords

## The rule that matters

Anything sent to a browser is public — to users, bots, scrapers and AI agents alike. Minifying, obfuscating, base64-encoding, splitting a key into pieces or loading it "later" with fetch does not hide it; DevTools shows it in seconds. The only protection is that **the secret never leaves the server**.

## Where a secret may live

| Place | OK? | Notes |
|---|---|---|
| Server environment variable | ✅ best | `getenv('OPENAI_API_KEY')`, `process.env.X`, `os.environ["X"]` |
| `wp-config.php` constant | ✅ | `define( 'BS_OPENAI_KEY', '...' );` above "That's all, stop editing" — outside the web-visible plugin, survives updates |
| `.env` file outside web root | ✅ | git-ignored; commit `.env.example` with empty values |
| Database, encrypted | ✅ when the user must enter it in an admin screen | see "Encrypting at rest" |
| Database, plain text | ❌ | leaks with every DB dump/backup |
| Plugin/theme source code | ❌ | ends up in Git, zips, support tickets and AI chats |
| JS, HTML, `data-*`, `wp_localize_script`, REST/AJAX responses, cookies, URLs | ❌ never | public |
| Logs, error messages, exception traces | ❌ | mask or omit |

Resolution order in code: environment variable → `wp-config.php` constant → encrypted option. Show in the admin UI which source is active.

## Calling third-party APIs (OpenAI, Gemini, SMS, payment, etc.)

Browser → **your** endpoint → third-party API. Never browser → third-party with your key.

Your endpoint must:
1. Authenticate (logged-in capability check, or a signed/nonce'd request for public features).
2. Validate and size-limit input (max prompt length, allowed models, allowed actions — never forward arbitrary parameters).
3. Rate-limit per user / per IP (transient or object-cache counter) and cap daily spend if the API bills per use.
4. Call the API server-side with a timeout and TLS verification on.
5. Return only what the client needs — never the raw upstream response with headers, never the key, never upstream error bodies that may echo the key.

WordPress example:
```php
register_rest_route( 'bs/v1', '/generate', array(
    'methods'             => 'POST',
    'permission_callback' => static fn() => current_user_can( 'edit_posts' ),
    'args'                => array(
        'prompt' => array(
            'required'          => true,
            'type'              => 'string',
            'sanitize_callback' => 'sanitize_textarea_field',
            'validate_callback' => static fn( $v ) => is_string( $v ) && mb_strlen( $v ) <= 4000,
        ),
    ),
    'callback'            => 'bs_rest_generate',
) );

function bs_rest_generate( WP_REST_Request $req ) {
    $limit_key = 'bs_rl_' . get_current_user_id();
    $count     = (int) get_transient( $limit_key );
    if ( $count >= 30 ) {
        return new WP_Error( 'bs_rate_limited', __( 'Too many requests. Try again in a minute.', 'bs' ), array( 'status' => 429 ) );
    }
    set_transient( $limit_key, $count + 1, MINUTE_IN_SECONDS );

    $key = bs_get_secret( 'openai' );
    if ( '' === $key ) {
        return new WP_Error( 'bs_no_key', __( 'API key is not configured.', 'bs' ), array( 'status' => 500 ) );
    }

    $res = wp_remote_post( 'https://api.openai.com/v1/responses', array(
        'timeout' => 30,
        'headers' => array( 'Authorization' => 'Bearer ' . $key, 'Content-Type' => 'application/json' ),
        'body'    => wp_json_encode( array( 'model' => 'MODEL_NAME', 'input' => $req['prompt'] ) ),
    ) );

    if ( is_wp_error( $res ) || 200 !== wp_remote_retrieve_response_code( $res ) ) {
        return new WP_Error( 'bs_upstream', __( 'The AI service did not respond. Try again.', 'bs' ), array( 'status' => 502 ) );
    }
    $data = json_decode( wp_remote_retrieve_body( $res ), true );
    return rest_ensure_response( array( 'text' => (string) ( $data['output_text'] ?? '' ) ) );
}
```
Client side: send `X-WP-Nonce: wpApiSettings.nonce` (or a nonce passed through `wp_localize_script` — a nonce is not a secret).

## Encrypting at rest (when the key is entered in an admin screen)

```php
function bs_crypto_key(): string {
    $material = defined( 'BS_ENCRYPTION_KEY' ) ? BS_ENCRYPTION_KEY : ( defined( 'AUTH_KEY' ) ? AUTH_KEY . SECURE_AUTH_KEY : '' );
    return sodium_crypto_generichash( $material, '', SODIUM_CRYPTO_SECRETBOX_KEYBYTES );
}
function bs_encrypt( string $plain ): string {
    $nonce = random_bytes( SODIUM_CRYPTO_SECRETBOX_NONCEBYTES );
    return base64_encode( $nonce . sodium_crypto_secretbox( $plain, $nonce, bs_crypto_key() ) );
}
function bs_decrypt( string $stored ): string {
    $raw = base64_decode( $stored, true );
    if ( false === $raw || strlen( $raw ) <= SODIUM_CRYPTO_SECRETBOX_NONCEBYTES ) { return ''; }
    $nonce = substr( $raw, 0, SODIUM_CRYPTO_SECRETBOX_NONCEBYTES );
    $plain = sodium_crypto_secretbox_open( substr( $raw, SODIUM_CRYPTO_SECRETBOX_NONCEBYTES ), $nonce, bs_crypto_key() );
    return false === $plain ? '' : $plain;
}
function bs_get_secret( string $name ): string {
    $env = getenv( 'BS_' . strtoupper( $name ) . '_KEY' );
    if ( $env ) { return $env; }
    $const = 'BS_' . strtoupper( $name ) . '_KEY';
    if ( defined( $const ) ) { return (string) constant( $const ); }
    $stored = get_option( 'bs_secret_' . $name, '' );
    return $stored ? bs_decrypt( $stored ) : '';
}
```
- Save with `update_option( 'bs_secret_openai', bs_encrypt( $key ), false )` (autoload off).
- Be honest about the limit: encryption protects against leaked DB dumps/backups; someone with both the DB and `wp-config.php` can decrypt. That is why env / constants come first.
- Changing `AUTH_KEY` invalidates stored keys → tell the user to re-enter them.

## Admin UI for keys

- Input `type="password"`, `autocomplete="off"`; never re-print the stored value into the field.
- Show only a mask: `sk-…3f9A` (last 4 chars) and the source ("from wp-config.php").
- Empty submit = keep current key; separate explicit "Remove key" action.
- Settings page requires `manage_options` and a nonce.

## Keeping keys away from other AIs, Git and support tickets

- Before pasting code into any AI chat, issue or forum: placeholders only. This skill always outputs `YOUR_API_KEY_HERE`.
- `.gitignore`: `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, `wp-config.php`, `auth.json`, `*.log`.
- Run `scripts/scan_secrets.py` before every commit/zip. Enable GitHub secret scanning + push protection on public repos.
- If a key was ever committed or pasted publicly: **rotate it at the provider first**, then clean history. Deleting the commit is not enough.
- Use separate keys per site/environment with the narrowest scope and a spending limit, so one leak is contained.

## Optional: telling AI crawlers not to scrape site content

Different from key protection — this concerns published content. Add to `robots.txt` (voluntary compliance; well-behaved crawlers honour it, bad ones don't):
```
User-agent: GPTBot
Disallow: /
User-agent: ClaudeBot
Disallow: /
User-agent: Google-Extended
Disallow: /
User-agent: CCBot
Disallow: /
User-agent: PerplexityBot
Disallow: /
```
Ask the user before adding it: blocking AI crawlers can also remove the site from AI answers (a visibility/SEO trade-off).
