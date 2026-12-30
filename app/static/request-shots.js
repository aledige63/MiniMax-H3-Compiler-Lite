import { t } from "./i18n.js";

const markerPattern = /\[shot\s+(?<number>\d+)\]|(?<![\w#])#(?<tag>[a-zA-Z][a-zA-Z0-9_]*)\b/gi;
const timePrefix = /\b(?:a|at|al secondo)\s+(?<time>\d{1,2}:\d{2}(?:[.,]\d{1,3})?|\d+(?:[.,]\d{1,3})?)\s*(?:second[oi]|seconds?|s)?\s*(?:[,\-]\s*)?(?:(?:passa|passare|taglia|vai)\s+a\s+|(?:usa|use)\s+)?$/i;
const timeSuffix = /^\s*(?:a|at|al secondo)\s+(?<time>\d{1,2}:\d{2}(?:[.,]\d{1,3})?|\d+(?:[.,]\d{1,3})?)(?![\d.:])\s*(?:second[oi]|seconds?|s)?\s*[,\-]?\s*/i;

export function requestShotSequence(request) {
  const shots = [];
  let end = 0;
  for (const match of request.matchAll(markerPattern)) {
    const {number, tag} = match.groups;
    const previous = shots.at(-1);
    if (tag && previous && !previous.tag && !request.slice(end, match.index).trim()) {
      previous.tag = tag;
      end = match.index + match[0].length;
      previous.end = end;
      continue;
    }
    if (number !== undefined && Number(number) !== shots.length + 1) throw new Error(t('Numera gli Shot in ordine da 1, senza salti o duplicati.'));
    const previousEnd = end;
    const prefix = request.slice(previousEnd, match.index).match(timePrefix);
    end = match.index + match[0].length;
    const suffix = number !== undefined ? request.slice(end).match(timeSuffix) : null;
    if (prefix && suffix) throw new Error(t('Indica un solo tempo per ogni Shot.'));
    const timing = suffix || prefix;
    if (!timing && previous) throw new Error(t('Completa il tempo di inizio dello Shot precedente.'));
    const value = timing?.groups.time.replace(',', '.') || '0';
    const parts = value.split(':');
    const at = parts.length === 2 ? Number(parts[0]) * 60 + Number(parts[1]) : Number(value);
    if (parts.length === 2 && Number(parts[1]) >= 60) throw new Error(t('Usa il formato minuti:secondi.millisecondi.'));
    if (!previous && at !== 0) throw new Error(t('Shot 1 deve iniziare a zero secondi.'));
    if (previous && at <= previous.at_s) throw new Error(t('I tempi degli Shot devono essere crescenti.'));
    if (suffix) end += suffix[0].length;
    shots.push({number:shots.length + 1, at_s:at, tag, start:prefix ? previousEnd + prefix.index : match.index, end});
  }
  return shots;
}

export function shotPosition(request, cursor) {
  const shots = requestShotSequence(request);
  if (shots.some(shot => shot.start < cursor && cursor < shot.end)) {
    throw new Error(t('Posiziona il cursore fuori dal marcatore dello Shot.'));
  }
  const prior = shots.filter(shot => shot.end <= cursor);
  const next = shots[prior.length];
  const implicit = !shots.length && Boolean(request.slice(0, cursor).trim());
  return {number:prior.length + (implicit ? 2 : 1), implicit, previousTime:prior.at(-1)?.at_s ?? 0, nextTime:next?.at_s};
}

export function requestTimecode(at, duration = 15) {
  const milliseconds = Math.round(at * 1000);
  if (!Number.isFinite(at) || at < 0 || milliseconds >= duration * 1000) {
    throw new Error(t('Il tempo deve essere compreso tra l’apertura e la fine del cut.'));
  }
  const minutes = String(Math.floor(milliseconds / 60000)).padStart(2, '0');
  const seconds = String(Math.floor(milliseconds % 60000 / 1000)).padStart(2, '0');
  const fraction = String(milliseconds % 1000).padStart(3, '0');
  return `${minutes}:${seconds}.${fraction}`;
}

export function checkInsertionPoint(request, cursor) {
  const references = request.matchAll(/<[^<>\n]+>|\[\[regia:[^\]\n]+\]\]|\[Tempo [^\]\n]+\]|(?<![\w#])#[a-z][a-z0-9_]*\b/gi);
  if ([...references].some(match => match.index < cursor && cursor < match.index + match[0].length)) {
    throw new Error(t('Posiziona il cursore fuori da riferimenti e blocchi della richiesta.'));
  }
}

export function insertRequestShot(request, cursor, at, tag = '', duration = 15) {
  checkInsertionPoint(request, cursor);
  const {number, implicit, previousTime, nextTime} = shotPosition(request, cursor);
  const timestamp = requestTimecode(at, duration);
  const seconds = Math.round(at * 1000) / 1000;
  if (number === 1 && (seconds !== 0 || nextTime === 0)) throw new Error(t('Shot 1 deve iniziare a zero secondi.'));
  if (number > 1 && seconds <= previousTime) throw new Error(t('Il nuovo Shot deve iniziare dopo quello precedente.'));
  if (nextTime !== undefined && seconds >= nextTime) throw new Error(t('Il nuovo Shot deve iniziare prima di quello successivo.'));
  const before = request.slice(0, cursor).trimEnd();
  const after = request.slice(cursor).trimStart().replace(/\[shot\s+(\d+)\]/gi, (_, n) => `[Shot ${Number(n) + 1}]`);
  const opening = implicit ? `[Shot 1] ${before}` : before;
  const heading = `[Shot ${number}]` + (number > 1 ? ` At ${timestamp},` : '') + (tag ? ` #${tag}` : '');
  const prefix = (opening ? opening + '\n\n' : '') + heading + ' ';
  const text = prefix + after;
  requestShotSequence(text);
  return {text, cursor:prefix.length};
}
