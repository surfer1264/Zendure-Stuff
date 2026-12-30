// Copyright (c) 2025-2026 surfer1264, MIT License
// https://github.com/surfer1264/Zendure-Stuff
// Diesen Hinweis in Kopien erhalten / Keep this notice in copies
//
// =====================================================================
// zenDash-API + Watchdog (zendash_watch_src.js)
//
// Ein Script, zwei einzeln abschaltbare Module:
//   API      - JSON-Endpunkte fuers Dashboard (config_api / status_api /
//              kvs_set_api) und Auto-Stop beim manuellen Laden.
//   Watchdog - Meldungen bei vollem Akku, hoher Temperatur, Zell-
//              Unterspannung und nicht erreichbaren Hubs, dazu ein
//              Digest zu Sonnenauf- und -untergang.
//
// Beide Module teilen sich EINEN Poll je Hub, EINEN Ueberlappungsschutz
// und EINE Nachrichten-Warteschlange. Dadurch laufen Hub-Abfrage, KVS-
// Schreiben und Nachrichtenversand (HTTPS bei Signal/WhatsApp) nie
// gleichzeitig - genau diese Spitzen addierten sich, solange es zwei
// getrennte Scripte waren.
//
// WICHTIG: CONFIG.devices MUSS zur CONFIG des Regel-Scripts passen (gleiche
// IPs, gleiche Reihenfolge = gleicher Index i wie "zdmc_dev{i}_...").
// Jedes eingetragene Geraet ist fuer die API relevant; "watch" legt nur
// fest, ob der Watchdog es zusaetzlich ueberwacht.
//
// Endpunkte (nur bei api.enabled, alle mit CORS):
//   GET config_api  -> { version, setpoint, hysteresis, dischargeFixed,
//                        dischargeStartupPower, dischargeResetMargin,
//                        devices:[{..., lastFull, gridOffMode}] }
//   GET status_api  -> { grid:{power,online},
//                        hubs:[{id,soc,power,acMode,socLimit,
//                               gridReverse,pv,minVol,online,
//                               home,gridIn,packIn,packOut,socSet,
//                               minSocHw,temp,offGrid,gridOffModeHw,heatState,
//                               packTempLow,isError,packs}] }
//                      ?bg=wake: ein einzelner Poll (Cloud-Upload), ?bg=read: nur lesen
//   GET kvs_set_api?data={"zdmc_...":wert} -> { success, written }
//
// AUTO-STOP MANUELLES LADEN: Laedt ein Geraet manuell (dischargeAllowed=0,
// reverse=0, inputLimit>0) und meldet der Hub socLimit=1, wird der manuelle
// Modus automatisch beendet. Laeuft auch ohne offenes Dashboard. Der
// Vorzustand (preManual) lebt nur im Speicher; nach einem Neustart
// Fallback dischargeAllowed=1/reverse=1.
//
// LETZTE VOLLLADUNG: Meldet ein Hub SoC = 100 % (nur echte 100 %), wird
// das lokale Datum als JJJJMMTT in zdmc_dev{i}_lastFull abgelegt - EIN
// KVS-Schreibvorgang je Geraet und Tag, danach ruht die Funktion bis
// Mitternacht. config_api liefert den Wert je Geraet als lastFull (0 = noch
// nie erfasst). Der Watchdog prueft einmal taeglich beim Morgen-Update, ob
// ein ueberwachtes Geraet seit 20 Tagen nicht mehr voll war.
//
// Aenderungen je Version: CHANGELOG.md in diesem Ordner.
// =====================================================================
let SCRIPT_TYPE = "zdmc-zendash-watch";
let VERSION = "4.9.0";
let CONFIG_SCHEMA = 1;
let CONFIG = {
  // ------------------------------------------------------------------
  // GERAETEBLOCK - wie im Regel-Script, gleiche Reihenfolge.
  // watch: true  = Watchdog ueberwacht dieses Geraet zusaetzlich
  //        false = nur API/Dashboard
  // ------------------------------------------------------------------
  devices: [
    {
      ip: "192.168.178.143",
      label: "SF2400",
      minSoc: 15,
      maxSoc: 100,
      dischargeAllowed: true,
      reverse: true,
      maxInputPower: 1000,
      maxOutput: 800,
      inputLimit: 0,
      watch: true
    },
    {
      ip: "192.168.178.150",
      label: "SF800",
      minSoc: 15,
      maxSoc: 100,
      dischargeAllowed: true,
      reverse: true,
      maxInputPower: 2000,
      maxOutput: 2000,
      inputLimit: 0,
      watch: true
    }
  ],

  // ------------------------------------------------------------------
  // MODUL API (Dashboard)
  // ------------------------------------------------------------------
  api: {
    enabled: true,

    // "<IP>"  = KVS auf dem Regler-Shelly, Zugriff per RPC ueber HTTP
    //           (Normalfall - beide Scripte passen nicht auf einen Shelly).
    //           Voraussetzung: dort ist keine Authentifizierung aktiv.
    // "local" = KVS auf DIESEM Geraet (nur zum Testen ohne Regler).
    kvsHost: "192.168.178.117",

    // Reine Anzeige im Dashboard - 1:1 aus dem Regel-Script kopieren.
    hysteresis: 12,

    // Untere Grenze fuer zdmc_dischargeFixed (0 ausgenommen) - 1:1 aus
    // CONFIG.dischargeStartupPower im Regel-Script kopieren.
    dischargeStartupPower: 40,

    // Netzmessung - gleiche Struktur/Feldnamen wie im Regel-Script.
    gridSource: "remote",            // "local", "remote", "http_json"
    gridSourceIp: "192.168.178.117", // nur bei "remote"
    gridSourceEmId: 0,               // nur bei "remote"/"local"
    gridSourceUrl: "http://<IP-of-your-meter>/properties/report", // nur bei "http_json"
    gridSourceField: "total_power",  // auch Array fuer Pfade, z.B. ["StatusSNS","SML","Watt_Summe"]
    gridSourceInvert: false,

    // Takt bei offenem Dashboard bzw. manuellem Laden. Bewusst langsamer
    // als die Dashboard-Seite (4 s) - die Anzeige ist bis zu 8 s alt.
    pollIntervalSec: 8
  },

  // ------------------------------------------------------------------
  // MODUL WATCHDOG
  // ------------------------------------------------------------------
  watchdog: {
    enabled: true,

    // Abfrage-Intervall, wenn KEIN Dashboard offen ist. Bei offenem
    // Dashboard wertet der Watchdog die ohnehin geholten Daten aus.
    intervalSec: 120,

    vollSchwelle: 99,      // %
    entladeReset: 90,      // %
    minVoltWarn: 2.9,      // V
    minVoltReset: 3.1,     // V
    tempWarn: 45.0,        // °C
    tempReset: 30.0,       // °C

    // Meldung, wenn ein Hub so lange nicht erreichbar bzw. sein Report
    // nicht auswertbar ist (ersetzt errorThreshold - zaehlt Zeit statt
    // Fehlversuche und ist damit unabhaengig vom Poll-Takt).
    offlineAlarmMin: 10,

    sunriseOffset: 0,      // Min
    sunsetOffset: 0        // Min
  },

  // ------------------------------------------------------------------
  // NACHRICHTEN (von beiden Modulen genutzt)
  // ------------------------------------------------------------------
  notify: {
    enabled: false,
    typ: "WEBHOOK",        // "SIGNAL", "WHATSAPP" oder "WEBHOOK"
    phone: "PHONE-STRING",
    apiKey: "YOUR_API_KEY",
    webhookUrl: "http://<IP-ADRESSE>:8123/api/webhook/<id>",
    maxMessageLength: 900,
    // Meldungen aus dem API-Modul: Auto-Stop erfolgreich / fehlgeschlagen
    apiEvents: true
  },

  httpTimeout: 5,

  // false = nur wichtige Meldungen
  // true  = zusaetzlich API-Aufrufe mit Werten, KVS-Schreibvorgaenge,
  //         Moduswechsel, Nachrichtenversand, Watchdog-Ereignisse
  debug: false
};

// Ab 3.2 gibt es keine eigene API-Version mehr: config_api liefert VERSION
// aus. Das Dashboard zaehlt ab 5.0.0 eigenstaendig und prueft nur, ob
// dieses Script mindestens seine MIN_SCRIPT-Version hat.

// =====================================================
// Plausibilitaets-Checks
// =====================================================

let API_ON = !!(CONFIG.api && CONFIG.api.enabled);
let WD_ON = !!(CONFIG.watchdog && CONFIG.watchdog.enabled);
let W = CONFIG.watchdog;

let DBG = !!CONFIG.debug;

// Nachrichten-Block. Fehlt "notify", aber ein alter Watchdog-Block
// "signal" ist vorhanden (aus myconfig_Watchdog.js uebernommen), wird der
// verwendet - sonst ginge die Einstellung stillschweigend verloren.
let N = CONFIG.notify;
if (!N && CONFIG.signal) {
  N = CONFIG.signal;
  print("HINWEIS: CONFIG.signal (altes Watchdog-Format) wird als CONFIG.notify verwendet.");
}
if (N && CONFIG.signal && N !== CONFIG.signal) {
  print("HINWEIS: CONFIG.signal (altes Watchdog-Format) wird ignoriert - es gilt CONFIG.notify (typ " + N.typ + ").");
}
if (!N) N = { enabled: false };
N.typ = String(N.typ || "").toUpperCase();
if (N.typ !== "SIGNAL" && N.typ !== "WHATSAPP" && N.typ !== "WEBHOOK") {
  print("WARNUNG: notify.typ '" + N.typ + "' unbekannt (SIGNAL, WHATSAPP, WEBHOOK) - Nachrichten abgeschaltet.");
  N.enabled = false;
}
if (!(N.maxMessageLength > 50)) N.maxMessageLength = 900;
if (N.apiEvents === undefined) N.apiEvents = true;

if (CONFIG.httpTimeout < 3) CONFIG.httpTimeout = 3;
if (!(CONFIG.api.pollIntervalSec >= 4)) CONFIG.api.pollIntervalSec = 8;

if (typeof CONFIG.api.dischargeStartupPower !== "number" || CONFIG.api.dischargeStartupPower < 1) {
  CONFIG.api.dischargeStartupPower = 40;
}

if (!(W.intervalSec >= 60)) W.intervalSec = 60;
if (!(W.offlineAlarmMin >= 1)) W.offlineAlarmMin = 1;
if (W.entladeReset >= W.vollSchwelle) W.entladeReset = W.vollSchwelle - 5;
if (W.minVoltReset <= W.minVoltWarn) W.minVoltReset = W.minVoltWarn + 0.1;
if (W.tempReset >= W.tempWarn) W.tempReset = W.tempWarn - 5;

// Mindestabstand minSoc/maxSoc in Prozentpunkten - wie im Regel-Script.
let SOC_GAP = 5;

let WATCH_COUNT = 0;
for (let i = 0; i < CONFIG.devices.length; i++) {
  let d = CONFIG.devices[i];
  d.watch = (d.watch !== false);
  if (d.watch) WATCH_COUNT++;
  // Grenzen wie im Regel-Script normalisieren, damit die Dashboard-Regler
  // dieselben Bereiche anbieten, die der Regler auch akzeptiert.
  d.minSoc = Math.max(10, Math.min(100 - SOC_GAP, d.minSoc || 10));
  d.maxSoc = Math.max(d.minSoc + SOC_GAP, Math.min(100, d.maxSoc || 100));
  if (typeof d.inputLimit !== "number") d.inputLimit = 0;
  d.inputLimit = Math.max(0, Math.min(d.maxInputPower || 0, d.inputLimit));
}

