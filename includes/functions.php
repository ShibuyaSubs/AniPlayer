<?php
declare(strict_types=1);
function e(?string $value): string { return htmlspecialchars($value ?? '', ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }
function require_admin(): void { if (empty($_SESSION['admin_id'])) { header('Location: /admin/login.php'); exit; } }
function csrf_token(): string { if (empty($_SESSION['csrf_token'])) $_SESSION['csrf_token'] = bin2hex(random_bytes(32)); return $_SESSION['csrf_token']; }
function verify_csrf(): void { $sent=$_POST['csrf_token']??''; if(!is_string($sent)||!hash_equals($_SESSION['csrf_token']??'',$sent)){http_response_code(419);exit('Solicitud vencida. Recarga la página e inténtalo nuevamente.');} }
function valid_http_url(string $url): bool { if(!filter_var($url,FILTER_VALIDATE_URL)) return false; return in_array(strtolower((string)parse_url($url,PHP_URL_SCHEME)),['http','https'],true); }
function make_public_id(): string { return bin2hex(random_bytes(8)); }
