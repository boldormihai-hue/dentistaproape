<?php
// Read-only source-linked records; never pretend cartographic or historical data is verified.
header('Content-Type: text/html; charset=UTF-8');
header('X-Robots-Tag: noindex, follow');
header('Referrer-Policy: strict-origin');
function esc($v) { return htmlspecialchars((string)$v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }
function load_data($path) { $s = @file_get_contents(__DIR__ . '/data/' . $path); return $s === false ? null : json_decode($s, true); }
function safe_url($url) {
  if (!is_string($url) || strlen($url) > 500 || !filter_var($url, FILTER_VALIDATE_URL)) return false;
  $p = parse_url($url); return isset($p['scheme'],$p['host']) && in_array($p['scheme'], ['http','https'], true) && !isset($p['user']) && !isset($p['pass']);
}
function site_path($path) { return is_string($path) && preg_match('~^dentisti/[a-z0-9/-]+\.html$~D', $path); }
$type = isset($_GET['tip']) && is_string($_GET['tip']) ? $_GET['tip'] : '';
$id = isset($_GET['id']) && is_string($_GET['id']) ? $_GET['id'] : '';
$r = null; $data = null; $supplement = null; $title = 'Profil indisponibil'; $kind = '';
if ($type === 'osm' && preg_match('~^osm-(node|way|relation)-[0-9]+$~D',$id)) {
 $data = load_data('openstreetmap-dentisti.json');
 foreach (($data['records'] ?? []) as $row) { if (($row['id'] ?? '') === $id) { $r = $row; break; } }
 if ($r && site_path($r['official_path'] ?? null)) { header('Location: /'.$r['official_path'], true, 302); exit; }
 if ($r) { $title = $r['name']; $kind = 'Date OpenStreetMap – neconfirmate'; $extras = load_data('map-verified-details.json'); $supplement = $extras[$id] ?? null; if (is_array($supplement) && safe_url($supplement['source'] ?? null)) { $title = $supplement['name']; $kind = 'Centru de radiologie – informații publicate de operator'; } else { $supplement = null; } }
} elseif ($type === 'cas' && preg_match('~^cas-[a-f0-9]{16}$~D',$id)) {
 $data = load_data('cnas-furnizori-20260331.json');
 foreach (($data['records'] ?? []) as $row) { if (($row['record_id'] ?? '') === $id) { $r=$row; break; } }
 if ($r) { $title=$r['name']; $kind='Registru istoric CAS – 31.03.2026'; }
}
if (!$r) http_response_code(404);
?><!doctype html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,follow"><title><?=esc($title)?> | Dentist Aproape</title><link rel="stylesheet" href="/assets/site.css"><script defer src="/assets/site.js"></script></head><body><a class="skip" href="#main">Sari la conținut</a><header class="header"><div class="wrap nav"><a href="/" class="logo"><span class="logo-mark" aria-hidden="true">+</span><span>Dentist <span>Aproape</span></span></a><nav aria-label="Navigare principală"><a href="/cabinete.html">Caută dentist</a><a href="/dentisti.html">Profiluri documentate</a><a href="/harta.html">Hartă</a><a href="/cnas.html">CAS</a></nav></div></header><main id="main"><div class="wrap pagehead"><p class="crumb"><a href="/">Acasă</a> / <a href="/cabinete.html">Director național</a></p><h1><?=esc($title)?></h1><?php if ($r): ?><p class="lead"><?=esc($kind)?></p><?php endif; ?></div><section class="wrap section narrow">
<?php if (!$r): ?><div class="notice"><p>Profilul nu există sau a fost retras. <a href="/cabinete.html">Revenire la director</a>.</p></div>
<?php elseif ($type === 'osm'): ?>
<?php if ($supplement): ?><div class="notice"><strong>Centru de radiologie / imagistică dentară, nu cabinet de tratament stomatologic.</strong> Datele operatorului sunt prezentate separat de punctul cartografic. Confirmă serviciile și programul înainte de deplasare.</div><article class="box"><span class="tag">Date documentate de operator</span><h2>Informații despre centru</h2><dl>
<div><dt>Denumire</dt><dd><?=esc($supplement['name'])?></dd></div>
<div><dt>Adresă documentată</dt><dd><?=esc($supplement['address'])?></dd></div>
<div><dt>Telefon documentat</dt><dd><?=esc($supplement['phone'])?></dd></div>
<div><dt>E-mail</dt><dd><?=esc(($supplement['email'] ?? '') ?: 'Nepublicat în sursa consultată')?></dd></div>
<div><dt>Program</dt><dd><?=esc(($supplement['hours'] ?? '') ?: 'Neconfirmat')?><?php if (safe_url($supplement['hours_source'] ?? null)): ?> · <a href="<?=esc($supplement['hours_source'])?>" rel="noopener">Sursa programului</a><?php endif; ?></dd></div>
<div><dt>Servicii</dt><dd><?=esc($supplement['services'])?><?php if (safe_url($supplement['service_source'] ?? null)): ?> · <a href="<?=esc($supplement['service_source'])?>" rel="noopener">Sursa serviciilor</a><?php endif; ?></dd></div>
<div><dt>Tarife</dt><dd><?php if (safe_url($supplement['price_source'] ?? null)): ?><a href="<?=esc($supplement['price_source'])?>" rel="noopener">Lista operatorului</a><?php else: ?>Nu sunt documentate; întreabă operatorul.<?php endif; ?></dd></div>
<div><dt>Programare</dt><dd><?=esc(($supplement['booking_note'] ?? '') ?: 'Confirmă cu operatorul.')?><?php if (safe_url($supplement['booking_source'] ?? null)): ?> · <a href="<?=esc($supplement['booking_source'])?>" rel="noopener">Formularul operatorului</a><?php endif; ?></dd></div>
<div><dt>Data documentării</dt><dd><?=esc($supplement['checked'])?> · <a href="<?=esc($supplement['source'])?>" rel="noopener">Sursă oficială / contact</a></dd></div></dl><p class="small">Nu am verificat individual coordonatele sau disponibilitatea actuală a serviciilor. Datele originale OpenStreetMap sunt mai jos.</p></article><?php else: ?><div class="notice"><strong>Locație cartografiată, neconfirmată individual.</strong> Informațiile sunt contribuții comunitare și pot fi incomplete sau vechi. Verifică direct existența, contactul și adresa înainte de deplasare.</div><?php endif; ?>
<?php if (!empty($r['possible_overlap'])): ?><p class="notice">Posibilă suprapunere cu un alt profil. Nu am confirmat identitatea aceleiași locații.</p><?php endif; ?><?php if (!empty($r['source_conflict'])): $c=$r['source_conflict']; ?><div class="notice"><strong>Adresă diferită în sursa clinicii.</strong> <?=esc($c['note'] ?? '')?> <?php if (safe_url($c['source'] ?? null)): ?><a rel="noopener" href="<?=esc($c['source'])?>">Sursă oficială</a><?php endif; ?> <?php if (site_path($c['profile_path'] ?? null)): ?><a href="/<?=esc($c['profile_path'])?>">Profil documentat</a><?php endif; ?></div><?php endif; ?><article class="box"><span class="tag">Date cartografice</span><h2>Informații disponibile</h2><dl>
<div><dt>Județ</dt><dd><?=esc($r['county'] ?? 'Nespecificat')?></dd></div>
<div><dt>Zonă / localitate</dt><dd><?=esc($r['city'] ?? '')?><?php if (!empty($r['city_original'])): ?> (denumire standardizată)<?php endif; ?><?php if (($r['location_basis'] ?? '')==='municipal_boundary'): ?> (UAT identificată din limitele OSM, nu adresă confirmată)<?php endif; ?></dd></div>
<div><dt>Adresă din hartă</dt><dd><?=esc(($r['address'] ?? '') ?: 'Nepublicată în sursă')?></dd></div>
<?php if (!empty($r['phone']) && preg_match('~^[+0-9(). -]{7,25}$~D',$r['phone'])): ?><div><dt>Telefon din hartă (neconfirmat)</dt><dd><?=esc($r['phone'])?></dd></div><?php else: ?><div><dt>Telefon</dt><dd>Nu este disponibil sau confirmat în sursa noastră.</dd></div><?php endif; ?>
<?php if (!empty($r['hours'])): ?><div><dt>Program etichetat în hartă (neconfirmat)</dt><dd><?=esc($r['hours'])?></dd></div><?php else: ?><div><dt>Program</dt><dd>Neconfirmat.</dd></div><?php endif; ?>
<?php if (!empty($r['website'])): ?><div><dt>Site indicat în sursa cartografică</dt><dd>Neconfirmat; consultă obiectul original pe OpenStreetMap.</dd></div><?php else: ?><div><dt>Site</dt><dd>Neidentificat în sursă.</dd></div><?php endif; ?>
<div><dt>Servicii, tarife și programări</dt><dd>Nu sunt confirmate individual. Verifică direct cabinetul.</dd></div><div><dt>Contract CAS actual</dt><dd>Neconfirmat. <a href="/cnas.html">Vezi registrul istoric</a>.</dd></div>
<div><dt>Data extrasului OSM</dt><dd><?=esc(substr($data['data_timestamp'] ?? '',0,10))?></dd></div><div><dt>Data consultării setului</dt><dd><?=esc($r['checked'] ?? '')?></dd></div></dl>
<div class="actions"><?php if (preg_match('~^https://www\.openstreetmap\.org/(node|way|relation)/[0-9]+$~D',$r['source'] ?? '')): ?><a class="btn" rel="noopener" href="<?=esc($r['source'])?>">Vezi obiectul pe OpenStreetMap</a><?php endif; ?><a class="btn secondary" href="/cabinete.html?county=<?=rawurlencode($r['county'] ?? '')?>">Alte cabinete din județ</a></div></article>
<p class="small">Date: <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a> · <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a> · <a href="/data/openstreetmap-dentisti.json" download>Setul de date adaptat</a>. <a href="/contact.html?tip=correction">Semnalează o eroare</a>.</p>
<?php else: ?>
<div class="notice"><strong>Situație istorică, nu o confirmare a contractului actual.</strong> Înregistrarea este a unui furnizor – nu identifică o locație de prestare, adresă, telefon sau program.</div><article class="box"><span class="tag">Registru oficial istoric</span><h2>Înregistrarea furnizorului</h2><dl><div><dt>Denumire juridică</dt><dd><?=esc($r['name'])?></dd></div><div><dt>Casa de asigurări</dt><dd><?=esc($r['county'])?></dd></div><div><dt>Data instantaneului</dt><dd>31 martie 2026</dd></div><div><dt>Adresă / contact</dt><dd>Nu sunt incluse în set. Verifică direct furnizorul și casa de asigurări.</dd></div></dl><div class="actions"><a class="btn" href="/cnas.html?county=<?=rawurlencode($r['county'])?>">Vezi registrul județean</a><?php if (site_path($r['profile_path'] ?? null)): ?><a class="btn secondary" href="/<?=esc($r['profile_path'])?>">Profil asociat entității (nu confirmă contractul)</a><?php endif; ?></div></article><p class="small">Sursă: <a rel="noopener" href="<?=esc(safe_url($data['source'] ?? null)?$data['source']:'https://data.gov.ro/') ?>">CNAS – Contracte STOM 31.03.2026</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · extras adaptat: denumire și CAS, fără identificatori fiscali. <a href="/data/cnas-furnizori-20260331.json" download>Descarcă datele</a>.</p>
<?php endif; ?></section></main><footer class="footer"><div class="wrap"><div><strong>Dentist Aproape</strong><p>Director independent • România</p></div><div><a href="/despre-noi.html">Metodologie</a><a href="/contact.html">Contact și corecturi</a><a href="/confidentialitate.html">Confidențialitate</a><a href="/termeni.html">Termeni</a></div></div></footer></body></html>
