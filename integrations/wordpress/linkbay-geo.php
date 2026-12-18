<?php
/**
 * Plugin Name: LinkBay GEO Connect
 * Description: Erogazione sul tuo sito dei dati GEO gestiti in LinkBay: JSON-LD Schema.org, Markdown (content negotiation) e llms.txt. Cache locale in transient, nessuna chiamata esterna a ogni visita.
 * Version:     1.0.0
 * Requires at least: 5.8
 * Requires PHP: 7.4
 * License:     Proprietary — LinkBay
 */
if (!defined('ABSPATH')) { exit; }

define('LBGEO_TRANSIENT', 'lbgeo_data');
define('LBGEO_TOKEN_OPT', 'lbgeo_purge_token');
define('LBGEO_TTL', 12 * HOUR_IN_SECONDS); // cache locale: 12 ore

function lbgeo_base() { return rtrim((string) get_option('lbgeo_base_url', 'https://www.linkbay-cms.com'), '/'); }
function lbgeo_key()  { return trim((string) get_option('lbgeo_api_key', '')); }

register_activation_hook(__FILE__, function () {
    if (!get_option(LBGEO_TOKEN_OPT)) { update_option(LBGEO_TOKEN_OPT, wp_generate_password(32, false)); }
    if (!wp_next_scheduled('lbgeo_daily')) { wp_schedule_event(time() + HOUR_IN_SECONDS, 'daily', 'lbgeo_daily'); }
});
register_deactivation_hook(__FILE__, function () {
    wp_clear_scheduled_hook('lbgeo_daily');
});
add_action('lbgeo_daily', 'lbgeo_sync');

/* ---------------- sync ---------------- */
function lbgeo_sync() {
    $key = lbgeo_key();
    if (!$key) { return new WP_Error('no_key', 'API Key non impostata'); }
    $r = wp_remote_get(lbgeo_base() . '/v1/geo/sync/' . rawurlencode($key), array(
        'timeout' => 15, 'headers' => array('Accept' => 'application/json'),
    ));
    if (is_wp_error($r)) { return $r; }
    if ((int) wp_remote_retrieve_response_code($r) !== 200) { return new WP_Error('http', 'Risposta HTTP ' . wp_remote_retrieve_response_code($r)); }
    $data = json_decode(wp_remote_retrieve_body($r), true);
    if (!is_array($data) || empty($data['markdown'])) { return new WP_Error('body', 'Payload non valido'); }
    set_transient(LBGEO_TRANSIENT, $data, LBGEO_TTL);
    return $data;
}
function lbgeo_data() { $d = get_transient(LBGEO_TRANSIENT); return is_array($d) ? $d : array(); }
// Normalizza l'esito di lbgeo_sync(): WP_Error non va mai letto come array.
function lbgeo_fill() { $d = lbgeo_sync(); return is_array($d) ? $d : array(); }

/* ---------------- impostazioni ---------------- */
add_action('admin_menu', function () {
    add_options_page('LinkBay GEO', 'LinkBay GEO', 'manage_options', 'linkbay-geo', 'lbgeo_settings_page');
});

