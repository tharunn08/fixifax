<?php
/**
 * Shared setup for the FixiFax API endpoints.
 *
 * Private data (enquiries, rate-limit state, optional SMTP settings) lives OUTSIDE the
 * web root, in   <site folder>/fixifax-private/   (on Hostinger:
 * /home/<user>/domains/fixifax.com/fixifax-private/). If that folder cannot be created,
 * <web root>/storage/ is used instead; it is blocked from the web by storage/.htaccess.
 */
declare(strict_types=1);

const FX_DEFAULT_TO = 'sales@ixitek.com';
const FX_TIMEZONE = 'Asia/Kolkata';

/** Private folder outside the web root. FIXIFAX_PRIVATE_DIR overrides it (used by the test suite). */
function fx_private_dir(): string
{
    $override = getenv('FIXIFAX_PRIVATE_DIR');
    return is_string($override) && $override !== '' ? rtrim($override, '/') : dirname(__DIR__, 3) . '/fixifax-private';
}

function fx_storage(): array
{
    static $result = null;
    if ($result !== null) {
        return $result;
    }
    $candidates = [
        [fx_private_dir(), 'private'],
        [dirname(__DIR__, 2) . '/storage', 'fallback'],
    ];
    foreach ($candidates as [$dir, $kind]) {
        if (!is_dir($dir)) {
            @mkdir($dir, 0700, true);
        }
        if (is_dir($dir) && is_writable($dir)) {
            $deny = $dir . '/.htaccess';
            if (!file_exists($deny)) {
                @file_put_contents($deny, "Require all denied\nDeny from all\n");
            }
            return $result = ['dir' => $dir, 'kind' => $kind];
        }
    }
    return $result = ['dir' => null, 'kind' => 'unavailable'];
}

/** Optional settings file: <private folder>/config.php returning an array. Never committed. */
function fx_config(): array
{
    $defaults = ['mail_to' => FX_DEFAULT_TO, 'mail_from' => FX_DEFAULT_TO, 'mail_from_name' => 'FixiFax Website', 'smtp' => null];
    $file = fx_private_dir() . '/config.php';
    if (is_file($file)) {
        $loaded = require $file;
        if (is_array($loaded)) {
            return array_merge($defaults, $loaded);
        }
    }
    return $defaults;
}

function fx_client_ip(): string
{
    $ip = $_SERVER['REMOTE_ADDR'] ?? '';
    return filter_var($ip, FILTER_VALIDATE_IP) ? $ip : 'unknown';
}

function fx_json(int $status, array $payload): void
{
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    header('X-Content-Type-Options: nosniff');
    echo json_encode($payload, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);
}

/** Single-line text: trims, drops control characters (blocks header injection). */
function fx_line($value, int $max): string
{
    $value = is_string($value) ? $value : '';
    $value = preg_replace('/[\x00-\x1F\x7F]+/u', ' ', $value) ?? '';
    $value = trim(preg_replace('/\s+/u', ' ', $value) ?? '');
    return mb_substr($value, 0, $max);
}

/** Multi-line text: keeps line breaks, drops other control characters. */
function fx_text($value, int $max): string
{
    $value = is_string($value) ? str_replace(["\r\n", "\r"], "\n", $value) : '';
    $value = preg_replace('/[\x00-\x08\x0B-\x1F\x7F]+/u', '', $value) ?? '';
    return mb_substr(trim($value), 0, $max);
}