if (CONFIG.devices.length === 0) print("WARNUNG: CONFIG.devices ist leer!");
if (!API_ON && !WD_ON) print("WARNUNG: api und watchdog sind beide abgeschaltet - Script tut nichts.");

// =====================================================
// Allgemeine Helfer
// =====================================================

// Aufrufer pruefen DBG VOR dem Zusammenbau des Textes ("if (DBG) ..."),
// damit bei abgeschaltetem Debug keine Strings gebaut werden.
function logDebug(msg) {
  print("[DEBUG] " + msg);
}

// Nur im Debug-Modus aufgerufen ("if (DBG) memLog(...)"): Heap-Stand ausgeben
function memLog(tag) {
  let st = Shelly.getComponentStatus("script:" + Shelly.getCurrentScriptId());
  if (st) logDebug("MEM " + tag + ": used " + st.mem_used + " peak " + st.mem_peak + " free " + st.mem_free);
}

function isNum(v) {
  return typeof v === "number" && !isNaN(v) && isFinite(v);
}

// ---------------------------------------------------------------------
// Werte aus JSON-Rohtext lesen, OHNE JSON.parse.
//
// Eine geparste /properties/report-Antwort (~1,2 kB, 60+ Felder) belegt
// mehrere hundert Variablen; aus dem Rohtext gelesen bleibt nur der String
// selbst im Speicher. Preis: Aendert Zendure Feldnamen oder Struktur, faellt
// das erst im Betrieb auf - deshalb liefern alle Helfer null statt zu raten.
//
// from/to begrenzen die Suche auf [from, to); to < 0 = bis Textende.
// Bewusst Offsets statt Teilstrings: s.slice() wuerde kopieren.
// ---------------------------------------------------------------------

function isWs(c) {
  return c === " " || c === "\n" || c === "\r" || c === "\t";
}

// Position direkt hinter "key": (Leerraum uebersprungen), sonst -1.
function jsonValuePos(s, key, from, to) {
  let tag = '"' + key + '"';
  let i = s.indexOf(tag, from || 0);
  if (i < 0 || (to >= 0 && i >= to)) return -1;
  i = s.indexOf(":", i + tag.length);
  if (i < 0 || (to >= 0 && i >= to)) return -1;
  let j = i + 1;
  while (j < s.length && isWs(s.charAt(j))) j++;
  return j;
}

// Zahl hinter "key": - auch als String ("12", z.B. aus der KVS) - oder null.
function jsonNum(s, key, from, to) {
  if (to === undefined) to = -1;
  let j = jsonValuePos(s, key, from, to);
  if (j < 0) return null;
  if (s.charAt(j) === '"') j++;
  let start = j;
  while (j < s.length) {
    let c = s.charAt(j);
    if ((c >= "0" && c <= "9") || c === "-" || c === "+" || c === "." || c === "e" || c === "E") j++;
    else break;
  }
  if (j === start) return null;
  let v = Number(s.slice(start, j));
  return (v !== v) ? null : v;
}

// String hinter "key": oder null (keine Escape-Behandlung, SNs sind ASCII).
function jsonStr(s, key, from, to) {
  let j = jsonValuePos(s, key, from, to);
  if (j < 0 || s.charAt(j) !== '"') return null;
  let e = s.indexOf('"', j + 1);
  if (e < 0 || (to >= 0 && e > to)) return null;
  return s.slice(j + 1, e);
}

// Billiger Vollstaendigkeits-Check: ein abgeschnittener Report endet nicht
// auf "}". Ohne ihn wuerden SoC/Temperatur vom Anfang noch gelesen, die
// Packs am Ende aber stillschweigend fehlen.
function endsWithBrace(s) {
  let e = s.length - 1;
  while (e >= 0 && isWs(s.charAt(e))) e--;
  return e >= 0 && s.charAt(e) === "}";
}

// =====================================================
// Ueberlappungsschutz - EINER fuer alles
//
// Gilt fuer: Poll (Netz + Hubs), config_api, kvs_set_api, Auto-Stop,
// Nachrichtenversand und die Startphase. Zaehler statt Flag, weil mehrere
// unabhaengige Nutzer ihn halten koennen.
// =====================================================

let busyCount = 0;
let busySince = 0;
let bgRunning = false;

// Laengster moeglicher Durchlauf: Netz + jeder Hub koennen in den Timeout
// laufen. Kleiner darf die Sicherung nicht sein, sonst greift sie mitten im
// Normalbetrieb und erlaubt genau die Ueberlappung, die sie verhindern soll.
let BUSY_TIMEOUT_MS = (CONFIG.devices.length + 1) * CONFIG.httpTimeout * 1000 + 5000;

function busyNow() {
  if (busyCount > 0 && (Date.now() - busySince) > BUSY_TIMEOUT_MS) {
    print("Ueberlappungsschutz haengt seit ueber " + (BUSY_TIMEOUT_MS / 1000) + " s - zurueckgesetzt");
    busyCount = 0;
    bgRunning = false;
    notifySending = false;
  }
  return busyCount > 0;
}

function busyEnter() {
  busyCount++;
  busySince = Date.now();
}

function busyLeave() {
  if (busyCount > 0) busyCount--;
}

// =====================================================
// Nachrichten - nie direkt senden, immer ueber die Warteschlange
//
// notify() legt nur ab. notifyPump() sendet genau EINE Nachricht, und nur
// wenn gerade nichts anderes laeuft (busyNow). Waehrend des Sendens ist der
// Schutz belegt - ein Poll wartet also, bis die Nachricht raus ist, und
// umgekehrt. Laeuft die Schlange ueber, faellt die aelteste Nachricht weg.
// =====================================================

let NOTIFY_MAX = 5;
let notifyQueue = [];
let notifySending = false;

let ENCODE_MAP = {
  " ": "%20", "ö": "oe", "ä": "ae", "ü": "ue", "ß": "ss",
  ":": "%3A", "(": "%28", ")": "%29", "\n": "%0A", "%": "%25",
  "°": "%C2%B0", "!": "%21", ",": "%2C", "&": "%26", "+": "%2B", "#": "%23"
};

function simpleEncode(str) {
  let out = "";
  for (let i = 0; i < str.length; i++) {
    let ch = str.charAt(i);
    out += (ENCODE_MAP[ch] || ch);
  }
  return out;
}

function notify(text) {
  print("[Meldung] " + text);
  if (!N.enabled) return;
  if (text.length > N.maxMessageLength) {
    text = text.substr(0, N.maxMessageLength - 15) + "\n...(gekuerzt)";
  }
  if (notifyQueue.length >= NOTIFY_MAX) {
    notifyQueue.splice(0, 1);
    print("Nachrichten-Warteschlange voll - aelteste Meldung verworfen.");
  }
  notifyQueue[notifyQueue.length] = text;
  if (DBG) logDebug("Nachricht eingereiht (" + N.typ + "), Warteschlange: " + notifyQueue.length);
}

function notifyPump() {
  if (notifySending || notifyQueue.length === 0) return;
  if (busyNow()) return;

  let text = notifyQueue[0];
  notifyQueue.splice(0, 1);
  if (DBG) logDebug("Sende Nachricht ueber " + N.typ + " (" + text.length + " Zeichen), danach noch " + notifyQueue.length + " in der Schlange");
  notifySending = true;
  busyEnter();

  let done = function (ok, info) {
    if (ok) { if (DBG) logDebug("Nachricht gesendet (" + N.typ + ", " + info + ")."); }
    else print("Fehler beim Senden der Nachricht: " + info);
    notifySending = false;
    busyLeave();
    // naechste Nachricht erst mit etwas Abstand, damit ein faelliger Poll
    // dazwischen kommen kann
    if (notifyQueue.length > 0) Timer.set(1000, false, notifyPump);
  };

  if (N.typ === "WEBHOOK") {
    Shelly.call("HTTP.Request", {
      method: "POST",
      url: N.webhookUrl,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
      timeout: CONFIG.httpTimeout
    }, function (res, err, msg) {
      if (err === 0) done(true, "HTTP " + (res ? res.code : "?"));
      else if (err === -104) done(true, "Timeout, vermutlich angekommen");
      else done(false, msg);
    });
    return;
  }

  let safeText = simpleEncode(text);
  let url;
  if (N.typ === "SIGNAL") {
    url = "https://api.callmebot.com/signal/send.php?phone=" + N.phone + "&apikey=" + N.apiKey + "&text=" + safeText;
  } else {
    url = "https://api.callmebot.com/whatsapp.php?phone=" + N.phone + "&text=" + safeText + "&apikey=" + N.apiKey;
  }
  safeText = null;

  Shelly.call("HTTP.GET", { url: url, timeout: CONFIG.httpTimeout }, function (res, err, msg) {
    res = null;
    if (err === 0) done(true, N.typ);
    else if (err === -104) done(true, "Timeout, vermutlich angekommen");
    else done(false, msg);
  });
}

// =====================================================
// KVS-Helfer (Modul API)
//
// lokal    - store ist ein fertiges Objekt {key: value, ...}
// entfernt - store ist der ROHE Antworttext; kvsValue() liest daraus
// Fehler   - store ist null; der Aufrufer nimmt die CONFIG-Vorgaben.
// =====================================================

let KVS_MATCH = "zdmc_*";

function kvsItemsToMap(rawItems) {
  let map = {};
  if (!rawItems) return map;
  if (Array.isArray(rawItems)) {
    for (let i = 0; i < rawItems.length; i++) {
      let entry = rawItems[i];
      if (entry && entry.key !== undefined) map[entry.key] = entry.value;
    }
  } else {
    for (let k in rawItems) {
      map[k] = rawItems[k].value !== undefined ? rawItems[k].value : rawItems[k];
    }
  }
  return map;
}

function kvsIsRemote() {
  return CONFIG.api.kvsHost !== "local" && CONFIG.api.kvsHost !== "";
}

// Hinweis: Die Firmware haelt die Antwort (res/result) fest, bis dieser
// Callback zurueckkehrt - auch "store = null" beim Aufrufer gibt vorher
// nichts frei. Wer danach noch viel Speicher braucht, verlaesst den
// Callback zuerst per Timer.set(0) (siehe serveConfig).
function kvsGetAll(callback) {
  if (!kvsIsRemote()) {
    Shelly.call("KVS.GetMany", { match: KVS_MATCH }, function (result, error_code) {
      if (error_code !== 0 || !result || !result.items) { callback(null); return; }
      callback(kvsItemsToMap(result.items));
    });
    return;
  }
  Shelly.call("HTTP.GET", {
    url: "http://" + CONFIG.api.kvsHost + "/rpc/KVS.GetMany?match=" + KVS_MATCH,
    timeout: CONFIG.httpTimeout
  }, function (res, error_code) {
    if (error_code !== 0 || !res || res.code !== 200) { callback(null); return; }
    let body = res.body;
    res = null;
    callback(body);
  });
}

function kvsValue(store, key) {
  if (store === null || store === undefined) return undefined;
  if (typeof store === "string") {
    let i = store.indexOf('"' + key + '"');
    if (i < 0) return undefined;
    let v = jsonNum(store, "value", i);
    return (v === null) ? undefined : v;
  }
  return store[key];
}

// Nur Zahlen zulassen - schuetzt die URL beim entfernten Schreiben und haelt
// die KVS sauber (alle zdmc_-Werte sind numerisch).
let NUM_CHARS = "0123456789-.";
function kvsSafeNumber(value) {
  let str = String(value);
  if (str.length === 0 || str.length > 12) return null;
  for (let i = 0; i < str.length; i++) {
    if (NUM_CHARS.indexOf(str.charAt(i)) < 0) return null;
  }
  return str;
}

