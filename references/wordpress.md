# WordPress and WooCommerce

## Bootstrap (main plugin file)

```php
<?php
/**
 * Plugin Name:       My Plugin
 * Description:       One plain sentence about what it does.
 * Version:           1.0.0
 * Requires at least: 6.4
 * Requires PHP:      8.1
 * Author:            Author Name
 * License:           GPL-2.0-or-later
 * Text Domain:       my-plugin
 * Domain Path:       /languages
 * WC requires at least: 8.0   (only if WooCommerce)
 */

defined( 'ABSPATH' ) || exit;

define( 'MYP_VERSION', '1.0.0' );
define( 'MYP_FILE', __FILE__ );
define( 'MYP_DIR', plugin_dir_path( __FILE__ ) );
define( 'MYP_URL', plugin_dir_url( __FILE__ ) );

require_once MYP_DIR . 'includes/class-plugin.php';
add_action( 'plugins_loaded', array( 'MYP\\Plugin', 'instance' ) );
register_activation_hook( __FILE__, array( 'MYP\\Plugin', 'activate' ) );
register_deactivation_hook( __FILE__, array( 'MYP\\Plugin', 'deactivate' ) );
```
- Main file only bootstraps. Load admin classes only `is_admin()`, REST classes on `rest_api_init`, front classes only when needed.
- Every PHP file starts with `defined( 'ABSPATH' ) || exit;`.

## Security APIs — use them every time

| Need | Use |
|---|---|
| Read request data | `wp_unslash()` first, then sanitize |
| Text / textarea | `sanitize_text_field`, `sanitize_textarea_field` |
| Integers / IDs | `absint`, `(int)` + range check |
| Email / URL / key / file name | `sanitize_email`, `esc_url_raw`, `sanitize_key`, `sanitize_file_name` |
| Rich HTML | `wp_kses_post` or `wp_kses` with an allow-list |
| Output | `esc_html`, `esc_attr`, `esc_url`, `esc_textarea`, `esc_js` (rare), `wp_json_encode`; translated: `esc_html__`, `esc_attr_e` |
| CSRF | `wp_nonce_field` / `wp_create_nonce` + `check_admin_referer` / `check_ajax_referer` / `wp_verify_nonce` |
| Authorization | `current_user_can( 'capability', $object_id )` — never `is_admin()` (it only means "admin screen") |
| SQL | `$wpdb->prepare()` with `%d %s %f %i`; prefer WP APIs (`WP_Query`, meta APIs) |
| REST | `register_rest_route` with real `permission_callback`, `args` with `sanitize_callback` + `validate_callback` |
| AJAX | prefer REST; if `admin-ajax`, `check_ajax_referer` + capability in every handler; `wp_ajax_nopriv_` only for truly public actions |
| Redirects | `wp_safe_redirect()` + `exit` |
| Uploads | `wp_handle_upload( $file, array( 'test_form' => false, 'mimes' => $allowed ) )` + `wp_check_filetype_and_ext` |
| Remote HTTP | `wp_remote_get/post` with `timeout`; `wp_safe_remote_*` for user-supplied URLs (SSRF) |
| Files | `WP_Filesystem` for writes; never write into the plugin dir at runtime |

## Loading assets correctly

```php
add_action( 'wp_enqueue_scripts', static function () {
    if ( ! is_singular( 'product' ) ) { return; }                 // only where used
    wp_enqueue_style( 'myp-product', MYP_URL . 'assets/dist/product.min.css', array(), MYP_VERSION );
    wp_style_add_data( 'myp-product', 'rtl', 'replace' );          // if a product-rtl.min.css exists
    wp_enqueue_script( 'myp-product', MYP_URL . 'assets/dist/product.min.js', array(), MYP_VERSION,
        array( 'strategy' => 'defer', 'in_footer' => true ) );
    wp_localize_script( 'myp-product', 'mypData', array(          // data only — never secrets
        'restUrl' => esc_url_raw( rest_url( 'myp/v1/' ) ),
        'nonce'   => wp_create_nonce( 'wp_rest' ),
    ) );
} );
```
- Shortcodes/blocks: register assets globally, **enqueue inside the render callback** so they load only on pages that use them. Blocks: `block.json` with `viewScriptModule`/`style` handles this automatically.
- Admin assets: check `$hook_suffix` in `admin_enqueue_scripts`; never load on every admin screen.
- No `jquery` dependency unless the code really uses jQuery.
- Dequeue what you don't need from your own theme (emoji script, block-library CSS on classic themes, dashicons for logged-out users) — only in the theme or with a setting, never silently from a plugin affecting others.

## Database and options

