<?php
declare(strict_types=1);
require __DIR__.'/../includes/bootstrap.php';
if(!empty($_SESSION['admin_id'])){header('Location: /admin/dashboard.php');exit;}
$error='';
if($_SERVER['REQUEST_METHOD']==='POST'){verify_csrf();$stmt=$pdo->prepare('SELECT id,username,password_hash FROM users WHERE username=? LIMIT 1');$stmt->execute([trim((string)($_POST['username']??''))]);$user=$stmt->fetch();if($user&&password_verify((string)($_POST['password']??''),$user['password_hash'])){session_regenerate_id(true);$_SESSION['admin_id']=(int)$user['id'];$_SESSION['admin_username']=$user['username'];header('Location: /admin/dashboard.php');exit;}$error='Usuario o contraseña incorrectos.';}
?>
<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Acceso · AniPlayer</title><link rel="stylesheet" href="/assets/css/admin.css"></head><body class="auth-page"><main class="auth-card"><div class="brand">AniPlayer</div><h1>Panel de administración</h1><p class="muted">Inicia sesión para administrar tus reproductores.</p><?php if($error):?><p class="error"><?=e($error)?></p><?php endif;?><form method="post"><input type="hidden" name="csrf_token" value="<?=e(csrf_token())?>"><label>Usuario<input name="username" autocomplete="username" required></label><label>Contraseña<input type="password" name="password" autocomplete="current-password" required></label><button class="button" type="submit">Iniciar sesión</button></form></main></body></html>