function kvsSetOne(key, value, callback) {
  let str = kvsSafeNumber(value);
  if (str === null) {
    print("KVS: Wert fuer " + key + " abgelehnt (keine Zahl): " + value);
    callback(false);
    return;
  }
  if (DBG) {
    let cb0 = callback;
    callback = function (ok) {
      logDebug("KVS.Set " + key + "=" + str + (kvsIsRemote() ? " @" + CONFIG.api.kvsHost : " (lokal)") + " -> " + (ok ? "ok" : "FEHLER"));
      cb0(ok);
    };
  }
  if (!kvsIsRemote()) {
    Shelly.call("KVS.Set", { key: key, value: str }, function (result, error_code) {
      callback(error_code === 0);
    });
    return;
  }
  Shelly.call("HTTP.GET", {
    url: "http://" + CONFIG.api.kvsHost + "/rpc/KVS.Set?key=" + key + "&value=" + str,
    timeout: CONFIG.httpTimeout
  }, function (res, error_code) {
    callback(error_code === 0 && !!res && res.code === 200);
  });
}

// =====================================================
// Letzte Vollladung (echte 100 %) - ereignisgesteuert
//
// Ablauf je Geraet:
//   1. Im bestehenden Poll: SoC == 100 und nextCheckAt erreicht?
//      -> nur einen Merker setzen (reiner Zahlenvergleich, kein Datum).
//   2. Nach dem Poll (Report schon freigegeben): EINMAL das lokale Datum
//      lesen. Ist es schon gespeichert -> Ruhe bis Mitternacht. Sonst EIN
//      KVS-Schreibvorgang, danach ebenfalls Ruhe bis Mitternacht.
//   3. Bis Mitternacht passiert fuer dieses Geraet nichts mehr - kein
//      Datum, keine Statusabfrage, kein Schreiben.
// Fehler (Uhr noch nicht synchron, KVS nicht erreichbar): naechster Versuch
// fruehestens nach FULL_RETRY_MS beim naechsten gesehenen 100 %, hoechstens
// FULL_MAX_TRIES Schreibversuche je Tag.
//
// Gespeichert wird nur das lokale DATUM als Zahl JJJJMMTT (z.B. 20260925).
// Erfasst wird, solange ein Geraet ohnehin abgefragt wird: ueberwachte
// Geraete immer, Geraete mit watch:false nur bei offenem Dashboard.
// =====================================================

let FULL_SOC = 100;              // nur echte 100 % zaehlen
let NOT_FULL_DAYS = 20;          // Watchdog-Meldung ab so vielen Tagen
let FULL_RETRY_MS = 600000;      // nach Fehler fruehestens in 10 min erneut
let FULL_MAX_TRIES = 3;          // hoechstens so viele Schreibversuche je Tag

let LASTFULL = [];
for (let lfi = 0; lfi < CONFIG.devices.length; lfi++) {
  // day         - gespeichertes Datum (JJJJMMTT, 0 = unbekannt)
  // seen        - 100 % im letzten Poll gesehen, noch nicht bearbeitet
  // nextCheckAt - vorher wird 100 % gar nicht erst beachtet (Date.now, ms)
  // tries/triesDay - Schreibversuche am Tag triesDay
  LASTFULL[lfi] = { day: 0, seen: false, nextCheckAt: 0, tries: 0, triesDay: 0 };
}

// Tage seit 1970-01-01 -> JJJJMMTT (reine Ganzzahl-Rechnung, ohne Date).
function daysToDateNum(z) {
  z += 719468;
  let era = Math.floor(z / 146097);
  let doe = z - era * 146097;
  let yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
  let y = yoe + era * 400;
  let doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100));
  let mp = Math.floor((5 * doy + 2) / 153);
  let d = doy - Math.floor((153 * mp + 2) / 5) + 1;
  let m = (mp < 10) ? mp + 3 : mp - 9;
  if (m <= 2) y++;
  return y * 10000 + m * 100 + d;
}

// JJJJMMTT -> Tage seit 1970-01-01.
function dateNumToDays(n) {
  let y = Math.floor(n / 10000);
  let m = Math.floor(n / 100) % 100;
  let d = n % 100;
  if (m <= 2) y--;
  let era = Math.floor(y / 400);
  let yoe = y - era * 400;
  let doy = Math.floor((153 * (m > 2 ? m - 3 : m + 9) + 2) / 5) + d - 1;
  let doe = yoe * 365 + Math.floor(yoe / 4) - Math.floor(yoe / 100) + doy;
  return era * 146097 + doe - 719468;
}

// Ergebnis von readLocalDate() - bewusst globale Werte statt eines neuen
// Objekts je Aufruf.
let TODAY = 0;           // heutiges lokales Datum JJJJMMTT, 0 = Uhr nicht synchron
let MS_TO_MIDNIGHT = 0;  // Millisekunden bis zur naechsten lokalen Mitternacht

// Liest EINMAL den Systemstatus. Die Zeitzonen-Verschiebung ergibt sich aus
// der Differenz zwischen sys.time (lokal, HH:MM) und sys.unixtime (UTC) -
// damit gelten Sommer-/Winterzeit automatisch. Nur bei einem 100-%-Ereignis
// bzw. einmal taeglich beim Morgen-Update aufrufen.
function readLocalDate() {
  TODAY = 0;
  MS_TO_MIDNIGHT = 0;
  let s = Shelly.getComponentStatus("sys");
  if (!s || !isNum(s.unixtime) || s.unixtime < 1600000000 || typeof s.time !== "string") return;
  let c = s.time.indexOf(":");
  if (c < 1) return;
  let localMin = Number(s.time.slice(0, c)) * 60 + Number(s.time.slice(c + 1));
  if (!isNum(localMin)) return;
  let off = localMin - (Math.floor(s.unixtime / 60) % 1440);
  if (off < -720) off += 1440;
  if (off > 840) off -= 1440;
  off = Math.round(off / 15) * 15;
  let local = s.unixtime + off * 60;
  s = null;
  TODAY = daysToDateNum(Math.floor(local / 86400));
  // +5 s Sicherheitsabstand, damit nach Mitternacht sicher der neue Tag gilt
  MS_TO_MIDNIGHT = (86400 - (local % 86400)) * 1000 + 5000;
}

// Wert aus der KVS uebernehmen (Start und config_api). Die KVS ist die
// Wahrheit - auch ein von Hand gesetzter aelterer Wert wird uebernommen.
// Ein fehlender Key (v undefined) aendert nichts.
function adoptLastFull(index, v) {
  let n = Number(v);
  if (!isNum(n) || n < 19700101 || n > 99991231) return;
  LASTFULL[index].day = n;
}

// Nach dem Poll: gesehene 100-%-Ereignisse bearbeiten. Das Datum wird
// hoechstens einmal je Durchlauf gelesen, geschrieben wird hoechstens ein
// Geraet je Durchlauf und nur bei freiem Slot.
function handleFullEvents() {
  let dateRead = false;
  for (let i = 0; i < LASTFULL.length; i++) {
    let lf = LASTFULL[i];
    if (!lf.seen) continue;
    if (busyNow()) return;              // Merker bleibt - naechster Durchlauf
    lf.seen = false;
    let now = Date.now();

    if (!dateRead) { readLocalDate(); dateRead = true; }
    if (!TODAY) {                       // Uhr noch nicht synchron
      lf.nextCheckAt = now + FULL_RETRY_MS;
      continue;
    }
    // Schon gespeichert (auch von Hand gesetzt) -> Ruhe bis Mitternacht.
    // Ein Datum in der ZUKUNFT gilt als ungueltig und wird ueberschrieben.
    if (lf.day === TODAY) {
      lf.nextCheckAt = now + MS_TO_MIDNIGHT;
      continue;
    }
    if (lf.triesDay !== TODAY) { lf.triesDay = TODAY; lf.tries = 0; }
    if (lf.tries >= FULL_MAX_TRIES) {
      lf.nextCheckAt = now + MS_TO_MIDNIGHT;
      print(CONFIG.devices[i].label + ": lastFull - " + FULL_MAX_TRIES + " Schreibversuche erfolglos, neuer Versuch morgen.");
      continue;
    }
    lf.tries++;
    let day = TODAY;
    let rest = MS_TO_MIDNIGHT;
    if (DBG) logDebug(CONFIG.devices[i].label + ": 100 % erkannt - speichere lastFull " + day);
    busyEnter();
    kvsSetOne("zdmc_dev" + i + "_lastFull", day, function (ok) {
      busyLeave();
      if (ok) {
        lf.day = day;
        lf.nextCheckAt = Date.now() + rest;
        print(CONFIG.devices[i].label + ": Vollladung (100 %) am " + day + " gespeichert.");
      } else {
        lf.nextCheckAt = Date.now() + FULL_RETRY_MS;
        print(CONFIG.devices[i].label + ": lastFull konnte nicht gespeichert werden - neuer Versuch fruehestens in 10 min.");
      }
    });
    return;                             // ein Schreibvorgang je Durchlauf
  }
}

// =====================================================
// Manueller Lademodus - Zustandsspiegel & Auto-Stop (Modul API)
//
// "Manuell aktiv" = dischargeAllowed=0, reverse=0, inputLimit>0.
// deviceState spiegelt den zuletzt bekannten Zustand, preManual den
// Zustand, zu dem beim Beenden zurueckgekehrt wird (nur im Speicher).
// =====================================================

let deviceState = [];
for (let dsi = 0; dsi < CONFIG.devices.length; dsi++) {
  let dsd = CONFIG.devices[dsi];
  deviceState[dsi] = {
    dischargeAllowed: dsd.dischargeAllowed !== false,
    reverse: !!dsd.reverse,
    inputLimit: dsd.inputLimit || 0
  };
}
let preManual = [];

// Ab 4.7.0: wer hat dischargeAllowed zuletzt auf 0 gestellt? Nur im RAM,
// nach einem Neustart unbekannt. "dash" Dashboard, "plan" Zeitplan des
// Proxys, "volt" Spannungssperre (unten), "ext" anderer Aufrufer von
// kvs_set_api (z. B. Home Assistant). Manuelles Laden aendert den Grund
// nicht: Beim Beenden gilt wieder der Grund von vorher.
let DABY = [];
let manualTx = [];   // Index -> true, solange ein Schreibvorgang manuelles Laden startet/beendet

// Entladesperre bei Unterschreitung von minVoltWarn: im Poll nur vormerken
// (Spannung), nach dem Poll zdmc_dev{i}_dischargeAllowed = 0 in die KVS
// schreiben. Freigabe NUR von Hand (Dashboard-Schalter).
let lockPending = [];

function handleDischargeLocks() {
  for (let i = 0; i < lockPending.length; i++) {
    if (lockPending[i] === undefined) continue;
    if (busyNow()) return;                   // naechster Durchlauf
    let volt = lockPending[i];
    let lbl = CONFIG.devices[i].label;
    // Laeuft manuelles Laden, ist Entladen schon aus - beim Beenden aber
    // gesperrt bleiben statt den Vorzustand wiederherzustellen.
    if (preManual[i]) { preManual[i].dischargeAllowed = false; DABY[i] = "volt"; }
    if (!deviceState[i].dischargeAllowed) { lockPending[i] = undefined; continue; }
    busyEnter();
    kvsSetOne("zdmc_dev" + i + "_dischargeAllowed", 0, function (ok) {
      busyLeave();
      if (!ok) { print(lbl + ": Entladesperre konnte nicht geschrieben werden - neuer Versuch nach dem naechsten Poll."); return; }
      lockPending[i] = undefined;
      deviceState[i].dischargeAllowed = false;
      DABY[i] = "volt";
      notify("⛔ " + lbl + ": Entladen gesperrt wegen Unterschreitung minVol (" + volt + "V)");
    });
    return;                                  // ein Schreibvorgang je Durchlauf
  }
}

