<?php
declare(strict_types=1);
// CLI only. Never deploy this file inside public_html.
if (PHP_SAPI !== 'cli') { http_response_code(403); exit; }
$dir=__DIR__;
$counts=['page'=>0,'call'=>0,'website'=>0,'directions'=>0,'partner'=>0];
$daily=[];
for ($i=29;$i>=0;$i--) {
  $date=gmdate('Y-m-d',time()-$i*86400); $file=$dir.'/metrics-'.$date.'.json';
  if (!is_file($file)) continue;
  $fp=fopen($file,'r');
  if (!$fp || !flock($fp,LOCK_SH)) continue;
  $d=json_decode(stream_get_contents($fp),true);flock($fp,LOCK_UN);fclose($fp);
  if (!is_array($d)) continue;
  $row=[];
  foreach($counts as $k=>$n){$row[$k]=max(0,(int)($d[$k]??0));$counts[$k]+=$row[$k];}
  $daily[$date]=$row;
}
$requests=['listing'=>0,'correction'=>0,'remove'=>0,'claim'=>0,'basic'=>0,'plus'=>0,'website'=>0];
$test=0;$p=$dir.'/requests.json';
if (is_file($p)) {
  $fp=fopen($p,'r');
  if ($fp && flock($fp,LOCK_SH)) {
    $rows=json_decode(stream_get_contents($fp),true);
    if(is_array($rows))foreach($rows as $r){
      if (($r['website']??'')==='https://example.com/dentist-aproape-functional-test'){$test++;continue;}
      $t=$r['type']??'';if(isset($requests[$t]))$requests[$t]++;
    }
    flock($fp,LOCK_UN);fclose($fp);
  }
}
$public=dirname($dir).'/public_html/data/';
if (!is_dir($public)) $public=dirname($dir).'/site/data/'; // CI build path
function readJson(string $path): array {
  if (!is_file($path)) return [];
  $raw=file_get_contents($path); if ($raw===false) return [];
  $result=json_decode($raw,true); return is_array($result)?$result:[];
}
$base=readJson($public.'dentisti.json');
$osm=readJson($public.'openstreetmap-dentisti.json');
$cnas=readJson($public.'cnas-furnizori-20260331.json');
if (empty($base['dentisti']) || empty($osm['records']) || empty($cnas['records'])) {fwrite(STDERR, 'Missing directory data'.PHP_EOL); exit(2);}
$profiles=$base['dentisti'];
$coverage=['with_public_phone'=>0,'with_documented_hours'=>0,'with_documented_services'=>0,'with_price_source'=>0,'with_emergency_service'=>0,'with_historic_cas_entity_match'=>0];
foreach($profiles as $clinic){
  if(!empty($clinic['phone']))$coverage['with_public_phone']++;
  if(!empty($clinic['hours']))$coverage['with_documented_hours']++;
  if(!empty($clinic['services']))$coverage['with_documented_services']++;
  if(!empty($clinic['price_source']))$coverage['with_price_source']++;
  if(in_array('Urgențe stomatologice',$clinic['services']??[],true))$coverage['with_emergency_service']++;
  if(!empty($clinic['cas_snapshot']))$coverage['with_historic_cas_entity_match']++;
}
$casCount=count($cnas['records']);$casJurisdictions=count(array_unique(array_column($cnas['records'],'county')));
$report=['generated_at'=>gmdate(DATE_ATOM),'source'=>'first-party aggregate events; not unique users or bookings; QA visits may be included','last_30_days'=>$counts,'daily'=>$daily,'requests_by_type'=>$requests,'test_requests_excluded'=>$test,'official_profiles'=>count($base['dentisti']??[]),'official_cities'=>count($base['orase']??[]),'profile_coverage'=>$coverage,'official_profile_goal'=>500,'official_profile_gap'=>max(0,500-count($profiles)),'osm_objects'=>count($osm['records']??[]),'cnas_historical_records'=>$casCount,'cnas_historical_jurisdictions'=>$casJurisdictions,'cnas_snapshot_date'=>$cnas['snapshot']??null,'cnas_note'=>'historical provider-CAS records; not active independently verified clinics','active_paid_customers'=>'not tracked; no payment system enabled'];
$dest=$dir.'/daily-report.json';$tmp=$dest.'.'.getmypid().'.tmp';
if (file_put_contents($tmp,json_encode($report,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE),LOCK_EX)===false)exit(1);
chmod($tmp,0600);if(!rename($tmp,$dest))exit(1);
echo "Dentist Aproape daily report generated\n";
