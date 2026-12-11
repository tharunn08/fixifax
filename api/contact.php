<?php
/**
 * POST /api/contact.php — FixiFax sales enquiry form.
 *
 * Every valid enquiry is saved to <private folder>/enquiries.csv and emailed to
 * sales@ixitek.com (Reply-To = the visitor). Responds with JSON when the request
 * asks for it (the site's JavaScript does), otherwise redirects to /contact/thank-you/.
 */
declare(strict_types=1);

require __DIR__ . '/lib/bootstrap.php';
require __DIR__ . '/lib/mailer.php';

const TOPICS = [
    'trial' => 'Start the 14-day trial',
    'plan' => 'Choose a plan',
    'enterprise' => 'Enterprise plan / HIPAA BAA',
    'custom-volume' => 'Custom volume (more than 500,000 pages)',
    'technical' => 'Technical or integration question',
    'other' => 'Something else',
];
const PLANS = [
    '' => 'Not sure yet',
    'starter' => 'Starter — $150/mo',
    'professional' => 'Professional — $750/mo',
    'business' => 'Business — $3,000/mo',
    'enterprise' => 'Enterprise — custom',
];
const RATE_LIMIT = 5;          // enquiries per IP …
const RATE_WINDOW = 900;       // … per 15 minutes
const PHP_MAIL_DAILY_CAP = 90; // Hostinger allows 100 PHP mail() messages a day

$wantsJson = stripos($_SERVER['HTTP_ACCEPT'] ?? '', 'application/json') !== false;

function finish(bool $wantsJson, int $status, array $payload): void
{
    if ($wantsJson) {
        fx_json($status, $payload);
        exit;
    }
    if ($payload['ok'] ?? false) {
        header('Location: /contact/thank-you/', true, 303);
        exit;
    }
    http_response_code($status);
    header('Content-Type: text/html; charset=utf-8');
    $items = '';
    foreach (($payload['errors'] ?? []) as $msg) {
        $items .= '<li>' . htmlspecialchars((string)$msg, ENT_QUOTES) . '</li>';
    }
    $message = htmlspecialchars((string)($payload['message'] ?? 'Your enquiry could not be sent.'), ENT_QUOTES);
    echo "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Enquiry not sent — FixiFax</title><meta name=\"robots\" content=\"noindex\"><link rel=\"stylesheet\" href=\"/assets/css/styles.css\"></head><body><main class=\"section\"><div class=\"container narrow\"><h1>Your enquiry was not sent</h1><p>$message</p><ul class=\"error-list\">$items</ul><p><a class=\"btn btn-primary\" href=\"/contact/\">Back to the form</a></p><p>You can also email <a href=\"mailto:sales@ixitek.com\">sales@ixitek.com</a>.</p></div></main></body></html>";
    exit;
}

set_exception_handler(function (Throwable $e) use ($wantsJson) {
    error_log('FixiFax contact form error: ' . $e->getMessage());
    finish($wantsJson, 500, ['ok' => false, 'message' => 'Something went wrong on our side. Please email sales@ixitek.com.']);
});

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    finish($wantsJson, 405, ['ok' => false, 'message' => 'Use the form on /contact/ to send an enquiry.']);
}

// Only accept submissions made from this site.
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '') {
    $originHost = parse_url($origin, PHP_URL_HOST);
    $host = preg_replace('/:\d+$/', '', $_SERVER['HTTP_HOST'] ?? '');
    if (!$originHost || strcasecmp((string)$originHost, (string)$host) !== 0) {
        finish($wantsJson, 403, ['ok' => false, 'message' => 'This form can only be sent from fixifax.com.']);
    }
}

$storage = fx_storage();
$reference = 'FX-' . gmdate('ymd') . '-' . strtoupper(bin2hex(random_bytes(3)));