// Pause zwischen einzelnen KVS-Schreibvorgaengen in einem Request - sonst
// treffen mehrere KVS.Set, der Poll UND die Reaktion des Regel-Scripts
// innerhalb weniger hundert Millisekunden zusammen.
let KVS_STEP_PAUSE_MS = 500;

function isManualActive(ds) {
  return !!ds && !ds.dischargeAllowed && !ds.reverse && Number(ds.inputLimit) > 0;
}

function anyManualActive() {
  for (let i = 0; i < deviceState.length; i++) {
    if (isManualActive(deviceState[i])) return true;
  }
  return false;
}

// Zerlegt "zdmc_devN_<feld>" in {index, field}; andere Keys -> null.
function parseDeviceKey(key) {
  if (key.indexOf("zdmc_dev") !== 0) return null;
  let rest = key.slice(8);
  let us = rest.indexOf("_");
  if (us < 0) return null;
  let idx = Number(rest.slice(0, us));
  if (idx !== idx) return null;
  let field = rest.slice(us + 1);
  if (field !== "dischargeAllowed" && field !== "reverse" && field !== "inputLimit") return null;
  return { index: idx, field: field };
}

// Vor dem Schreiben: preManual GENAU beim Uebergang in den manuellen Modus
// sichern bzw. beim Uebergang heraus loeschen - anhand des unveraenderten
// deviceState vor diesem Request (siehe Ausfuehrung in zendash_api v2.7).
function captureManualTransitions(data, keys) {
  let touched = [];
  manualTx = [];
  for (let i = 0; i < keys.length; i++) {
    let pk = parseDeviceKey(keys[i]);
    if (!pk || !deviceState[pk.index]) continue;
    let idx = pk.index;
    if (!touched[idx]) {
      touched[idx] = {
        dischargeAllowed: deviceState[idx].dischargeAllowed,
        reverse: deviceState[idx].reverse,
        inputLimit: deviceState[idx].inputLimit
      };
    }
    let v = data[keys[i]];
    if (pk.field === "dischargeAllowed") touched[idx].dischargeAllowed = (Number(v) !== 0);
    else if (pk.field === "reverse") touched[idx].reverse = (Number(v) !== 0);
    else touched[idx].inputLimit = Number(v);
  }
  for (let idx = 0; idx < touched.length; idx++) {
    if (!touched[idx]) continue;
    let wasActive = isManualActive(deviceState[idx]);
    let willBeActive = isManualActive(touched[idx]);
    if (wasActive !== willBeActive) manualTx[idx] = true;
    if (willBeActive && !wasActive) {
      preManual[idx] = {
        dischargeAllowed: deviceState[idx].dischargeAllowed,
        reverse: deviceState[idx].reverse
      };
      if (DBG) logDebug("Manuelles Laden START dev" + idx + " - Vorzustand gemerkt: dischargeAllowed=" +
        preManual[idx].dischargeAllowed + ", reverse=" + preManual[idx].reverse);
    }
    if (wasActive && !willBeActive) {
      preManual[idx] = null;
      if (DBG) logDebug("Manuelles Laden ENDE dev" + idx);
    }
  }
}

function applyDeviceKeysToState(data, keys, by) {
  for (let i = 0; i < keys.length; i++) {
    let pk = parseDeviceKey(keys[i]);
    if (!pk || !deviceState[pk.index]) continue;
    let v = Number(data[keys[i]]);
    if (pk.field === "dischargeAllowed") {
      deviceState[pk.index].dischargeAllowed = (v !== 0);
      // Frei: kein Grund. Gesperrt: Aufrufer - ausser beim Starten/Beenden
      // des manuellen Ladens, dort bleibt der Grund von vorher.
      if (v !== 0) DABY[pk.index] = undefined;
      else if (!manualTx[pk.index]) DABY[pk.index] = by;
    }
    else if (pk.field === "reverse") deviceState[pk.index].reverse = (v !== 0);
    else deviceState[pk.index].inputLimit = v;
  }
  manualTx = [];
}

// Nach jedem Poll: ist ein manuell ladendes Geraet laut Hub fertig
// (socLimit=1)? Nur wenn gerade nichts anderes schreibt; faellt es aus,
// greift der naechste Poll.
function checkAutoStop() {
  if (busyNow()) {
    if (DBG && anyManualActive()) logDebug("Auto-Stop-Pruefung verschoben (Slot belegt)");
    return;
  }
  for (let i = 0; i < HUBS.length; i++) {
    let hub = HUBS[i];
    if (!hub.online) continue;
    if (!isManualActive(deviceState[i])) continue;
    if (hub.socLimit !== 1) continue;
    // Ab 3.5.5: entkoppelt starten; Slot bis dahin reservieren, damit
    // nichts dazwischenkommt.
    let idx = i;
    busyEnter();
    Timer.set(0, false, function () { busyLeave(); autoStopDevice(idx); });
    return; // ein Geraet je Durchlauf
  }
}

function autoStopFailed(idx, step) {
  let lbl = CONFIG.devices[idx].label;
  print("Auto-Stop fuer " + lbl + " abgebrochen (" + step + "). Bitte Dashboard pruefen.");
  if (N.apiEvents) notify("⚠️ " + lbl + ": Auto-Stop fehlgeschlagen (" + step + ") - bitte Dashboard pruefen");
  busyLeave();
}

// Gleiche Reihenfolge und Pausen wie stopManual() im Dashboard: erst
// inputLimit=0, dann die beiden Schalter.
function autoStopDevice(idx) {
  let restore = preManual[idx] || { dischargeAllowed: true, reverse: true };
  let lbl = CONFIG.devices[idx].label;
  print("Auto-Stop: " + lbl + " meldet socLimit=1 - beende manuelles Laden.");

  busyEnter();
  kvsSetOne("zdmc_dev" + idx + "_inputLimit", 0, function (ok1) {
    if (!ok1) { autoStopFailed(idx, "inputLimit"); return; }
    deviceState[idx].inputLimit = 0;

    Timer.set(KVS_STEP_PAUSE_MS, false, function () {
      kvsSetOne("zdmc_dev" + idx + "_dischargeAllowed", restore.dischargeAllowed ? 1 : 0, function (ok2) {
        if (!ok2) { autoStopFailed(idx, "dischargeAllowed"); return; }
        deviceState[idx].dischargeAllowed = !!restore.dischargeAllowed;
        if (restore.dischargeAllowed) DABY[idx] = undefined;   // gesperrt: Grund von vorher bleibt

        Timer.set(KVS_STEP_PAUSE_MS, false, function () {
          kvsSetOne("zdmc_dev" + idx + "_reverse", restore.reverse ? 1 : 0, function (ok3) {
            if (!ok3) { autoStopFailed(idx, "reverse"); return; }
            deviceState[idx].reverse = !!restore.reverse;
            preManual[idx] = null;
            print("Auto-Stop: " + lbl + " zurueck in der Regelung.");
            if (N.apiEvents) notify("✅ " + lbl + ": manuelles Laden beendet (voll), zurueck in der Regelung");
            busyLeave();
          });
        });
      });
    });
  });
}

// Beim Start den ECHTEN KVS-Zustand einlesen - wichtig, falls das Script
// waehrend eines laufenden manuellen Ladevorgangs neu startet.
function initDeviceState(done) {
  busyEnter();
  kvsGetAll(function (store) {
    for (let i = 0; i < CONFIG.devices.length; i++) {
      let d = CONFIG.devices[i];
      let da = kvsValue(store, "zdmc_dev" + i + "_dischargeAllowed");
      let rv = kvsValue(store, "zdmc_dev" + i + "_reverse");
      let il = kvsValue(store, "zdmc_dev" + i + "_inputLimit");
      deviceState[i] = {
        dischargeAllowed: (da !== undefined) ? (Number(da) !== 0) : (d.dischargeAllowed !== false),
        reverse: (rv !== undefined) ? (Number(rv) !== 0) : !!d.reverse,
        inputLimit: (il !== undefined) ? Number(il) : (d.inputLimit || 0)
      };
      let lfv = kvsValue(store, "zdmc_dev" + i + "_lastFull");
      if (lfv !== undefined) adoptLastFull(i, lfv);
    }
    if (store === null) print("KVS beim Start nicht lesbar - Vorgaben aus CONFIG verwendet.");
    if (DBG) {
      for (let j = 0; j < deviceState.length; j++) {
        logDebug("Start dev" + j + ": dischargeAllowed=" + deviceState[j].dischargeAllowed + ", reverse=" +
          deviceState[j].reverse + ", inputLimit=" + deviceState[j].inputLimit + ", lastFull=" + LASTFULL[j].day +
          (isManualActive(deviceState[j]) ? " [MANUELL]" : ""));
      }
    }
    store = null;
    busyLeave();
    done();
  });
}

// =====================================================
// Query-String (Modul API)
// =====================================================

// mJS kennt kein decodeURIComponent() - einfache Prozent-Dekodierung.
function percentDecode(s) {
  let out = "";
  let i = 0;
  let n = s.length;
  while (i < n) {
    let c = s.charAt(i);
    if (c === "%" && i + 2 < n) {
      out += String.fromCharCode(parseInt(s.charAt(i + 1) + s.charAt(i + 2), 16));
      i += 3;
    } else if (c === "+") {
      out += " ";
      i += 1;
    } else {
      out += c;
      i += 1;
    }
  }
  return out;
}

// req.query ist auf Shelly ein ROHER Query-String.
function getQueryParam(query, name) {
  if (!query) return undefined;
  let pairs = query.split("&");
  for (let i = 0; i < pairs.length; i++) {
    let eq = pairs[i].indexOf("=");
    if (eq < 0) continue;
    if (percentDecode(pairs[i].slice(0, eq)) === name) return percentDecode(pairs[i].slice(eq + 1));
  }
  return undefined;
}

// =====================================================
// Netzmessung (Modul API)
// =====================================================

function readFieldPath(data, field) {
  if (typeof field === "string") return data[field];
  let current = data;
  for (let i = 0; i < field.length; i++) {
    if (current === undefined || current === null) return undefined;
    current = current[field[i]];
  }
  return current;
}

function updateGridPowerStatus(callback) {
  let A = CONFIG.api;

  if (A.gridSource === "local") {
    let em = Shelly.getComponentStatus("em:" + A.gridSourceEmId);
    if (!em) { callback(0, false); return; }
    let power = em.total_act_power;
    if (power === undefined) power = (em.a_act_power || 0) + (em.b_act_power || 0) + (em.c_act_power || 0);
    callback(Math.round(power), true);
    return;
  }

  if (A.gridSource === "remote") {
    Shelly.call("HTTP.GET", {
      url: "http://" + A.gridSourceIp + "/rpc/EM.GetStatus?id=" + A.gridSourceEmId,
      timeout: CONFIG.httpTimeout
    }, function (res, error_code) {
      if (error_code !== 0 || !res || res.code !== 200) { callback(0, false); return; }
      let power = jsonNum(res.body, "total_act_power");
      res = null;
      if (power === null) { callback(0, false); return; }
      callback(Math.round(power), true);
    });
    return;
  }

  if (A.gridSource === "http_json") {
    Shelly.call("HTTP.GET", { url: A.gridSourceUrl, timeout: CONFIG.httpTimeout }, function (res, error_code) {
      if (error_code !== 0 || !res || res.code !== 200) { callback(0, false); return; }
      let data;
      try { data = JSON.parse(res.body); } catch (e) { callback(0, false); return; }
      res = null;
      let value = readFieldPath(data, A.gridSourceField);
      data = null;
      if (value === undefined) { callback(0, false); return; }
      callback(Math.round(A.gridSourceInvert ? (value * -1) : value), true);
    });
    return;
  }

  callback(0, false);
}

