<?php
/**
 * Minimal, dependency-free mail sender for the FixiFax contact form.
 *
 * - With an "smtp" block in the private config.php it sends through authenticated SMTP
 *   (Hostinger: smtp.hostinger.com, port 465 "ssl" or 587 "tls"). Recommended: best delivery.
 * - Otherwise it uses PHP mail() (Hostinger allows 10 per minute / 100 per day).
 */
declare(strict_types=1);

final class FxMailer
{
    private array $cfg;

    public function __construct(array $cfg)
    {
        $this->cfg = $cfg;
    }

    public function transport(): string
    {
        return !empty($this->cfg['smtp']['host']) ? 'smtp' : 'php-mail';
    }

    /** @return array{ok: bool, transport: string, error: ?string} */
    public function send(string $to, string $subject, string $body, string $replyTo = '', string $replyName = ''): array
    {
        $from = (string)$this->cfg['mail_from'];
        if (!empty($this->cfg['smtp']['username']) && $this->transport() === 'smtp') {
            $from = (string)$this->cfg['smtp']['username'];
        }
        if (!filter_var($from, FILTER_VALIDATE_EMAIL) || !filter_var($to, FILTER_VALIDATE_EMAIL)) {
            return ['ok' => false, 'transport' => $this->transport(), 'error' => 'invalid sender or recipient address'];
        }
        $headers = [
            'From' => $this->mailbox($from, (string)$this->cfg['mail_from_name']),
            'MIME-Version' => '1.0',
            'Content-Type' => 'text/plain; charset=UTF-8',
            'Content-Transfer-Encoding' => 'base64',
            'X-Mailer' => 'FixiFax-Website',
        ];
        if ($replyTo !== '' && filter_var($replyTo, FILTER_VALIDATE_EMAIL)) {
            $headers['Reply-To'] = $this->mailbox($replyTo, $replyName);
        }
        $encodedSubject = $this->encodeHeader($subject);
        $encodedBody = rtrim(chunk_split(base64_encode($body), 76, "\r\n"));

        try {
            if ($this->transport() === 'smtp') {
                $this->sendSmtp($from, $to, $encodedSubject, $encodedBody, $headers);
            } else {
                $lines = [];
                foreach ($headers as $k => $v) {
                    $lines[] = $k . ': ' . $v;
                }
                if (!function_exists('mail')) {
                    throw new RuntimeException('PHP mail() is not available on this server');
                }
                $ok = mail($to, $encodedSubject, $encodedBody, implode("\r\n", $lines), '-f' . $from);
                if (!$ok) {
                    throw new RuntimeException('mail() returned false');
                }
            }
            return ['ok' => true, 'transport' => $this->transport(), 'error' => null];
        } catch (Throwable $e) {
            return ['ok' => false, 'transport' => $this->transport(), 'error' => $e->getMessage()];
        }
    }

    private function mailbox(string $address, string $name): string
    {
        $name = trim(preg_replace('/[\r\n"]+/', ' ', $name) ?? '');
        return $name === '' ? $address : $this->encodeHeader($name) . ' <' . $address . '>';
    }

    private function encodeHeader(string $text): string
    {
        $text = preg_replace('/[\r\n]+/', ' ', $text) ?? '';
        return preg_match('/[^\x20-\x7E]/', $text) ? '=?UTF-8?B?' . base64_encode($text) . '?=' : $text;
    }

    private function sendSmtp(string $from, string $to, string $subject, string $body, array $headers): void
    {
        $s = $this->cfg['smtp'];
        $host = (string)$s['host'];
        $port = (int)($s['port'] ?? 465);
        $secure = (string)($s['secure'] ?? ($port === 465 ? 'ssl' : 'tls')); // ssl | tls | none
        $timeout = (int)($s['timeout'] ?? 20);
        $context = stream_context_create(['ssl' => [
            'verify_peer' => $s['verify_peer'] ?? true,
            'verify_peer_name' => $s['verify_peer'] ?? true,
            'allow_self_signed' => !($s['verify_peer'] ?? true),
        ]]);
        $remote = ($secure === 'ssl' ? 'ssl://' : 'tcp://') . $host . ':' . $port;
        $fp = @stream_socket_client($remote, $errno, $errstr, $timeout, STREAM_CLIENT_CONNECT, $context);
        if (!$fp) {
            throw new RuntimeException("SMTP connect failed: $errstr ($errno)");
        }
        stream_set_timeout($fp, $timeout);
        try {
            $this->expect($fp, [220]);
            $ehloHost = preg_replace('/[^A-Za-z0-9.-]/', '', $_SERVER['SERVER_NAME'] ?? 'fixifax.com') ?: 'fixifax.com';
            $this->cmd($fp, "EHLO $ehloHost", [250]);
            if ($secure === 'tls') {
                $this->cmd($fp, 'STARTTLS', [220]);
                if (!stream_socket_enable_crypto($fp, true, STREAM_CRYPTO_METHOD_TLSv1_2_CLIENT | STREAM_CRYPTO_METHOD_TLSv1_3_CLIENT)) {
                    throw new RuntimeException('STARTTLS negotiation failed');
                }
                $this->cmd($fp, "EHLO $ehloHost", [250]);
            }
            if (!empty($s['username'])) {
                $this->cmd($fp, 'AUTH LOGIN', [334]);
                $this->cmd($fp, base64_encode((string)$s['username']), [334]);
                $this->cmd($fp, base64_encode((string)$s['password']), [235], true);
            }
            $this->cmd($fp, "MAIL FROM:<$from>", [250]);
            $this->cmd($fp, "RCPT TO:<$to>", [250, 251]);
            $this->cmd($fp, 'DATA', [354]);
            $domain = substr(strrchr($from, '@') ?: '@fixifax.com', 1);
            $all = ['Date' => date(DATE_RFC2822), 'To' => $to, 'Subject' => $subject,
                    'Message-ID' => '<' . bin2hex(random_bytes(12)) . '@' . $domain . '>'] + $headers;
            $msg = '';
            foreach ($all as $k => $v) {
                $msg .= $k . ': ' . $v . "\r\n";
            }
            $msg .= "\r\n" . $body;
            $msg = preg_replace('/^\./m', '..', $msg) ?? $msg; // dot-stuffing
            fwrite($fp, $msg . "\r\n.\r\n");
            $this->expect($fp, [250]);
            fwrite($fp, "QUIT\r\n");
        } finally {
            fclose($fp);
        }
    }

    private function cmd($fp, string $line, array $codes, bool $secret = false): string
    {
        fwrite($fp, $line . "\r\n");
        return $this->expect($fp, $codes, $secret ? '[credentials]' : $line);
    }

    private function expect($fp, array $codes, string $after = 'connect'): string
    {
        $response = '';
        while (($line = fgets($fp, 1024)) !== false) {
            $response .= $line;
            if (strlen($line) < 4 || $line[3] !== '-') {
                break;
            }
        }
        $code = (int)substr($response, 0, 3);
        if (!in_array($code, $codes, true)) {
            throw new RuntimeException('SMTP error after ' . $after . ': ' . trim($response));
        }
        return $response;
    }
}
