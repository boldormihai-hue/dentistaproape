<?php
declare(strict_types=1);
header('Cache-Control: no-store');
if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); exit; }
$event = $_POST['event'] ?? '';
if (!is_string($event) || !in_array($event, ['page','call','website','directions','partner'], true)) { http_response_code(400); exit; }
if (isset($_SERVER['HTTP_ORIGIN']) && $_SERVER['HTTP_ORIGIN'] !== 'https://dentistaproape.com' && $_SERVER['HTTP_ORIGIN'] !== 'https://www.dentistaproape.com') { http_response_code(403); exit; }
$dir = dirname(__DIR__) . '/dentistaproape-private';
if (!is_dir($dir) && !mkdir($dir, 0700, true) && !is_dir($dir)) { http_response_code(503); exit; }
$file = $dir . '/metrics-' . gmdate('Y-m-d') . '.json';
$handle = fopen($file,'c+');
if (!$handle || !flock($handle, LOCK_EX)) { http_response_code(503); exit; }
$data = json_decode(stream_get_contents($handle), true);
if (!is_array($data)) $data = [];
$data[$event] = min(10000000, ((int)($data[$event] ?? 0)) + 1);
rewind($handle); ftruncate($handle,0); fwrite($handle,json_encode($data)); fflush($handle); flock($handle,LOCK_UN); fclose($handle); @chmod($file,0600);
http_response_code(204);
