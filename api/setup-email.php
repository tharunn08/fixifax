<?php
/**
 * /api/setup-email.php — one-time setup that connects the contact form to the
 * sales@ixitek.com mailbox over authenticated SMTP (Hostinger's recommended method).
 *
 * The mailbox owner types the password here. It is checked by logging in to
 * smtp.hostinger.com and sending a confirmation email; only then is it saved to
 * <private folder>/config.php (outside the web root). Once saved, this page is
 * locked — to change the password, delete config.php in hPanel → File Manager.
 * The password is never logged, shown or stored anywhere else.
 */
declare(strict_types=1);

require __DIR__ . '/lib/bootstrap.php';
require __DIR__ . '/lib/mailer.php';

const SETUP_USER = 'sales@ixitek.com';
const SETUP_ATTEMPTS = 5;      // per IP …
const SETUP_WINDOW = 900;      // … per 15 minutes

header('X-Robots-Tag: noindex, nofollow');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

$configFile = fx_private_dir() . '/config.php';
$storage = fx_storage();
$smtpDefaults = [
    'host' => getenv('FIXIFAX_SETUP_SMTP_HOST') ?: 'smtp.hostinger.com',
    'port' => (int)(getenv('FIXIFAX_SETUP_SMTP_PORT') ?: 465),
    'secure' => getenv('FIXIFAX_SETUP_SMTP_SECURE') ?: 'ssl',
    'verify_peer' => getenv('FIXIFAX_SETUP_SMTP_VERIFY') !== '0',
];

$state = is_file($configFile) ? 'done' : 'form';
$message = '';