- `add_option( 'myp_settings', $defaults, '', false )` / `update_option( $k, $v, false )` — autoload **off** for anything not needed on every request; keep autoloaded data small.
- One option array per plugin instead of dozens of options.
- Custom tables only when data is large/queried; create with `dbDelta` and a schema version option; add indexes.
- Cache with `wp_cache_get/set` (object cache) or transients for expensive queries and remote calls; invalidate on `save_post`, `woocommerce_update_product` etc.
- `WP_Query` hygiene: `'no_found_rows' => true` when not paginating, `'fields' => 'ids'` when only IDs needed, `'update_post_meta_cache' => false` / `'update_post_term_cache' => false` when unused, bounded `posts_per_page` (never `-1` on big sites).
- Cron: `wp_schedule_event` on activation, `wp_clear_scheduled_hook` on deactivation; heavy jobs in batches (Action Scheduler if WooCommerce is present).

## Uninstall

```php
<?php // uninstall.php
defined( 'WP_UNINSTALL_PLUGIN' ) || exit;
delete_option( 'myp_settings' );
delete_option( 'myp_secret_openai' );
global $wpdb;
$wpdb->query( $wpdb->prepare( "DELETE FROM {$wpdb->options} WHERE option_name LIKE %s OR option_name LIKE %s",
    $wpdb->esc_like( '_transient_myp_' ) . '%', $wpdb->esc_like( '_transient_timeout_myp_' ) . '%' ) );
// drop custom tables, delete uploaded files in wp_upload_dir()['basedir'] . '/myp', remove custom roles/caps.
```
Handle multisite (`get_sites()` loop) when the plugin supports it. Offer a "keep data on uninstall" setting for plugins with valuable user data.

## WooCommerce

- Declare HPOS compatibility (and Cart/Checkout blocks if applicable):
```php
add_action( 'before_woocommerce_init', static function () {
    if ( class_exists( \Automattic\WooCommerce\Utilities\FeaturesUtil::class ) ) {
        \Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility( 'custom_order_tables', MYP_FILE, true );
        \Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility( 'cart_checkout_blocks', MYP_FILE, true );
    }
} );
```
- Orders: `wc_get_order()`, `$order->get_meta()` / `update_meta_data()` + `save()`, `wc_get_orders()`. Never `get_post_meta` on orders or SQL on `wp_posts` for `shop_order`.
- Products: CRUD objects (`wc_get_product`, `$product->set_*` + `save()`), not direct post meta.
- Prices/totals always recalculated on the server; never trust posted prices.
- Do not add work to cart fragments / `wc-ajax` hot paths; do not disable cart fragments without a replacement.
- Check WooCommerce is active before using it (`class_exists( 'WooCommerce' )`).

## Themes

- Classic theme: `functions.php` bootstraps only; templates thin; logic in `inc/`. Child theme for customizations of third-party themes.
- Support: `title-tag`, `post-thumbnails`, `html5`, `responsive-embeds`, `wp-block-styles` as needed; `add_theme_support( 'editor-styles' )`.
- Block themes: `theme.json` for tokens (colors, typography, spacing) — this also removes the need for much custom CSS.
- Register image sizes deliberately; too many sizes bloat uploads.
- Page builders (Elementor, Flatsome UX Builder): disable unused widgets/modules, use "improved asset loading" / "optimized DOM" options, avoid nesting sections for spacing, prefer global styles over per-widget custom CSS.

## Compatibility and hygiene

- Prefix or namespace everything; check `function_exists`/`class_exists` only for pluggable APIs, not to hide collisions.
- PHP 8.1+ with typed properties/returns; no dynamic properties (deprecated in 8.2); no `${var}` interpolation (deprecated 8.2).
- i18n: every user-facing string through `__()` / `esc_html__()` with the text domain; `load_plugin_textdomain` only when not hosted on WordPress.org.
- Compatible with full-page caching: no per-user content in cached HTML — fetch it via REST after load. Nonces in cached pages expire (12–24 h): fetch a fresh nonce via REST when needed.
- Follow WordPress Coding Standards; run `phpcs --standard=WordPress` when available, otherwise `php -l` + `scripts/wp_audit.py`.
- readme.txt with Stable tag, Tested up to, changelog; versioned assets (`MYP_VERSION`) for cache busting.

## Hardening the site (when the task is a whole site, not just a plugin)

In `wp-config.php`: `define( 'DISALLOW_FILE_EDIT', true );`, `define( 'WP_DEBUG_DISPLAY', false );`, `define( 'FORCE_SSL_ADMIN', true );`, unique salts. Disable XML-RPC if unused, limit login attempts, keep PHP/WP/plugins updated, least-privilege user roles, block PHP execution in `uploads`, daily off-site backups.