// Spam signals: hidden field filled in, or form sent within 2 seconds of loading.
// Browser autofill can trip these for real people, so the enquiry is NOT dropped:
// it is still saved and emailed, with "Possible spam" in the subject.
$started = (int)($_POST['started'] ?? 0);
$tooFast = $started > 0 && (int)(microtime(true) * 1000) - $started < 2000;
$honeypot = trim((string)($_POST['fx_hp'] ?? $_POST['website'] ?? '')) !== '';
$suspect = $honeypot || $tooFast;
if ($suspect) {
    error_log("FixiFax contact form: $reference flagged as possible spam (" . ($honeypot ? 'hidden field filled' : 'sent within 2 s') . ')');
}

// Rate limit per IP address.
$ip = fx_client_ip();
if ($storage['dir'] !== null) {
    $rlDir = $storage['dir'] . '/ratelimit';
    if (!is_dir($rlDir)) {
        @mkdir($rlDir, 0700, true);
    }
    $rlFile = $rlDir . '/' . hash('sha256', $ip) . '.json';
    $now = time();
    $hits = is_file($rlFile) ? (json_decode((string)file_get_contents($rlFile), true) ?: []) : [];
    $hits = array_values(array_filter($hits, fn($t) => is_int($t) && $t > $now - RATE_WINDOW));
    if (count($hits) >= RATE_LIMIT) {
        finish($wantsJson, 429, ['ok' => false, 'message' => 'Too many enquiries from your connection. Please wait 15 minutes or email sales@ixitek.com.']);
    }
    $hits[] = $now;
    @file_put_contents($rlFile, json_encode($hits), LOCK_EX);
}

// Validate.
$in = [
    'name' => fx_line($_POST['name'] ?? '', 120),
    'email' => fx_line($_POST['email'] ?? '', 254),
    'company' => fx_line($_POST['company'] ?? '', 160),
    'phone' => fx_line($_POST['phone'] ?? '', 40),
    'topic' => fx_line($_POST['topic'] ?? '', 40),
    'plan' => fx_line($_POST['plan'] ?? '', 40),
    'pages' => fx_line($_POST['pages'] ?? '', 12),
    'carrier' => fx_line($_POST['carrier'] ?? '', 120),
    'message' => fx_text($_POST['message'] ?? '', 5000),
    'source' => fx_line($_POST['source'] ?? '', 300),
];
$errors = [];
if (mb_strlen($in['name']) < 2) {
    $errors['name'] = 'Please enter your full name.';
}
if (!filter_var($in['email'], FILTER_VALIDATE_EMAIL)) {
    $errors['email'] = 'Please enter a valid email address.';
}
if (mb_strlen($in['company']) < 2) {
    $errors['company'] = 'Please enter your company name.';
}
if ($in['phone'] !== '' && !preg_match('/^[0-9+().\-\s]{6,40}$/', $in['phone'])) {
    $errors['phone'] = 'Please enter a valid phone number, or leave it empty.';
}
if (!array_key_exists($in['topic'], TOPICS)) {
    $errors['topic'] = 'Please choose what you need help with.';
}
if (!array_key_exists($in['plan'], PLANS)) {
    $in['plan'] = '';
}
if ($in['pages'] !== '' && (!ctype_digit($in['pages']) || (int)$in['pages'] > 100000000)) {
    $errors['pages'] = 'Please enter a whole number of pages, or leave it empty.';
}
if (mb_strlen($in['message']) < 10) {
    $errors['message'] = 'Please tell us a little more (at least 10 characters).';
}
if ($errors) {
    finish($wantsJson, 422, ['ok' => false, 'message' => 'Please check the highlighted fields.', 'errors' => $errors]);
}

// Compose the email.
$cfg = fx_config();
$received = new DateTimeImmutable('now', new DateTimeZone(FX_TIMEZONE));
$pages = $in['pages'] === '' ? '—' : number_format((int)$in['pages']);
$or = fn(string $v) => $v === '' ? '—' : $v;
$subject = ($suspect ? '[Possible spam] ' : '') . 'FixiFax enquiry — ' . TOPICS[$in['topic']] . ' — ' . $in['company'];
$body = "New FixiFax sales enquiry\n\n"
    . "Reference:  $reference\n"
    . 'Received:   ' . $received->format('j M Y, H:i') . " IST\n"
    . 'Topic:      ' . TOPICS[$in['topic']] . "\n"
    . 'Plan:       ' . PLANS[$in['plan']] . "\n\n"
    . "Name:       {$in['name']}\n"
    . "Email:      {$in['email']}\n"
    . "Company:    {$in['company']}\n"
    . 'Phone:      ' . $or($in['phone']) . "\n"
    . "Pages/mo:   $pages\n"
    . 'Carrier:    ' . $or($in['carrier']) . "\n\n"
    . "Message:\n{$in['message']}\n\n"
    . "--\nSent from the contact form on https://fixifax.com/contact/" . ($in['source'] !== '' ? " (opened from {$in['source']})" : '') . "\n"
    . "Reply to this email to answer {$in['name']} directly.\n"
    . "IP address: $ip\n";