$isHttps = (($_SERVER['HTTPS'] ?? '') !== '' && $_SERVER['HTTPS'] !== 'off')
    || strtolower($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https'
    || in_array($_SERVER['SERVER_NAME'] ?? '', ['127.0.0.1', 'localhost'], true);

if ($state === 'form' && ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST') {
    $origin = $_SERVER['HTTP_ORIGIN'] ?? '';
    $host = preg_replace('/:\d+$/', '', $_SERVER['HTTP_HOST'] ?? '');
    if (!$isHttps) {
        $state = 'error';
        $message = 'Open this page over https:// to set up email.';
    } elseif ($origin !== '' && strcasecmp((string)parse_url($origin, PHP_URL_HOST), (string)$host) !== 0) {
        $state = 'error';
        $message = 'This form can only be sent from fixifax.com.';
    } elseif ($storage['kind'] !== 'private') {
        $state = 'error';
        $message = 'The private settings folder is not available on this server.';
    } else {
        // Rate limit password attempts per IP.
        $rlDir = $storage['dir'] . '/ratelimit';
        if (!is_dir($rlDir)) {
            @mkdir($rlDir, 0700, true);
        }
        $rlFile = $rlDir . '/setup-' . hash('sha256', fx_client_ip()) . '.json';
        $now = time();
        $hits = is_file($rlFile) ? (json_decode((string)file_get_contents($rlFile), true) ?: []) : [];
        $hits = array_values(array_filter($hits, fn($t) => is_int($t) && $t > $now - SETUP_WINDOW));
        if (count($hits) >= SETUP_ATTEMPTS) {
            $state = 'error';
            $message = 'Too many attempts. Please wait 15 minutes and try again.';
        } else {
            $hits[] = $now;
            @file_put_contents($rlFile, json_encode($hits), LOCK_EX);
            $password = (string)($_POST['password'] ?? '');
            if ($password === '' || strlen($password) > 200) {
                $state = 'error';
                $message = 'Enter the password of the sales@ixitek.com mailbox.';
            } else {
                $smtp = $smtpDefaults + ['username' => SETUP_USER, 'password' => $password];
                $mailer = new FxMailer(['mail_to' => SETUP_USER, 'mail_from' => SETUP_USER, 'mail_from_name' => 'FixiFax Website', 'smtp' => $smtp]);
                $sent = $mailer->send(
                    SETUP_USER,
                    'FixiFax website email is connected',
                    "The contact form on https://fixifax.com/contact/ is now connected to this mailbox.\n\n"
                    . "New sales enquiries will arrive here as emails from \"FixiFax Website\". Reply to them to answer the customer directly.\n\n"
                    . "Connected: " . (new DateTimeImmutable('now', new DateTimeZone(FX_TIMEZONE)))->format('j M Y, H:i') . " IST\n"
                );
                if ($sent['ok']) {
                    $php = "<?php\n// Written by /api/setup-email.php on " . gmdate('c') . ". Delete this file to run the setup again.\nreturn " . var_export(['smtp' => [
                        'host' => $smtp['host'], 'port' => $smtp['port'], 'secure' => $smtp['secure'],
                        'username' => SETUP_USER, 'password' => $password,
                    ]], true) . ";\n";
                    if (@file_put_contents($configFile, $php, LOCK_EX) !== false) {
                        @chmod($configFile, 0600);
                        $state = 'done-now';
                    } else {
                        $state = 'error';
                        $message = 'The password works, but the settings file could not be saved.';
                    }
                } else {
                    $state = 'error';
                    $err = (string)$sent['error'];
                    $message = preg_match('/\[credentials\]|\b535\b/', $err)
                        ? 'Hostinger did not accept that password for sales@ixitek.com. Check it in hPanel → Emails and try again.'
                        : 'Could not connect to the mail server. Please try again in a few minutes.';
                    error_log('FixiFax email setup failed: ' . preg_replace('/\s+/', ' ', substr($err, 0, 200)));
                }
            }
            unset($password, $smtp);
        }
    }
}

$h = fn($s) => htmlspecialchars((string)$s, ENT_QUOTES);
?><!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Email setup — FixiFax</title>
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/css/styles.css?v=1.2.0">
</head>
<body>
<main class="section section-tight">
  <div class="container narrow">
    <div class="form-card setup-card">
      <a class="brand" href="/"><span class="brand-mark" aria-hidden="true">FX</span><span class="brand-name">FixiFax</span><span class="brand-tag">An Ixitek.com Offer</span></a>
      <h1>Connect the contact form to email</h1>
<?php if ($state === 'done' || $state === 'done-now'): ?>
      <div class="form-status form-status-ok" role="status">
        <?= $state === 'done-now'
            ? '<strong>Done.</strong> The contact form now sends enquiries to <strong>sales@ixitek.com</strong>. A confirmation email has just been sent to that mailbox.'
            : '<strong>Email is already set up.</strong> Enquiries are sent to <strong>sales@ixitek.com</strong>.' ?>
      </div>
      <p class="setup-note">To change the password later, delete <code>fixifax-private/config.php</code> in hPanel → File Manager (one level above <code>public_html</code>), then open this page again.</p>
      <p><a class="btn btn-primary" href="/contact/">Go to the contact form</a></p>
<?php else: ?>
      <p>Enter the password of the <strong>sales@ixitek.com</strong> mailbox. We check it with Hostinger’s mail server and send a confirmation email before saving it privately on this server (outside the website folder). This page locks itself after setup.</p>
      <?php if ($state === 'error'): ?><div class="form-status form-status-error" role="alert"><?= $h($message) ?></div><?php endif; ?>
      <form method="post" action="/api/setup-email.php" class="contact-form" autocomplete="off">
        <div class="field">
          <label for="setup-user">Mailbox</label>
          <input id="setup-user" type="email" value="sales@ixitek.com" readonly autocomplete="username">
        </div>
        <div class="field">
          <label for="setup-password">Mailbox password</label>
          <input id="setup-password" name="password" type="password" required autocomplete="current-password" maxlength="200">
          <p class="field-help">The password you set for sales@ixitek.com in hPanel → Emails.</p>
        </div>
        <div class="form-actions">
          <button type="submit" class="btn btn-primary btn-lg">Check and connect</button>
        </div>
      </form>
<?php endif; ?>
    </div>
  </div>
</main>
</body>
</html>