// =====================================================
// Snapshot je Hub
//
// HUBS[i]  - genau die Felder, die status_api ausliefert (Dashboard-
//            Schnittstelle unveraendert). minVol als Rohwert (331 = 3,31 V).
//            home/gridIn/packIn/packOut: Leistungen in W aus dem Report
//            (outputHomePower, gridInputPower, packInputPower,
//            outputPackPower), null = Feld fehlt.
//            socSet: am Geraet eingestellte obere Ladegrenze in % (Report
//            socSet / 10), null = Feld fehlt. Das Regel-Script setzt sie nur
//            beim Start auf maxSoc - eine spaetere Aenderung von aussen
//            (App, Home Assistant ...) wird erst hierueber sichtbar.
//            minSocHw: am Geraet eingestellte untere Entladegrenze in %
//            (Report minSoc / 10), null = Feld fehlt. Das Regel-Script
//            uebernimmt jede Aenderung von zdmc_devN_minSoc aus der KVS auf
//            die Hardware - das Dashboard vergleicht beide Werte und meldet
//            eine anhaltende Abweichung (seit 3.5.4).
//            temp: Geraetetemperatur in ganzen Grad C (Report hyperTmp,
//            Zehntel-Kelvin: (hyperTmp - 2731) / 10, gerundet), null = Feld
//            fehlt. offGrid: Leistung am Offgrid-Ausgang in W (Report
//            gridOffPower), null = Geraet hat keinen Offgrid-Ausgang
//            (seit 3.5.9).
//            gridOffModeHw: am Geraet eingestellter Offgrid-Modus (Report
//            gridOffMode: 0 EIN, 1 Oeko, 2 AUS), null = Feld fehlt. Das
//            Regel-Script schreibt nur Aenderungen von zdmc_devN_gridOffMode -
//            eine Aenderung in der App wird erst hierueber sichtbar (seit 4.1.0).
//            heatState: Report heatState der Geraeteebene, null = Feld fehlt
//            (seit 4.2.0).
//            packTempLow: kleinster maxTemp-Wert der Packs in ganzen C, null =
//            kein Wert. Packs melden nur ihren waermsten Wert, die kaelteste
//            Zelle kann also darunter liegen (seit 4.3.0).
//            isError: Report is_error der Geraeteebene (1 = Fehlerzustand),
//            null = Feld fehlt (seit 4.8.0).
//            packs: je Akkupack [maxTemp in ganzen C, minVol roh], Reihenfolge
//            wie packData, z. B. [[12,331],[11,330]]. Kompakt ohne Schluessel
//            (spart Bytes in status_api), keine Seriennummern. Fehlender
//            Wert = null, minVol 0 = Pack schlaeft. null = keine packData
//            (seit 4.9.0).
// WSTATE[i]- Zusatzfelder und Merker des Watchdogs.
// Beide werden einmal angelegt und danach nur ueberschrieben - kein neues
// Objekt je Poll.
// =====================================================

let HUBS = [];
let WSTATE = [];
for (let hi = 0; hi < CONFIG.devices.length; hi++) {
  HUBS[hi] = {
    id: hi, soc: null, power: 0, acMode: null, socLimit: null,
    gridReverse: null, pv: null, minVol: null, online: false,
    home: null, gridIn: null, packIn: null, packOut: null, socSet: null,
    minSocHw: null, temp: null, offGrid: null, gridOffModeHw: null,
    heatState: null, packTempLow: null, isError: null, packs: null
  };
  WSTATE[hi] = {
    hyperTemp: null,
    ts: 0,               // letzter erfolgreicher Poll
    failSince: 0,        // Beginn des aktuellen Ausfalls (0 = keiner)
    failReason: "",
    offlineMsgSent: false,
    akkuVollMsgSent: false,
    hyperTempMsgSent: false,
    heatMsgSent: false,
    heatOffSince: 0,
    notFullMsgSent: false,
    // Nur Packs mit offenem Unterspannungs-Alarm (Seriennummer -> true).
    // Gesunde Packs stehen NICHT darin - spart RAM bei vielen Packs.
    lowVoltMsgSent: {},
    lowVoltCount: 0      // Anzahl Eintraege in lowVoltMsgSent
  };
}

let LATEST_STATUS = {
  grid: { power: 0, online: false },
  hubs: HUBS
};
let STATUS_BODY = JSON.stringify(LATEST_STATUS);

function setHubOffline(index) {
  let h = HUBS[index];
  h.soc = null; h.power = 0; h.acMode = null; h.socLimit = null;
  h.gridReverse = null; h.pv = null; h.minVol = null; h.online = false;
  h.home = null; h.gridIn = null; h.packIn = null; h.packOut = null;
  h.socSet = null; h.minSocHw = null; h.temp = null; h.offGrid = null;
  h.gridOffModeHw = null; h.heatState = null; h.packTempLow = null;
  h.isError = null; h.packs = null;
}

// Laeuft ueber alle Packs in packData (Array aus FLACHEN Objekten), jede
// Suche auf das jeweilige Pack-Objekt begrenzt - Feldreihenfolge egal.
// Setzt minVol (kleinste Zellspannung > 0, schlafende Packs zaehlen nicht)
// und prueft - falls ueberwacht - die Unterspannung je Pack.
// logPacks: bei debug=true nur im Watchdog-Poll - liefert eine kompakte
// Zeile "sn:soc%/volt" je Pack zurueck, sonst "".
function scanPacks(index, body, checkVolt, logPacks) {
  let hub = HUBS[index];
  let ws = WSTATE[index];
  let lbl = CONFIG.devices[index].label;

  hub.minVol = null;
  hub.packTempLow = null;
  hub.packs = null;

  let p = jsonValuePos(body, "packData", 0, -1);
  if (p < 0 || body.charAt(p) !== "[") return logPacks ? "keine packData" : "";
  let arrEnd = body.indexOf("]", p);
  if (arrEnd < 0) return logPacks ? "packData unvollstaendig" : "";
  let packLog = "";
  let packs = [];      // je Pack [maxTemp C, minVol roh] fuer status_api

  let pos = p + 1;
  let count = 0;
  while (true) {
    let objStart = body.indexOf("{", pos);
    if (objStart < 0 || objStart > arrEnd) break;
    let objEnd = body.indexOf("}", objStart);
    if (objEnd < 0 || objEnd > arrEnd) break;
    count++;

    let raw = jsonNum(body, "minVol", objStart, objEnd);
    if (logPacks) {
      let lsn = jsonStr(body, "sn", objStart, objEnd);
      let lsoc = jsonNum(body, "socLevel", objStart, objEnd);
      packLog += (count > 1 ? ", " : "") + (lsn !== null ? lsn : "#" + count) + ":" +
        (lsoc !== null ? lsoc + "%" : "?%") + "/" +
        (raw === null ? "?V" : raw > 0 ? (raw / 100).toFixed(2) + "V" : "0V (schlaeft)");
    }
    if (raw !== null && raw > 0) {
      if (checkVolt) {
        let volt = raw / 100;
        if (volt < W.minVoltWarn) {
          // Seriennummer nur im Alarmfall lesen
          let sn = jsonStr(body, "sn", objStart, objEnd);
          if (sn === null) sn = "#" + count;
          if (!ws.lowVoltMsgSent[sn]) {
            ws.lowVoltMsgSent[sn] = true;
            ws.lowVoltCount++;
            notify("⚠️ " + lbl + " Zelle " + sn + " nur " + volt + "V");
            // zusaetzlich Entladen sperren - geschrieben wird erst nach dem Poll
            lockPending[index] = volt;
          }
        } else if (volt > W.minVoltReset && ws.lowVoltCount > 0) {
          // Nur wenn ueberhaupt ein Alarm offen ist: Eintrag entfernen.
          let sn = jsonStr(body, "sn", objStart, objEnd);
          if (sn === null) sn = "#" + count;
          if (ws.lowVoltMsgSent[sn]) {
            ws.lowVoltCount--;
            // Letzter Alarm weg -> Objekt neu anlegen (gibt sicher alles
            // frei, auch falls "delete" in der Firmware nichts freigibt)
            if (ws.lowVoltCount <= 0) { ws.lowVoltCount = 0; ws.lowVoltMsgSent = {}; }
            else delete ws.lowVoltMsgSent[sn];
          }
        }
      }

      if (hub.minVol === null || raw < hub.minVol) hub.minVol = raw;
    }
    // Kuehlstes Pack: kleinster maxTemp-Wert, 0 zaehlt wie bei minVol nicht
    let mt = jsonNum(body, "maxTemp", objStart, objEnd);
    if (mt !== null && mt > 0) {
      mt = Math.round((mt - 2731) / 10);
      if (hub.packTempLow === null || mt < hub.packTempLow) hub.packTempLow = mt;
    } else {
      mt = null;
    }
    packs.push([mt, raw]);
    pos = objEnd + 1;
  }
  if (count > 0) hub.packs = packs;
  return packLog;
}

// Wertet einen Report aus. true = ok, false = nicht auswertbar.
function extractHub(index, body, watchNow, logPacks) {
  if (!endsWithBrace(body)) return false;
  let soc = jsonNum(body, "electricLevel");
  if (soc === null) return false;

  let hub = HUBS[index];
  let acMode = jsonNum(body, "acMode");
  let power = 0;
  if (acMode === 2) power = jsonNum(body, "outputHomePower") || 0;
  else if (acMode === 1) power = (jsonNum(body, "gridInputPower") || 0) * -1;

  hub.soc = soc;
  hub.power = Math.round(power);
  hub.acMode = acMode;
  hub.socLimit = jsonNum(body, "socLimit");
  hub.gridReverse = jsonNum(body, "gridReverse");
  hub.pv = jsonNum(body, "solarInputPower");
  hub.home = jsonNum(body, "outputHomePower");
  hub.gridIn = jsonNum(body, "gridInputPower");
  hub.packIn = jsonNum(body, "packInputPower");
  hub.packOut = jsonNum(body, "outputPackPower");
  let ss = jsonNum(body, "socSet");
  hub.socSet = (ss !== null) ? ss / 10 : null;
  let ms = jsonNum(body, "minSoc");
  hub.minSocHw = (ms !== null) ? ms / 10 : null;
  hub.online = true;
  // Letzte Vollladung: nur Merker setzen, alles Weitere nach dem Poll
  if (soc === FULL_SOC && Date.now() >= LASTFULL[index].nextCheckAt) LASTFULL[index].seen = true;

  let ht = jsonNum(body, "hyperTmp");
  WSTATE[index].hyperTemp = (ht !== null) ? (ht - 2731) / 10 : null;
  hub.temp = (ht !== null) ? Math.round((ht - 2731) / 10) : null;
  hub.offGrid = jsonNum(body, "gridOffPower");
  hub.gridOffModeHw = jsonNum(body, "gridOffMode");
  // heatState steht auch je Pack: nur vor packData suchen
  let pdPos = body.indexOf('"packData"');
  hub.heatState = jsonNum(body, "heatState", 0, pdPos);
  hub.isError = jsonNum(body, "is_error", 0, pdPos);

  let packLog = scanPacks(index, body, watchNow, logPacks);
  if (logPacks) {
    logDebug(CONFIG.devices[index].label + ": SoC " + soc + "%, " +
      (ht !== null ? ((ht - 2731) / 10).toFixed(1) + "C" : "?C") + " | Packs: " + (packLog || "keine"));
  }
  return true;
}