function lbgeo_settings_page() {
    if (!current_user_can('manage_options')) { return; }
    $msg = '';
    if (isset($_POST['lbgeo_save']) && check_admin_referer('lbgeo_save')) {
        update_option('lbgeo_api_key', sanitize_text_field(wp_unslash($_POST['lbgeo_api_key'] ?? '')));
        update_option('lbgeo_base_url', esc_url_raw(wp_unslash($_POST['lbgeo_base_url'] ?? '')));
        if (!get_option(LBGEO_TOKEN_OPT)) { update_option(LBGEO_TOKEN_OPT, wp_generate_password(32, false)); }
        $res = lbgeo_sync();
        $msg = is_wp_error($res)
            ? '<div class="notice notice-error"><p>Salvato, ma la sincronizzazione è fallita: ' . esc_html($res->get_error_message()) . '</p></div>'
            : '<div class="notice notice-success"><p>Impostazioni salvate e dati sincronizzati.</p></div>';
    } elseif (isset($_POST['lbgeo_sync_now']) && check_admin_referer('lbgeo_sync')) {
        $res = lbgeo_sync();
        $msg = is_wp_error($res)
            ? '<div class="notice notice-error"><p>Sincronizzazione fallita: ' . esc_html($res->get_error_message()) . '</p></div>'
            : '<div class="notice notice-success"><p>Sincronizzato: aggiornata la cache (valida 12 ore).</p></div>';
    }
    $cached = lbgeo_data();
    echo '<div class="wrap"><h1>LinkBay GEO Connect</h1>' . $msg;
    echo '<form method="post" style="max-width:560px">';
    wp_nonce_field('lbgeo_save');
    echo '<table class="form-table"><tr><th scope="row"><label for="lbgeo_api_key">API Key</label></th><td>';
    echo '<input id="lbgeo_api_key" name="lbgeo_api_key" class="regular-text code" value="' . esc_attr(lbgeo_key()) . '" autocomplete="off"></td></tr>';
    echo '<tr><th scope="row"><label for="lbgeo_base_url">URL LinkBay</label></th><td>';
    echo '<input id="lbgeo_base_url" name="lbgeo_base_url" class="regular-text code" value="' . esc_attr(lbgeo_base()) . '"></td></tr></table>';
    echo '<p><button type="submit" name="lbgeo_save" class="button button-primary">Salva e sincronizza</button> ';
    echo '<button type="submit" name="lbgeo_sync_now" class="button" formnovalidate>Sincronizza ora</button></p>';
    echo '</form>';
    $purge = esc_url(rest_url('linkbay/v1/purge-cache') . '?token=' . get_option(LBGEO_TOKEN_OPT));
    echo '<h2>Stato</h2><p class="description">Cache: ' . ($cached ? 'popolata (' . esc_html($cached['updated_at'] ?? '?') . ')' : 'vuota')
       . '. Webhook di purge (POST, per LinkBay): <code>' . $purge . '</code></p></div>';
}

/* ---------------- webhook purge (token) ---------------- */
add_action('rest_api_init', function () {
    register_rest_route('linkbay/v1', '/purge-cache', array(
        'methods'  => 'POST',
        'callback' => function (WP_REST_Request $req) {
            $tok = (string) $req->get_param('token');
            $saved = (string) get_option(LBGEO_TOKEN_OPT, '');
            if ($saved === '' || !hash_equals($saved, $tok)) {
                return new WP_Error('forbidden', 'Token non valido', array('status' => 403));
            }
            delete_transient(LBGEO_TRANSIENT);
            return array('purged' => true);
        },
    ));
});

/* ---------------- erogazione ---------------- */
// JSON-LD Schema.org nel <head> della pagina canonica del business.
add_action('wp_head', function () {
    if (is_admin()) { return; }
    $d = lbgeo_data();
    if (empty($d['schema_jsonld'])) { $d = lbgeo_fill(); }
    if (empty($d['schema_jsonld']) || !is_front_page()) { return; }
    echo '<script type="application/ld+json">'
       . wp_json_encode($d['schema_jsonld'], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)
       . "</script>\n";
});

// /llms.txt e content negotiation Accept: text/markdown.
add_action('template_redirect', function () {
    if (is_admin() || (defined('REST_REQUEST') && REST_REQUEST)) { return; }
    $path = untrailingslashit((string) parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH));
    if ($path !== '/llms.txt' && stripos($_SERVER['HTTP_ACCEPT'] ?? '', 'text/markdown') === false) { return; }
    if (is_feed() || is_robots() || is_trackback()) { return; }
    $d = lbgeo_data();
    if (empty($d['markdown'])) { $d = lbgeo_fill(); }
    if ($path === '/llms.txt') {
        if (empty($d['llms_txt'])) { wp_die('llms.txt non disponibile', 'LinkBay GEO', array('response' => 404)); }
        status_header(200);
        header('Content-Type: text/plain; charset=utf-8');
        header('Cache-Control: public, max-age=300');
        echo $d['llms_txt'];
        exit;
    }
    if (empty($d['markdown'])) { return; } // senza dati: lascia parlare WordPress
    status_header(200);
    header('Content-Type: text/markdown; charset=utf-8');
    header('Vary: Accept');
    header('Cache-Control: public, max-age=300');
    echo $d['markdown'];
    exit;
});
