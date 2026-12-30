<?php
declare(strict_types=1);
header('Cache-Control: no-store');
if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); exit; }
function done(string $status): void { header('Location: /contact.html?status='.$status, true, 303); exit; }
if (isset($_SERVER['HTTP_ORIGIN']) && !in_array($_SERVER['HTTP_ORIGIN'],['https://dentistaproape.com','https://www.dentistaproape.com'],true)) { http_response_code(403); exit; }
$type = $_POST['type'] ?? ''; $url = trim(is_string($_POST['website'] ?? '') ? $_POST['website'] : '');
if (!empty($_POST['fax']) || !in_array($type,['listing','correction','basic','plus','remove','website','claim'],true) || !is_string($url) || strlen($url)>300 || !filter_var($url,FILTER_VALIDATE_URL) || !in_array(parse_url($url, PHP_URL_SCHEME),['http','https'],true) || parse_url($url, PHP_URL_USER) || parse_url($url, PHP_URL_PASS) || parse_url($url, PHP_URL_QUERY) || parse_url($url, PHP_URL_FRAGMENT) || empty($_POST['consent'])) done('invalid');
$dir=dirname(__DIR__).'/dentistaproape-private';
if (!is_dir($dir) && !mkdir($dir,0700,true) && !is_dir($dir)) done('error');
$file=$dir.'/requests.json'; $handle=fopen($file,'c+');
if (!$handle || !flock($handle,LOCK_EX)) done('error');
$data=json_decode(stream_get_contents($handle),true); if(!is_array($data)) $data=[];
$cutoff=time()-90*86400;
$data=array_values(array_filter($data,static fn($r)=>is_array($r)&&($r['time']??0)>$cutoff));
$day=gmdate('Y-m-d'); $daily=0; $duplicate=false;
foreach($data as $r){if(gmdate('Y-m-d',(int)$r['time'])===$day)$daily++;if($r['type']===$type && $r['website']===$url)$duplicate=true;}
if(!$duplicate && $daily>=100){flock($handle,LOCK_UN);fclose($handle);done('error');}
if(!$duplicate)$data[]=['time'=>time(),'type'=>$type,'website'=>$url];
rewind($handle);ftruncate($handle,0);$ok=fwrite($handle,json_encode($data,JSON_UNESCAPED_SLASHES|JSON_UNESCAPED_UNICODE));fflush($handle);flock($handle,LOCK_UN);fclose($handle);@chmod($file,0600);
done($ok===false?'error':'ok');
