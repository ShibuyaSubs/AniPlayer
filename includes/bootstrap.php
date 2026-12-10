<?php
declare(strict_types=1);
$configFile=__DIR__.'/../config/config.php';
if(!is_file($configFile)){http_response_code(500);exit('Falta config/config.php. Copia config.example.php y configura la base de datos.');}
$config=require $configFile;
if(session_status()!==PHP_SESSION_ACTIVE){$secure=(!empty($_SERVER['HTTPS'])&&$_SERVER['HTTPS']!=='off');session_set_cookie_params(['httponly'=>true,'secure'=>$secure,'samesite'=>'Lax']);session_start();}
require_once __DIR__.'/functions.php';
try{$dsn=sprintf('mysql:host=%s;dbname=%s;charset=%s',$config['db']['host'],$config['db']['name'],$config['db']['charset']??'utf8mb4');$pdo=new PDO($dsn,$config['db']['user'],$config['db']['pass'],[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC,PDO::ATTR_EMULATE_PREPARES=>false]);}
catch(PDOException $e){http_response_code(500);exit('No se pudo conectar con la base de datos. Revisa config/config.php.');}