$mailer = new FxMailer($cfg);
$mailStatus = 'not sent';
$skipMail = false;
if ($mailer->transport() === 'php-mail' && $storage['dir'] !== null) {
    $countFile = $storage['dir'] . '/mail-count-' . gmdate('Ymd') . '.txt';
    $sentToday = is_file($countFile) ? (int)file_get_contents($countFile) : 0;
    if ($sentToday >= PHP_MAIL_DAILY_CAP) {
        $skipMail = true;
        $mailStatus = 'stored only (daily PHP mail limit reached)';
    }
}
if (!$skipMail) {
    $result = $mailer->send((string)$cfg['mail_to'], $subject, $body, $in['email'], $in['name']);
    $mailStatus = $result['ok'] ? 'sent via ' . $result['transport'] : 'FAILED via ' . $result['transport'] . ': ' . $result['error'];
    if ($result['ok'] && $result['transport'] === 'php-mail' && isset($countFile)) {
        @file_put_contents($countFile, (string)(($sentToday ?? 0) + 1), LOCK_EX);
    }
    if (!$result['ok']) {
        error_log("FixiFax contact form: email for $reference not sent: " . $result['error']);
    }
}
if ($storage['dir'] !== null) { // outcome of the latest email, shown (without personal data) by /api/health.php
    @file_put_contents($storage['dir'] . '/last-email.json', json_encode([
        'at' => gmdate('c'),
        'result' => str_starts_with($mailStatus, 'sent') ? 'sent' : (str_starts_with($mailStatus, 'stored only') ? 'stored-only' : 'failed'),
        'transport' => $mailer->transport(),
    ]), LOCK_EX);
}

// Save the enquiry (always, so nothing is lost if email delivery fails).
$stored = false;
if ($storage['dir'] !== null) {
    $file = $storage['dir'] . '/enquiries.csv';
    $isNew = !is_file($file);
    $fh = @fopen($file, 'ab');
    if ($fh) {
        flock($fh, LOCK_EX);
        if ($isNew) {
            fwrite($fh, "\xEF\xBB\xBF"); // UTF-8 BOM so Excel shows accents correctly
            fputcsv($fh, ['reference', 'received_ist', 'topic', 'plan', 'name', 'email', 'company', 'phone', 'pages_per_month', 'carrier', 'message', 'opened_from', 'ip', 'user_agent', 'email_status'], ',', '"', '');
        }
        $safe = fn(string $v) => preg_match('/^[=+\-@\t]/', $v) ? "'" . $v : $v; // stop spreadsheet formula injection
        fputcsv($fh, array_map($safe, [
            $reference, $received->format('Y-m-d H:i:s'), TOPICS[$in['topic']], PLANS[$in['plan']], $in['name'], $in['email'],
            $in['company'], $in['phone'], $in['pages'], $in['carrier'], $in['message'], $in['source'], $ip,
            fx_line($_SERVER['HTTP_USER_AGENT'] ?? '', 300), $mailStatus . ($suspect ? ' (possible spam)' : ''),
        ]), ',', '"', '');
        fflush($fh);
        flock($fh, LOCK_UN);
        fclose($fh);
        $stored = true;
    }
}

if (!$stored && !str_starts_with($mailStatus, 'sent')) {
    finish($wantsJson, 500, ['ok' => false, 'message' => 'We could not send your enquiry right now. Please email sales@ixitek.com.']);
}
finish($wantsJson, 200, ['ok' => true, 'reference' => $reference]);
