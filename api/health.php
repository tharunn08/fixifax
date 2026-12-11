<?php
/** GET /api/health.php — reports whether the contact system can store and send enquiries. */
declare(strict_types=1);

require __DIR__ . '/lib/bootstrap.php';
require __DIR__ . '/lib/mailer.php';

$storage = fx_storage();
$mailer = new FxMailer(fx_config());
$ready = $storage['dir'] !== null && ($mailer->transport() === 'smtp' || function_exists('mail'));

$last = null;
if ($storage['dir'] !== null && is_file($storage['dir'] . '/last-email.json')) {
    $last = json_decode((string)file_get_contents($storage['dir'] . '/last-email.json'), true);
}

fx_json($ready ? 200 : 503, [
    'ok' => $ready,
    'service' => 'fixifax-website',
    'php' => PHP_MAJOR_VERSION . '.' . PHP_MINOR_VERSION,
    'enquiry_storage' => $storage['kind'],
    'mail_transport' => $mailer->transport(),
    'last_enquiry_email' => $last,   // {at, result: sent|failed|stored-only, transport} — no personal data
    'time' => gmdate('c'),
]);