function pollHub(index, watchNow, logPacks, callback) {
  let cfg = CONFIG.devices[index];
  Shelly.call("HTTP.GET", {
    url: "http://" + cfg.ip + "/properties/report",
    timeout: CONFIG.httpTimeout
  }, function (res, error_code, error_msg) {
    if (error_code !== 0 || !res || res.code !== 200) {
      if (DBG) logDebug("HTTP-Fehler bei " + cfg.label + ": Code=" + error_code + " HTTP=" + (res ? res.code : "null") + " " + error_msg);
      res = null;
      setHubOffline(index);
      callback(index, "nicht erreichbar");
      return;
    }
    let body = res.body;
    res = null;
    if (DBG) memLog("Poll " + cfg.label + " Body " + (body ? body.length : 0) + " B");
    let ok = false;
    try { ok = !!body && extractHub(index, body, watchNow, logPacks); } catch (e) { ok = false; }
    if (DBG) memLog("nach extract " + cfg.label);
    body = null;
    if (!ok) {
      setHubOffline(index);
      callback(index, "Report unlesbar");
      return;
    }
    WSTATE[index].ts = Date.now();
    callback(index, "");
  });
}

// =====================================================
// Watchdog-Auswertung
// =====================================================

// heatState kann pendeln: Erneute Meldung erst, wenn die Heizung so lange
// durchgehend aus war.
let HEAT_RESET_MS = 30 * 60000;

function watchdogCheckHub(index, failReason) {
  let cfg = CONFIG.devices[index];
  let ws = WSTATE[index];
  let hub = HUBS[index];
  let now = Date.now();

  if (failReason !== "") {
    if (ws.failSince === 0) ws.failSince = now;
    ws.failReason = failReason;
    ws.heatOffSince = 0;   // Ausfall zaehlt nicht als "aus"
    let mins = Math.floor((now - ws.failSince) / 60000);
    if (DBG) logDebug("Watchdog: " + cfg.label + " " + failReason + " seit " + mins + " min");
    if (!ws.offlineMsgSent && (now - ws.failSince) >= W.offlineAlarmMin * 60000) {
      ws.offlineMsgSent = true;
      notify("❌ " + cfg.label + ": " + failReason + " seit " + mins + " min");
    }
    return;
  }

  if (ws.failSince !== 0) {
    if (ws.offlineMsgSent) notify("✅ " + cfg.label + ": wieder erreichbar");
    ws.failSince = 0;
    ws.failReason = "";
    ws.offlineMsgSent = false;
  }

  if (hub.soc >= W.vollSchwelle && !ws.akkuVollMsgSent) {
    ws.akkuVollMsgSent = true;
    notify("🔋 " + cfg.label + " voll (" + hub.soc + "%)");
  } else if (hub.soc < W.entladeReset) {
    ws.akkuVollMsgSent = false;
  }

  if (isNum(ws.hyperTemp)) {
    if (ws.hyperTemp > W.tempWarn) {
      if (!ws.hyperTempMsgSent) {
        ws.hyperTempMsgSent = true;
        notify("🔥 " + cfg.label + " Temp hoch: " + ws.hyperTemp.toFixed(1) + "C");
      }
    } else if (ws.hyperTemp < W.tempReset) {
      ws.hyperTempMsgSent = false;
    }
  }

  if (hub.heatState === 1) {
    if (!ws.heatMsgSent) {
      ws.heatMsgSent = true;
      notify("♨️ " + cfg.label + ": Heizung an");
    }
    ws.heatOffSince = 0;
  } else if (hub.heatState === 0 && ws.heatMsgSent) {
    if (ws.heatOffSince === 0) ws.heatOffSince = now;
    else if (now - ws.heatOffSince >= HEAT_RESET_MS) {
      ws.heatMsgSent = false;
      ws.heatOffSince = 0;
    }
  } else {
    ws.heatOffSince = 0;   // kein Wert zaehlt nicht als "aus"
  }
}

// Einmal taeglich (Morgen-Update): Meldung, wenn die letzte echte
// Vollladung NOT_FULL_DAYS oder mehr Tage zurueckliegt - je Geraet nur
// einmal, Reset nach der naechsten Vollladung. Ohne gespeichertes Datum
// (noch nie erfasst) keine Meldung. Der Merker lebt nur im Speicher - nach
// einem Script-Neustart kommt die Meldung ggf. noch einmal.
function checkNotFullAll() {
  readLocalDate();
  if (!TODAY) return;
  let todayDays = dateNumToDays(TODAY);
  for (let i = 0; i < CONFIG.devices.length; i++) {
    if (!CONFIG.devices[i].watch) continue;
    let lf = LASTFULL[i].day;
    if (!lf) continue;
    let ws = WSTATE[i];
    let age = todayDays - dateNumToDays(lf);
    // age < 0: Datum in der Zukunft - ungueltig, keine Meldung
    if (age >= NOT_FULL_DAYS) {
      if (!ws.notFullMsgSent) {
        ws.notFullMsgSent = true;
        notify("⚠️ " + CONFIG.devices[i].label + " seit " + age + " Tagen nicht voll");
      }
    } else {
      ws.notFullMsgSent = false;
    }
  }
}

// Werte fuer Digest/Log. Aelter als zwei Watchdog-Intervalle = "n/a".
function deviceValues(index) {
  let hub = HUBS[index];
  let ws = WSTATE[index];
  let fresh = hub.online && ws.ts > 0 && (Date.now() - ws.ts) < 2 * W.intervalSec * 1000;
  if (!fresh) return "n/a";
  // Hub und Pack einheitlich in ganzen Grad (Report liefert ohnehin ganze Grad)
  let tempStr = (hub.temp !== null) ? (hub.temp + "C") : "n/a";
  let packStr = (hub.packTempLow !== null) ? (hub.packTempLow + "C") : "n/a";
  let volStr = (hub.minVol !== null) ? ((hub.minVol / 100).toFixed(2) + "V") : "n/a";
  return hub.soc + "%, Hub " + tempStr + ", Pack " + packStr + ", " + volStr;
}

function sendDigest(headerText) {
  let text = headerText;
  for (let i = 0; i < CONFIG.devices.length; i++) {
    let cfg = CONFIG.devices[i];
    if (!cfg.watch) continue;
    let lbl = cfg.label ? cfg.label.substr(0, 12) : "??????";
    text += "\n" + lbl + ": " + deviceValues(i);
  }
  notify(text);
}

// Wird per Schedule (Script.Eval) aufgerufen.
function sendAstroStatus(type) {
  if (DBG) logDebug("Astro-Event: " + type);
  sendDigest(type === "sunset" ? "🌇 Abend-Update:" : "🌅 Morgen-Update:");
  if (type !== "sunset") {
    try { checkNotFullAll(); } catch (e) { print("lastFull-Pruefung: " + e); }
  }
  notifyPump();
}

// Nur die Schedules loeschen, die dieses Script selbst angelegt hat
// (Script.Eval mit der eigenen Script-ID) - fremde bleiben unberuehrt.
function isOwnSchedule(job, scriptId) {
  if (!job || !job.calls) return false;
  for (let k = 0; k < job.calls.length; k++) {
    let c = job.calls[k];
    if (c && c.method && c.method.toLowerCase() === "script.eval" &&
        c.params && c.params.id === scriptId) return true;
  }
  return false;
}

function setupAstroSchedules(done) {
  let scriptId = Shelly.getCurrentScriptId();
  // Ab 4.6.3 im Format der Shelly-App: "@sunrise+0h05m * * SUN,...,SAT".
  // Die Kurzform "@sunrise+5" lehnen neuere Firmwares ab, und die App kann
  // den Zeitplan damit nicht laden. Offset in Minuten, auch negativ.
  let astro = function (base, off) {
    let r = Math.round(off) || 0;          // fehlt der Wert: 0
    let a = Math.abs(r);
    let m = a % 60;
    return base + (r < 0 ? "-" : "+") + Math.floor(a / 60) + "h" + (m < 10 ? "0" : "") + m +
      "m * * SUN,MON,TUE,WED,THU,FRI,SAT";
  };
  let specs = [
    [astro("@sunrise", W.sunriseOffset), "sunrise"],
    [astro("@sunset", W.sunsetOffset), "sunset"]
  ];

  let createNext = function (n) {
    if (n >= specs.length) { done(); return; }
    let spec = specs[n][0];
    Shelly.call("Schedule.Create", {
      "enable": true,
      "timespec": spec,
      "calls": [{ "method": "Script.Eval", "params": { "id": scriptId, "code": "sendAstroStatus('" + specs[n][1] + "')" } }]
    }, function (res, err, msg) {
      if (err !== 0) print("Fehler Schedule (" + spec + "): " + msg);
      else if (DBG) logDebug("Schedule angelegt: " + spec);
      createNext(n + 1);
    });
  };

  let deleteNext = function (ids, n) {
    if (n >= ids.length) { createNext(0); return; }
    Shelly.call("Schedule.Delete", { id: ids[n] }, function (res, err, msg) {
      if (err !== 0) print("Fehler beim Loeschen von Schedule " + ids[n] + ": " + msg);
      deleteNext(ids, n + 1);
    });
  };

  Shelly.call("Schedule.List", null, function (res, err, msg) {
    if (err !== 0 || !res || !res.jobs) {
      // Lieber doppelte Schedules riskieren als fremde loeschen.
      print("Schedule.List fehlgeschlagen (" + msg + ") - lege Schedules ohne Aufraeumen an.");
      createNext(0);
      return;
    }
    let ids = [];
    for (let i = 0; i < res.jobs.length; i++) {
      if (isOwnSchedule(res.jobs[i], scriptId)) ids[ids.length] = res.jobs[i].id;
    }
    res = null;
    deleteNext(ids, 0);
  });
}

// =====================================================
// Scheduler - EIN Takt fuer beide Module
//
// fast: Dashboard offen oder manuelles Laden -> Netz + alle Hubs (8 s)
// due : Watchdog-Intervall abgelaufen      -> ueberwachte Hubs
// Keins von beiden: Leerlauf, keine Abfrage.
// =====================================================

let lastRequestAt = 0;
let IDLE_MS = 15000;
// Ab 3.5.11: status_api?bg=wake (Cloud-Upload des Proxys ohne offenes
// Dashboard) loest genau EINEN Poll aus, statt den schnellen Takt fuer
// 15 s zu starten. Wird erst beim tatsaechlichen Start des Polls
// zurueckgesetzt - ist der Slot belegt, holt der naechste Tick ihn nach.
let oneShot = false;
let lastWatchPoll = 0;
let lastFast = false;

function pollHubsSeq(index, fast, due, callback) {
  if (index >= CONFIG.devices.length) {
    // Ab 3.5.5: Nachbearbeitung (Auto-Stop, lastFull, Entladesperre) auf
    // frischem Stack starten statt noch im HTTP-Callback des letzten Hubs -
    // sonst "Too much recursion" beim Auto-Stop.
    Timer.set(0, false, callback);
    return;
  }
  let watch = WD_ON && CONFIG.devices[index].watch;
  if (!fast && !(due && watch)) {
    pollHubsSeq(index + 1, fast, due, callback);
    return;
  }
  // Pack-Details nur im Watchdog-Poll ins Log - im 8-s-Takt waere das zu viel
  pollHub(index, watch, DBG && due && watch, function (idx, failReason) {
    if (watch) {
      try { watchdogCheckHub(idx, failReason); } catch (e) { print("Watchdog-Fehler bei " + CONFIG.devices[idx].label + ": " + e); }
    }
    pollHubsSeq(index + 1, fast, due, callback);
  });
}

function tick() {
  let now = Date.now();
  let fast = API_ON && ((now - lastRequestAt) <= IDLE_MS || oneShot || anyManualActive());
  // 1 s Toleranz: der Takt trifft das Intervall sonst je nach Timer-Jitter
  // erst einen Tick spaeter.
  let due = WD_ON && WATCH_COUNT > 0 && (now - lastWatchPoll) >= W.intervalSec * 1000 - 1000;

  if (DBG && fast !== lastFast) {
    logDebug(fast ? ("Schneller Takt AN (" + (anyManualActive() ? "manuelles Laden" : (oneShot ? "Einmal-Poll Cloud-Upload" : "Dashboard aktiv")) + ")") : "Schneller Takt AUS - Leerlauf");
  }
  lastFast = fast;

  if (!fast && !due) { notifyPump(); return; }
  if (bgRunning || busyNow()) return;

  bgRunning = true;
  busyEnter();
  if (fast) oneShot = false;
  // Beginn statt Ende des Durchlaufs merken - sonst wandert das Intervall
  // um die Dauer jedes Polls nach hinten.
  if (due) lastWatchPoll = now;

  let afterHubs = function () {
    if (fast) {
      try { STATUS_BODY = JSON.stringify(LATEST_STATUS); } catch (e) { print("status_api: " + e); }
    }
    bgRunning = false;
    busyLeave();
    // Erst NACH busyLeave(): busyNow() soll hier echte fremde
    // Nebenlaeufigkeit zeigen, nicht den eigenen, gerade beendeten Poll.
    if (fast) {
      try { checkAutoStop(); } catch (e) { print("Auto-Stop-Fehler: " + e); }
    }
    // Nach dem Auto-Stop: belegt der gerade den Slot, wartet lastFull auf
    // den naechsten Durchlauf.
    try { handleFullEvents(); } catch (e) { print("lastFull-Fehler: " + e); }
    try { handleDischargeLocks(); } catch (e) { print("Entladesperre-Fehler: " + e); }
    notifyPump();
    if (DBG) memLog("Pollende" + (fast ? " (schnell)" : " (Watchdog)"));
  };

  if (fast) {
    updateGridPowerStatus(function (power, online) {
      LATEST_STATUS.grid.power = power;
      LATEST_STATUS.grid.online = online;
      pollHubsSeq(0, fast, due, afterHubs);
    });
  } else {
    pollHubsSeq(0, fast, due, afterHubs);
  }
}

// =====================================================
// Endpunkte (Modul API)
// =====================================================

function buildDeviceDefaults() {
  let arr = [];
  for (let i = 0; i < CONFIG.devices.length; i++) {
    let d = CONFIG.devices[i];
    arr[i] = {
      id: i, ip: d.ip, label: d.label,
      minSoc: d.minSoc, maxSoc: d.maxSoc,
      maxOutput: d.maxOutput, maxInputPower: d.maxInputPower,
      inputLimit: d.inputLimit,
      dischargeAllowed: d.dischargeAllowed !== false,
      reverse: !!d.reverse,
      watch: !!d.watch
    };
  }
  return arr;
}

// Private-Network-Access-Preflight von Chrome & Co. beantworten.
function handlePreflight(req, res) {
  if (req.method !== "OPTIONS") return false;
  res.code = 200;
  res.headers = [
    ["Access-Control-Allow-Origin", "*"],
    ["Access-Control-Allow-Private-Network", "true"],
    ["Access-Control-Allow-Methods", "GET, OPTIONS"],
    ["Access-Control-Allow-Headers", "*"]
  ];
  res.body = "";
  res.send();
  return true;
}

function sendJson(res, code, body) {
  res.code = code;
  res.headers = [["Content-Type", "application/json"], ["Access-Control-Allow-Origin", "*"]];
  res.body = body;
  res.send();
}

// Sammelabfrage: mehrere offene Dashboards erzeugen genau ein KVS.GetMany.
let CONFIG_WAIT_MS = 200;
let CONFIG_WAIT_MAX = 10;
let configPending = false;
let configWaiters = [];

function answerConfigWaiters(code, body) {
  for (let i = 0; i < configWaiters.length; i++) sendJson(configWaiters[i], code, body);
  configWaiters = [];
}

// Fehler in config_api: Slot freigeben, Sammelabfrage beenden und ALLEN
// Wartenden antworten - sonst bliebe configPending dauerhaft gesetzt und
// kein Dashboard bekaeme mehr eine Konfiguration.
function configFail(res, where, e) {
  print("config_api (" + where + "): " + e);
  busyLeave();
  configPending = false;
  let err = JSON.stringify({ success: false, error: "internal" });
  try { sendJson(res, 500, err); } catch (e2) { }
  answerConfigWaiters(500, err);
}

// Ablauf in zwei Schritten (ab 3.5.8):
//   1. Im KVS-Callback NUR die Zahlen auslesen (kv[]). Die Firmware haelt
//      die KVS-Antwort fest, bis dieser Callback zurueckkehrt.
//   2. Per Timer.set(0) aus dem Callback heraus - die KVS-Antwort ist jetzt
//      frei - und erst dann devices bauen, stringify, senden.
// Der Ueberlappungsschutz bleibt ueber BEIDE Schritte belegt: dazwischen
// kann weder geschrieben (kvs_set_api wartet) noch gepollt werden.
// kv: [setpoint, dischargeFixed, dischargeResetMargin, je Geraet da, rv, minSoc, il, gom]; null = fehlt
function serveConfig(res, attempt) {
  if (attempt === 0) {
    if (configPending) { configWaiters[configWaiters.length] = res; return; }
    configPending = true;
  }
  if (busyNow() && attempt < CONFIG_WAIT_MAX) {
    Timer.set(CONFIG_WAIT_MS, false, function () { serveConfig(res, attempt + 1); });
    return;
  }
  if (DBG) logDebug("config_api: lese KVS" + (attempt > 0 ? " (nach " + (attempt * CONFIG_WAIT_MS) + " ms Wartezeit" +
    (busyNow() ? ", Slot weiter belegt - trotzdem" : "") + ")" : ""));

  busyEnter();
  kvsGetAll(function (store) {
    let kv = null;
    let kvsOk = (store !== null);
    try {
      if (DBG) memLog("config_api KVS " + (typeof store === "string" ? store.length + " B" : (store ? "lokal" : "null")));
      kv = [kvsNumOrNull(store, "zdmc_setpoint"), kvsNumOrNull(store, "zdmc_dischargeFixed"),
        kvsNumOrNull(store, "zdmc_dischargeResetMargin")];
      for (let i = 0; i < CONFIG.devices.length; i++) {
        let pre = "zdmc_dev" + i + "_";
        kv[kv.length] = kvsNumOrNull(store, pre + "dischargeAllowed");
        kv[kv.length] = kvsNumOrNull(store, pre + "reverse");
        kv[kv.length] = kvsNumOrNull(store, pre + "minSoc");
        kv[kv.length] = kvsNumOrNull(store, pre + "inputLimit");
        kv[kv.length] = kvsNumOrNull(store, pre + "gridOffMode");
        let lfv = kvsValue(store, pre + "lastFull");
        if (lfv !== undefined) adoptLastFull(i, lfv);
      }
      if (DBG) memLog("config_api nach Auswertung");
    } catch (e) {
      configFail(res, "Auswertung", e);
      return;
    }
    store = null;
    // Schritt 2 erst nach Ende dieses Callbacks
    Timer.set(0, false, function () {
      try { configRespond(res, kv, kvsOk); } catch (e) { configFail(res, "Antwort", e); }
    });
  });
}

// Zahl aus der KVS oder null, wenn der Key fehlt.
function kvsNumOrNull(store, key) {
  let v = kvsValue(store, key);
  return (v === undefined) ? null : Number(v);
}

function configRespond(res, kv, kvsOk) {
  if (DBG) memLog("config_api Callback verlassen");
  let devices = buildDeviceDefaults();
  for (let i = 0; i < devices.length; i++) {
    let k = 3 + i * 5;
    if (kv[k] !== null) devices[i].dischargeAllowed = (kv[k] !== 0);
    // Grund der Sperre (ab 4.7.0). Sperrt die KVS, obwohl zendash "frei"
    // kennt, hat jemand an der API vorbei geschrieben -> "ext".
    if (kv[k] === 0) devices[i].daBy = deviceState[i].dischargeAllowed ? "ext" : (DABY[i] || null);
    if (kv[k + 1] !== null) devices[i].reverse = (kv[k + 1] !== 0);
    // KVS-Reserve auf den Bereich begrenzen, den das Regel-Script annimmt
    if (kv[k + 2] !== null) {
      devices[i].minSoc = Math.max(10, Math.min(devices[i].maxSoc - SOC_GAP, kv[k + 2]));
    }
    if (kv[k + 3] !== null) devices[i].inputLimit = kv[k + 3];
    // Offgrid-Modus: kein CONFIG-Default, fehlt der Key -> null
    devices[i].gridOffMode = kv[k + 4];
    devices[i].lastFull = LASTFULL[i].day;
  }
  let setpoint = (kv[0] !== null) ? kv[0] : 0;
  let dischargeFixed = (kv[1] !== null) ? kv[1] : 0;
  // Bereich wie im Regel-Script (3..79), fehlt der Key: 3
  let dischargeResetMargin = (kv[2] !== null) ? Math.max(3, Math.min(79, kv[2])) : 3;
  kv = null;

  let body = JSON.stringify({
    version: VERSION,
    // false: KVS nicht lesbar, alle Werte sind nur CONFIG-Vorgaben (ab 4.6.2)
    kvs: kvsOk,
    setpoint: setpoint,
    hysteresis: CONFIG.api.hysteresis,
    dischargeFixed: dischargeFixed,
    dischargeStartupPower: CONFIG.api.dischargeStartupPower,
    dischargeResetMargin: dischargeResetMargin,
    // Schwellen der Zellspannungs-Ueberwachung - nur zur Anzeige im
    // Dashboard; sie gelten nur fuer Geraete mit watch: true
    watchdog: { enabled: WD_ON, minVoltWarn: W.minVoltWarn, minVoltReset: W.minVoltReset },
    // Adresse des Controller-Shellys (ab 4.7.1), damit die Diagnose des
    // Proxys dort die Version des Controllers lesen kann; null = KVS lokal
    kvsHost: kvsIsRemote() ? CONFIG.api.kvsHost : null,
    devices: devices
  });
  if (DBG) memLog("config_api nach stringify (" + body.length + " B)");

  if (DBG) {
    let line = "config_api: Antwort" + (!kvsOk ? " (KVS NICHT lesbar - CONFIG-Vorgaben)" : "") +
      " setpoint=" + setpoint + " dischargeFixed=" + dischargeFixed + " drm=" + dischargeResetMargin;
    for (let j = 0; j < devices.length; j++) {
      line += " | dev" + j + " da=" + (devices[j].dischargeAllowed ? 1 : 0) + " rv=" + (devices[j].reverse ? 1 : 0) +
        " minSoc=" + devices[j].minSoc + " il=" + devices[j].inputLimit + " gom=" + devices[j].gridOffMode;
    }
    logDebug(line + (configWaiters.length ? " (+" + configWaiters.length + " wartende Anfragen)" : ""));
  }
  // Erst NACH der Debug-Zeile (die liest devices[j]) freigeben.
  devices = null;
  busyLeave();
  configPending = false;
  sendJson(res, 200, body);
  answerConfigWaiters(200, body);
}

function keysHasField(keys, key) {
  for (let i = 0; i < keys.length; i++) {
    if (keys[i] === key) return true;
  }
  return false;
}

// Beim Beenden des manuellen Ladens nur mit inputLimit=0: Schalter aus
// preManual ergaenzen (explizit mitgeschickte Werte bleiben unangetastet).
function fillManualStopDefaults(data, keys) {
  let originalLen = keys.length;
  for (let i = 0; i < originalLen; i++) {
    let pk = parseDeviceKey(keys[i]);
    if (!pk || pk.field !== "inputLimit") continue;
    if (Number(data[keys[i]]) !== 0) continue;
    let idx = pk.index;
    if (!deviceState[idx] || !isManualActive(deviceState[idx])) continue;

    let daKey = "zdmc_dev" + idx + "_dischargeAllowed";
    let rvKey = "zdmc_dev" + idx + "_reverse";
    let restore = preManual[idx] || { dischargeAllowed: true, reverse: true };
    if (!keysHasField(keys, daKey)) { data[daKey] = restore.dischargeAllowed ? 1 : 0; keys[keys.length] = daKey; }
    if (!keysHasField(keys, rvKey)) { data[rvKey] = restore.reverse ? 1 : 0; keys[keys.length] = rvKey; }
    if (DBG) logDebug("kvs_set_api: Stopp dev" + idx + " ergaenzt um " + daKey + "=" + data[daKey] + ", " + rvKey + "=" + data[rvKey] +
      (preManual[idx] ? " (aus Vorzustand)" : " (Fallback 1/1)"));
  }
}

// Nacheinander schreiben, mit Pause zwischen den Schritten.
function writeKeys(res, data, keys, index, allOk, by) {
  if (index >= keys.length) {
    if (allOk) applyDeviceKeysToState(data, keys, by);
    else manualTx = [];
    busyLeave();
    if (DBG) logDebug("kvs_set_api: " + (allOk ? "OK" : "FEHLER") + ", " + keys.length + " Key(s) geschrieben" +
      (anyManualActive() ? " - manuelles Laden aktiv" : ""));
    sendJson(res, allOk ? 200 : 500, JSON.stringify({ success: allOk, written: keys.length }));
    return;
  }
  let k = keys[index];
  kvsSetOne(k, data[k], function (ok) {
    let nextOk = allOk && ok;
    let nextIndex = index + 1;
    if (nextIndex >= keys.length) { writeKeys(res, data, keys, nextIndex, nextOk, by); return; }
    Timer.set(KVS_STEP_PAUSE_MS, false, function () { writeKeys(res, data, keys, nextIndex, nextOk, by); });
  });
}

function handleKvsSet(req, res) {
  let dataParam = getQueryParam(req.query, "data");
  // Absender (ab 4.7.0): "dash" bzw. "plan", alles andere gilt als "ext"
  let by = getQueryParam(req.query, "by");
  by = (by === "dash" || by === "plan") ? by : "ext";
  if (DBG) logDebug("kvs_set_api: Aufruf data=" + dataParam + " by=" + by);
  if (dataParam === undefined) {
    sendJson(res, 400, JSON.stringify({ success: false, error: "missing data param" }));
    return;
  }
  let data = null;
  try { data = JSON.parse(dataParam); } catch (e) { data = null; }
  dataParam = null;
  if (!data || typeof data !== "object") {
    sendJson(res, 400, JSON.stringify({ success: false, error: "invalid json" }));
    return;
  }

  let keys = Object.keys(data);
  let allowedKeys = [];
  for (let i = 0; i < keys.length; i++) {
    if (keys[i].indexOf("zdmc_") !== 0) continue;
    // Der Regler akzeptiert 0 ODER >= dischargeStartupPower und verwirft
    // alles dazwischen kommentarlos - hier vorab ablehnen.
    if (keys[i] === "zdmc_dischargeFixed") {
      let dv = Number(data[keys[i]]);
      if (dv !== 0 && !(dv >= CONFIG.api.dischargeStartupPower)) {
        if (DBG) logDebug("kvs_set_api: abgelehnt - zdmc_dischargeFixed=" + dv + " (erlaubt 0 oder >= " + CONFIG.api.dischargeStartupPower + ")");
        sendJson(res, 400, JSON.stringify({
          success: false,
          error: "dischargeFixed muss 0 oder >= " + CONFIG.api.dischargeStartupPower + " sein"
        }));
        return;
      }
    }
    // Entlade-Hysterese: ganze Zahl 3..79 wie im Regler. Die Obergrenze je
    // Geraet (socSet - minSoc - 11) prueft das Dashboard, der Regler
    // begrenzt zusaetzlich beim Anwenden.
    if (keys[i] === "zdmc_dischargeResetMargin") {
      let mv = Number(data[keys[i]]);
      if (!(mv >= 3 && mv <= 79 && Math.round(mv) === mv)) {
        if (DBG) logDebug("kvs_set_api: abgelehnt - zdmc_dischargeResetMargin=" + mv + " (erlaubt 3..79)");
        sendJson(res, 400, JSON.stringify({
          success: false,
          error: "dischargeResetMargin muss 3..79 sein"
        }));
        return;
      }
    }
    // Offgrid-Modus: nur 0 (EIN), 1 (Oeko), 2 (AUS) - andere Werte
    // verwirft der Regler kommentarlos.
    if (keys[i].indexOf("zdmc_dev") === 0 && keys[i].slice(keys[i].length - 12) === "_gridOffMode") {
      let gv = Number(data[keys[i]]);
      if (gv !== 0 && gv !== 1 && gv !== 2) {
        if (DBG) logDebug("kvs_set_api: abgelehnt - " + keys[i] + "=" + data[keys[i]] + " (erlaubt 0, 1, 2)");
        sendJson(res, 400, JSON.stringify({
          success: false,
          error: "gridOffMode muss 0, 1 oder 2 sein"
        }));
        return;
      }
    }
    allowedKeys[allowedKeys.length] = keys[i];
  }
  if (DBG && allowedKeys.length < keys.length) logDebug("kvs_set_api: " + (keys.length - allowedKeys.length) + " Key(s) ohne Praefix zdmc_ ignoriert");

  if (allowedKeys.length === 0) {
    sendJson(res, 200, JSON.stringify({ success: true, written: 0 }));
    return;
  }

  writeWhenFree(res, data, allowedKeys, 0, by);
}

// Wie config_api: kurz auf einen freien Slot warten (hoechstens
// CONFIG_WAIT_MAX * CONFIG_WAIT_MS), dann auf jeden Fall schreiben - ein
// Dashboard-Klick darf nicht verloren gehen. Der Zustandsvergleich
// (fill/capture) laeuft erst jetzt, damit er einen eventuell in der
// Wartezeit gelaufenen Auto-Stop schon sieht.
function writeWhenFree(res, data, keys, attempt, by) {
  if (busyNow() && attempt < CONFIG_WAIT_MAX) {
    Timer.set(CONFIG_WAIT_MS, false, function () { writeWhenFree(res, data, keys, attempt + 1, by); });
    return;
  }
  if (DBG && attempt > 0) logDebug("kvs_set_api: schreibe nach " + (attempt * CONFIG_WAIT_MS) + " ms Wartezeit" + (busyNow() ? " (Slot weiter belegt - trotzdem)" : ""));
  fillManualStopDefaults(data, keys);
  captureManualTransitions(data, keys);
  // Schreibvorgang belegt den Schutz: kein Poll und kein Nachrichtenversand
  // parallel, und checkAutoStop() kollidiert nicht mit einem Dashboard-Klick.
  busyEnter();
  writeKeys(res, data, keys, 0, true, by);
}

function registerEndpoints() {
  HTTPServer.registerEndpoint("config_api", function (req, res) {
    if (handlePreflight(req, res)) return;
    lastRequestAt = Date.now();
    try { serveConfig(res, 0); } catch (e) {
      print("config_api: " + e);
      configPending = false;
      sendJson(res, 500, JSON.stringify({ success: false, error: "internal" }));
    }
  });

  // status_api?bg=wake : einen Poll anstossen (kein schneller Takt)
  // status_api?bg=read : nur lesen, kein Poll, kein schneller Takt
  // ohne bg            : wie bisher (Dashboard), schneller Takt fuer 15 s
  HTTPServer.registerEndpoint("status_api", function (req, res) {
    if (handlePreflight(req, res)) return;
    let bg = getQueryParam(req.query, "bg");
    if (bg === "wake") oneShot = true;
    else if (bg !== "read") lastRequestAt = Date.now();
    sendJson(res, 200, STATUS_BODY);
  });

  HTTPServer.registerEndpoint("kvs_set_api", function (req, res) {
    if (handlePreflight(req, res)) return;
    lastRequestAt = Date.now();
    try { handleKvsSet(req, res); } catch (e) {
      print("kvs_set_api: " + e);
      sendJson(res, 500, JSON.stringify({ success: false, error: "internal" }));
    }
  });
}

// =====================================================
// Start - nacheinander, damit die Startphase keine Spitze erzeugt:
// KVS-Zustand lesen -> Schedules -> Takt starten.
// =====================================================

function printBanner() {
  print("--------------------------------");
  print("zenDash-API + Watchdog v" + VERSION + " (Dashboard/Proxy ab v5.0.0)");
  print("Module     : API " + (API_ON ? "AN" : "AUS") + " | Watchdog " + (WD_ON ? "AN" : "AUS"));
  let line = "Geraete    :";
  for (let i = 0; i < CONFIG.devices.length; i++) {
    line += " " + CONFIG.devices[i].label + (CONFIG.devices[i].watch && WD_ON ? "[W]" : "");
  }
  print(line);
  if (WD_ON) print("Watchdog   : alle " + W.intervalSec + " s, Offline-Alarm nach " + W.offlineAlarmMin + " min");
  let ziel = "";
  if (N.enabled) ziel = (N.typ === "WEBHOOK") ? (" -> " + String(N.webhookUrl).split("/")[2]) : " -> callmebot";
  print("Nachrichten: " + (N.enabled ? N.typ + ziel : "aus") + " | Debug: " + (DBG ? "AN" : "AUS"));
  print("--------------------------------");
}

function startTicking() {
  Timer.set(CONFIG.api.pollIntervalSec * 1000, true, tick);
  Timer.set(1000, false, tick);
  if (API_ON) print("Endpunkte: config_api / status_api / kvs_set_api auf DIESEM Geraet");

  // Einmal-Code der Startphase und nicht benoetigte Helfer freigeben.
  // Verzoegert per Timer.set(0), damit keine dieser Funktionen mehr auf dem
  // Aufruf-Stack liegt. sendAstroStatus bleibt (Aufruf per Script.Eval).
  Timer.set(0, false, function () {
    try {
      printBanner = null;
      setupAstroSchedules = null;
      isOwnSchedule = null;
      initDeviceState = null;
      startWatchdogPart = null;
      registerEndpoints = null;
      startTicking = null;
      // Nur Funktionen/Daten, deren einzige Nutzung durch die jeweilige
      // (zur Laufzeit unveraenderliche) Einstellung nie erreicht wird.
      if (!N.enabled || N.typ === "WEBHOOK") { simpleEncode = null; ENCODE_MAP = null; }
      if (kvsIsRemote()) kvsItemsToMap = null;
      if (CONFIG.api.gridSource !== "http_json") readFieldPath = null;
    } catch (e) {
      // mJS erlaubt das Ueberschreiben evtl. nicht - dann einfach ignorieren
    }
    if (DBG) memLog("nach Start");
  });
}

function startWatchdogPart() {
  if (!WD_ON) { startTicking(); return; }
  notify("✅ zenDash/Watchdog v" + VERSION + " gestartet (" + WATCH_COUNT + "/" + CONFIG.devices.length + " ueberwacht)");
  setupAstroSchedules(startTicking);
}

printBanner();
if (API_ON) {
  registerEndpoints();
  initDeviceState(startWatchdogPart);
} else if (WD_ON) {
  // Auch ohne API den KVS-Stand lesen - lastFull braucht der Watchdog.
  initDeviceState(startWatchdogPart);
}
