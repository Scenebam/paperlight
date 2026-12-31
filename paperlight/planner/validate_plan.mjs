import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

/** Whether payment e, at place j in the ledger, reaches the account that f, at place k, is then paid from. Row order settles equal times. */
export const arrivesFirst=(e,j,f,k)=>e.to===f.from&&(e.when<f.when||(e.when===f.when&&j<k));

export const SOURCE_TYPES = ["plain_script", "structured_data", "hybrid"];
export const SHOTS = ["hero", "collage", "reveal", "document", "flow", "route", "scale", "multiply", "cluster", "closer", "overview"];
export const MOODS = ["calm", "tense", "warm", "cold"];
export const ROLES = ["source", "intermediary", "shell", "mixer", "exchange", "destination"];
export const WORDS_PER_MINUTE = 150;
export const PACING_ERROR_PREFIX = "pacing at "+WORDS_PER_MINUTE+" words/minute is ";
export const words = s => typeof s === "string" ? s.match(/[\p{L}\p{N}]+(?:[.,’'\-][\p{L}\p{N}]+)*/gu)?.length ?? 0 : 0;
const text = s => typeof s === "string" && /[\p{L}\p{N}]/u.test(s);
const record = x => x !== null && typeof x === "object" && !Array.isArray(x);
const alphanumeric = c => !!c && /[\p{L}\p{N}]/u.test(c);
const value = n => typeof n === "number" && Number.isFinite(n) && n >= 0 && n <= Number.MAX_SAFE_INTEGER;
const safeId = s => typeof s === "string" && /^[a-z0-9][a-z0-9_-]*$/i.test(s);
const coordinates = (lat,lon) => Number.isFinite(lat)&&Math.abs(lat)<=90&&Number.isFinite(lon)&&Math.abs(lon)<=180;
export const pointDataset = p => record(p)&&text(p.source)&&Array.isArray(p.places)&&p.places.length>0&&
  p.places.every(row=>Array.isArray(row)&&row.length===3&&coordinates(row[0],row[1])&&Number.isSafeInteger(row[2])&&row[2]>0)&&
  record(p.near)&&coordinates(p.near.lat,p.near.lon)&&(p.near.place===undefined||text(p.near.place));
const oneSentence = s => text(s)&&!/[\r\n]|[.!?]\s+\S/u.test(s.trim());
export const cueStart = (narration, cue, from = 0) => {
  if (!text(cue) || cue !== cue.trim() || !text(narration)) return -1;
  const source = narration.toLowerCase(), fragment = cue.toLowerCase();
  for (let i = source.indexOf(fragment,from); i >= 0; i = source.indexOf(fragment, i+1)) {
    if (!(alphanumeric(fragment[0]) && alphanumeric(source[i-1])) &&
        !(alphanumeric(fragment.at(-1)) && alphanumeric(source[i+fragment.length]))) return i;
  }
  return -1;
};
export const exactCue = (narration,cue) => cueStart(narration,cue)>=0;
const numberPattern = /(?<![\p{L}\p{N}])(?:(\$|USD\s*)\s*)?(\d+(?:,\d{3})*(?:\.\d+)?)(?:\s*(billion|million|thousand|[bmk])(?=$|[^\p{L}\p{N}]))?(?:\s*(dollars|USD)(?![\p{L}\p{N}]))?(?![\p{L}\p{N}])/giu;
const quantityKey = n => Number(n.toPrecision(15));
export function quantities(s) {
  return [...(s ?? "").matchAll(numberPattern)].map(match => {
    const [, prefix, raw, unit, suffix]=match;
    const n = Number(raw.replaceAll(",", ""));
    const metres = unit==="m" && !prefix && !suffix && /\sm$/.test(match[0].trim());
    const factor = metres ? 1 : { b: 1e9, m: 1e6, t: 1e3, k: 1e3 }[unit?.toLowerCase()[0]] ?? 1;
    const tail=s.slice(match.index+match[0].length);
    const duration=tail.match(/^\s+(second|minute|hour|day|week|month|year)s?\b/i)?.[1]?.toLowerCase();
    const over=/^\s*(?:\+|-plus\b)/i.test(tail)||/\b(?:over|more than)\s*$/i.test(s.slice(Math.max(0,match.index-24),match.index));
    return { n: quantityKey(n*factor), dollar: !!(prefix || suffix), year: !prefix && !suffix && !unit && /^\d{4}$/.test(raw) && n>=1000 && n<=2099,
      percent:/^\s*(?:%|percent\b|per cent\b)/i.test(tail), duration, over, phrase:match[0].trim(), at:match.index };
  });
}

const NUMBER_WORDS=new Map([..."zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" ").map((w,i)=>[w,i]),
  ..."twenty thirty forty fifty sixty seventy eighty ninety".split(" ").map((w,i)=>[w,20+10*i])]);
const SCALES=new Map([["thousand",1e3],["million",1e6],["billion",1e9]]);
/** "nine thousand five hundred" is evidence for 9500 just as the digits are. */
export function spelledNumbers(s) {
  const found=[];
  let total=0, group=0, open=false, last="";
  const close=()=>{ if(open) found.push(total+group); total=group=0; open=false; };
  for(const token of (s??"").toLowerCase().match(/[a-z]+|[^a-z\s-]+/g)??[]) {
    if(NUMBER_WORDS.has(token)) { group+=NUMBER_WORDS.get(token); open=true; }
    else if(token==="hundred"&&open) group*=100;
    else if(SCALES.has(token)&&open) { total+=group*SCALES.get(token); group=0; }
    else if(!(token==="and"&&open&&(last==="hundred"||SCALES.has(last)))) close();
    last=token;
  }
  close();
  return found;
}

export const usdCue = (s, amount) => text(s) && Number.isFinite(amount)
  ? quantities(s).find(q=>q.dollar && q.n===quantityKey(amount))?.phrase : undefined;
export const mentionsUsd = (s, amount) => Boolean(usdCue(s,amount));
const generatedPaper = /\b(?:map|maps|street plan|cartographic chart|filled[- ]in forms?|filled[- ]out forms?|typed (?:pages?|documents?|reports?|letters?|forms?)|printed forms?)\b/i;
export const factKind = q => q.dollar?"USD":q.percent?"percent":q.duration??(q.year?"year":"count");
const MONTHS="January|February|March|April|May|June|July|August|September|October|November|December", MONTH=`(?:${MONTHS}|${MONTHS.toUpperCase()})`;
/** "23 September" and "on May 14" are dates; "last May 20 people left" and "May 20 percent" hold a figure. */
const dayOfMonth=(s,q)=>q.n<=31&&factKind(q)==="count"&&(new RegExp("^\\S*\\s+(?:of\\s+)?"+MONTH+"\\b").test(s.slice(q.at))||
  (new RegExp("\\b"+MONTH+"\\s+$").test(s.slice(0,q.at))&&!(new RegExp("\\b(?:in|last|this|since|during|every)\\s+"+MONTH+"\\s+$","i").test(s.slice(0,q.at))&&/^\d+\s+[a-z]/.test(s.slice(q.at)))));
export function salientFacts(script) {
  const seen=new Set();
  return quantities(script).filter(q=>!dayOfMonth(script,q)&&(q.dollar||q.percent||q.duration||(!q.year&&q.n>=10)))
    .sort((a,b)=>Number(factKind(a)==="count")-Number(factKind(b)==="count"))
    .flatMap(q=>{
      const kind=factKind(q), key=JSON.stringify([q.n,kind,q.over]);
      if (seen.has(key)) return [];
      seen.add(key);
      return [{value:q.n,kind,over:q.over}];
    }).slice(0,6);
}

export const entityKey = s => typeof s==="string" ? s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu,"") : "";
export const dustBucket = label => ["othersmalltransfers","dusttransfers"].includes(entityKey(label));
export const usdCents = n => Math.round(n*100);
export function validatePlan(plan, { corpus = "", sourceType, ledgerAmounts = [], mapBrief = null,
  ledgerGraph, points, keyFacts = sourceType==="plain_script"?salientFacts(corpus):[] } = {}, { storyOnly = false } = {}) {
  const errors = [], warnings = [];
  const exactLedger = ledgerAmounts.length>0;
  const available = quantities(corpus);
  const sourceValues = new Set([...available.map(x => x.n), ...ledgerAmounts.map(quantityKey)]);
  const sourceDollars = new Set([...available.filter(x=>x.dollar).map(x=>x.n), ...ledgerAmounts.map(quantityKey)]);
  const sourceYears = new Set(available.filter(x=>x.year).map(x=>x.n));
  const err = (path, message) => errors.push({ path, message });
  const warn = (path, message) => warnings.push({ path, message });
  const obj = (x, path, required, optional = []) => {
    if (!record(x)) { err(path, "must be an object"); return false; }
    for (const k of required) if (!Object.hasOwn(x,k)) err(path+"."+k, "is required");
    for (const k of Object.keys(x)) if (!required.includes(k) && !optional.includes(k)) err(path+"."+k, "is not in scene-plan-v1");
    return true;
  };
  const string = (x, p) => { if (!text(x)) err(p,"must be nonempty text"); };
  const en = (x,p,options) => { if (!options.includes(x)) err(p,"must be one of "+options.join(", ")); };
  const cue = (x,n,p) => { if (!exactCue(n,x)) err(p,"must match exact consecutive words in this beat's narration (case-insensitive)"); };
  const grounded = (s,p) => {
    if (!text(s)) return;
    for (const { n, dollar, year } of quantities(s)) {
      if (dollar && !sourceDollars.has(n)) err(p,"USD amount "+n+" is not in the evidence");
      if (year && !sourceYears.has(n)) err(p,"year "+n+" is not in the evidence");
    }
  };
  const checkValue = (n,display,path,allowed) => {
    if (!value(n)) err(path+".value","must be a finite nonnegative number");
    else if (!allowed.has(quantityKey(n))) err(path+".value","value "+n+" is not in the evidence");
    const displayValues = text(display) ? quantities(display) : [];
    if (!value(n) || !displayValues.some(q => q.n===quantityKey(n))) err(path+".display","must display the numeric value with its correct units");
  };
  let metrics = { narration_words: 0, estimated_duration_seconds: 0, estimated_beats_per_minute: 0 };
  const result = () => ({ valid: errors.length===0, errors, warnings, metrics });
  if (!obj(plan,"$",["schema_version","title","topic_domain","source_type","beats"],["world"])) return result();
  en(plan.schema_version,"$.schema_version",["scene-plan-v1"]);
  string(plan.title,"$.title"); string(plan.topic_domain,"$.topic_domain");
  en(plan.source_type,"$.source_type",SOURCE_TYPES);
  if (sourceType && plan.source_type!==sourceType) err("$.source_type","must be "+sourceType+" for this input");
  if (Object.hasOwn(plan,"world") && obj(plan.world,"$.world",["time","place","look"])) for (const k of ["time","place","look"]) string(plan.world[k],"$.world."+k);
  if (!Array.isArray(plan.beats) || !plan.beats.length) { err("$.beats","must contain at least one beat"); return result(); }
  if (mapBrief&&!plan.beats.some(b=>b?.shot==="route"||(points&&b?.shot==="cluster"))) err("$.beats",mapBrief);
  const beatIds = new Set();
  const earlierAssets=new Map(), assetsByBeat=new Map(), latestChanges=new Map(), clusters=new Map();
  for (const [i,b] of plan.beats.entries()) {
    const p = "$.beats["+i+"]";
    if (!obj(b,p,["id","narration","narrative_role","visual_intent","shot","mood","data_claims",...(storyOnly?[]:["assets"])],
      ["headline","money_flow","geo_route","scale","points","closer"])) continue;
    if (!safeId(b.id) || beatIds.has(b.id)) err(p+".id","must be a unique alphanumeric identifier (hyphens/underscores allowed)");
    beatIds.add(b.id);
    if (words(b.narration)<7) err(p+".narration","must contain at least 7 words");
    metrics.narration_words += words(b.narration);
    grounded(b.narration,p+".narration");
    string(b.narrative_role,p+".narrative_role"); string(b.visual_intent,p+".visual_intent");
    en(b.shot,p+".shot",SHOTS); en(b.mood,p+".mood",MOODS);
    if (!Array.isArray(b.data_claims) || !b.data_claims.every(text)) err(p+".data_claims","must be an array of nonempty claim strings");
    else b.data_claims.forEach((c,j)=>grounded(c,p+".data_claims["+j+"]"));
    if (Object.hasOwn(b,"headline") && b.headline!==null && obj(b.headline,p+".headline",["text","cue","style"])) {
      const h=b.headline;
      if (words(h.text)<1 || words(h.text)>4 || /[\r\n]/.test(h.text)) err(p+".headline.text","must contain 1 to 4 words on one line");
      else if (!exactCue(b.narration,h.text) && !quantities(h.text).length) err(p+".headline.text","must use a name from the narration or a sourced numeric value");
      for(const item of text(h.text) ? quantities(h.text) : []) if (!sourceValues.has(item.n)) err(p+".headline.text","value "+item.n+" is not in the evidence");
      grounded(h.text,p+".headline.text");
      en(h.style,p+".headline.style",["stamp","torn","typewritten"]); cue(h.cue,b.narration,p+".headline.cue");
    }
    const assets = new Set();
    const visibleAssets=new Map();
    let carriedOn=false;
    if (!storyOnly) {
    const bare=["closer","overview"].includes(b.shot), minAssets=bare?0:["cluster","hero","reveal","multiply","flow"].includes(b.shot)?1:2;
    if (!Array.isArray(b.assets) || b.assets.length<minAssets || b.assets.length>(bare?0:5)) err(p+".assets",bare?"must be empty; the camera looks at what is already there":"must contain "+minAssets+" to 5 assets");
    let heroes = 0, repeats = 0;
    if (Array.isArray(b.assets)) for (const [j,a] of b.assets.entries()) {
      const q = p+".assets["+j+"]";
      const reuse=record(a)&&Object.hasOwn(a,"same_as");
      if (!obj(a,q,["id","role","cue",...(reuse?["same_as"]:["subject","medium","kind"])],
        ["count","document","motion","poses","poses_play","poses_cue","change","change_cue","doing","library"])) continue;
      if (!safeId(a.id) || assets.has(a.id)) err(q+".id","must be unique within the beat"); else assets.add(a.id);
      const prior=reuse?earlierAssets.get(a.same_as):undefined;
      const art=reuse?prior:a;
      if(reuse) {
        if(!prior) err(q+".same_as","must name an asset from an earlier beat (asset_id or beat_id/asset_id)");
        if(Object.hasOwn(a,"document")) err(q+".document","reuse the earlier asset's document without supplying a second record");
      } else {
        const subjectWords=words(a.subject);
        if (subjectWords<8 || subjectWords>60) err(q+".subject","must be 8 to 60 words describing a physical subject's material, wear, angle and pose (got "+subjectWords+")");
        if (text(a.subject) && /[\r\n]|(?:labeled|captioned|inscribed)\s+|reading\s+["“]/i.test(a.subject)) err(q+".subject","must describe one physical subject without text");
        en(a.medium,q+".medium",["photo","engraving","painted"]); en(a.kind,q+".kind",["cutout","document","print"]);
        if (a.kind!=="document" && generatedPaper.test(a.subject)) err(q+".subject","use route for maps and document for text-bearing papers; do not generate their images");
        if (a.kind==="print"&&a.medium!=="photo") warn(q+".kind","reserve print for photographs of places");
      }
      if(Object.hasOwn(a,"library")) {
        string(a.library,q+".library");
        for(const k of ["same_as","doing","change"]) if(Object.hasOwn(a,k)) err(q+"."+k,"is not used with a library picture");
      }
      if(art&&safeId(a.id)) visibleAssets.set(a.id,{subject:art.subject,medium:art.medium,kind:art.kind,
        origin:prior?.origin??b.id+"/"+a.id,changed:a.change?a:art.changed});
      en(a.role,q+".role",["hero","support"]); cue(a.cue,b.narration,q+".cue");
      if (Object.hasOwn(a,"motion")) en(a.motion,q+".motion",["buzz","ride","spin"]);
      if(Object.hasOwn(a,"poses")) {
        if(art?.kind!=="cutout") err(q+".poses","are only allowed on cutouts");
        if(!Array.isArray(a.poses)||a.poses.length<1||a.poses.length>3||!a.poses.every(pose=>oneSentence(pose)&&words(pose)<=32)) {
          err(q+".poses","provide one to three short, one-sentence descriptions of one moving part");
        }
      }
      if(Object.hasOwn(a,"poses_cue")) { cue(a.poses_cue,b.narration,q+".poses_cue"); if(a.poses_play!=="once") err(q+".poses_cue","requires poses_play once"); }
      if(Object.hasOwn(a,"poses_play")) {
        en(a.poses_play,q+".poses_play",["once"]);
        if(!Object.hasOwn(a,"poses")) err(q+".poses_play","requires poses");
      }
      if(Object.hasOwn(a,"change")) {
        if(!reuse) err(q+".change","requires same_as");
        if(!oneSentence(a.change)) err(q+".change","must be one sentence describing the change");
        if(!["hero","collage","document"].includes(b.shot)) err(q+".change","use a hero, collage or document shot for a changing object");
      }
      if(Object.hasOwn(a,"doing")) {
        if(!reuse) err(q+".doing","requires same_as");
        if(Object.hasOwn(a,"change")) err(q+".doing","use doing for a person or change for an object, not both");
        if(!text(a.doing)||words(a.doing)>30) err(q+".doing","must be one short action");
      }
      if(Object.hasOwn(a,"change_cue")) {
        if(!text(a.change)) err(q+".change_cue","requires change");
        cue(a.change_cue,b.narration,q+".change_cue");
        const start=cueStart(b.narration,a.cue), change=cueStart(b.narration,a.change_cue);
        if(start>=0&&change>=0&&change<=start) err(q+".change_cue","must occur after the asset cue");
      }
      if(prior) carriedOn=true;
      if (a.role==="hero") heroes++;
      if (Object.hasOwn(a,"count")) {
        if (b.shot!=="multiply" || a.role!=="hero" || !Number.isSafeInteger(a.count) || a.count<=1) err(q+".count","requires a multiply hero asset and an integer greater than 1");
        else repeats++;
      }
      if(reuse) continue;
      if (a.kind==="document") {
        if (!obj(a.document,q+".document",["title","lines","key_line"])) continue;
        const d=a.document;
        string(d.title,q+".document.title"); string(d.key_line,q+".document.key_line");
        if (!Array.isArray(d.lines) || !d.lines.length || !d.lines.every(text)) err(q+".document.lines","must contain at least one nonempty line");
        else {
          if (!text(d.key_line) || !d.lines.some(line=>line.includes(d.key_line))) err(q+".document.key_line","must occur verbatim in a document line");
          const lines=[d.title,...d.lines];
          for (const line of lines) {
            grounded(line,q+".document");
            for (const item of text(line)?quantities(line):[]) if (!sourceValues.has(item.n)) err(q+".document","value "+item.n+" is not in the evidence; type only words and figures that are");
          }
          if (lines.some(line=>text(line)&&!corpus.toLowerCase().includes(line.toLowerCase())) &&
              !(Array.isArray(b.data_claims)&&b.data_claims.some(c=>text(c)&&/\billustrative\b/i.test(c)))) {
            err(q+".document","include illustrative in data_claims for non-verbatim document details");
          }
        }
      } else if (Object.hasOwn(a,"document")) err(q+".document","is only valid for document assets");
    }
    if (!heroes&&!bare&&b.shot!=="cluster") err(p+".assets","must include a hero asset");
    if (b.shot==="multiply" && (heroes!==1 || repeats!==1)) err(p+".assets","multiply needs one hero asset with count > 1");
    if (b.shot==="document" && ![...visibleAssets.values()].some(a=>a.kind==="document")) err(p+".assets","a document shot requires a document asset");
    for(const [id,asset] of visibleAssets) {
      if(asset.changed) latestChanges.set(asset.origin,asset.changed);
      earlierAssets.set(id,asset);
      earlierAssets.set(b.id+"/"+id,asset);
    }
    assetsByBeat.set(b.id,visibleAssets);
    }
    if(i&&b.shot===plan.beats[i-1]?.shot&&(b.shot==="closer"||!carriedOn)&&b.shot!=="flow") {
      err(p+".shot","must differ from the previous part's shot unless a cast member seen earlier carries on in it");
    }
    for (const [key, shot] of [["money_flow","flow"],["geo_route","route"],["scale","scale"],["points","cluster"],["closer","closer"]]) {
      if (b.shot===shot && !Object.hasOwn(b,key)) err(p+"."+key,"is required for a "+shot+" shot");
      if (b.shot!==shot && Object.hasOwn(b,key)) err(p+"."+key,"is only valid for "+shot+" shots");
    }
    if (b.shot==="closer" && obj(b.closer,p+".closer",["node","cue"],["crowd"])) {
      const before=plan.beats.slice(0,i).flatMap(x=>x?.money_flow?.nodes??[]);
      if(!before.some(n=>n?.id===b.closer.node)) err(p+".closer.node","must be an account already shown in a flow");
      if(!["flow","closer"].includes(plan.beats[i-1]?.shot)) err(p+".closer","must come right after a flow");
      if(Object.hasOwn(b.closer,"crowd")&&b.closer.crowd!==true) err(p+".closer.crowd","must be true or left out");
      cue(b.closer.cue,b.narration,p+".closer.cue");
    }
    if (b.shot==="flow" && obj(b.money_flow,p+".money_flow",["currency","nodes","edges"])) {
      const q=p+".money_flow", f=b.money_flow, nodes=new Map(), incoming=new Set(), outgoing=new Map(), links=[];
      en(f.currency,q+".currency",["USD"]);
      if (!Array.isArray(f.nodes) || f.nodes.length<(ledgerGraph?2:3)) err(q+".nodes","must contain enough nodes for the staged transfers");
      if (Array.isArray(f.nodes)) f.nodes.forEach((n,j)=>{
        const x=q+".nodes["+j+"]";
        if(!obj(n,x,["id","label","role","asset","value","display","plain_explanation"])) return;
        if (!safeId(n.id) || nodes.has(n.id)) err(x+".id","must be a unique flow node ID"); else nodes.set(n.id,{ n, path:x });
        en(n.role,x+".role",ROLES);
        for (const key of ["label","asset","plain_explanation"]) string(n[key],x+"."+key);
        if(!safeId(n.asset)||!assets.has(n.asset)) err(x+".asset","must reference an asset in this beat");
        checkValue(n.value,n.display,x,sourceDollars);
      });
      if (!Array.isArray(f.edges) || f.edges.length<(ledgerGraph?1:2)) err(q+".edges",ledgerGraph?"must contain a transfer":"must contain at least 2 hops");
      if (Array.isArray(f.edges)) f.edges.forEach((e,j)=>{
        const x=q+".edges["+j+"]";
        if (!obj(e,x,["from","to","value","display","carrier","cue"])) return;
        if (!nodes.has(e.from) || !nodes.has(e.to) || e.from===e.to) err(x,"must connect two different IDs from nodes");
        else {
          links.push(e);
          incoming.add(e.to);
          if (!outgoing.has(e.from)) outgoing.set(e.from,[]);
          outgoing.get(e.from).push(e.value);
          const from=nodes.get(e.from).n, to=nodes.get(e.to).n;
          if(quantities(e.cue).some(z=>z.dollar&&z.n!==e.value)) err(x+".cue","must not name another transfer's amount");
        }
        checkValue(e.value,e.display,x,sourceDollars);
        string(e.carrier,x+".carrier"); cue(e.cue,b.narration,x+".cue");
      });
      if (!ledgerGraph&&!links.some(a=>links.some(z=>a.to===z.from && a.from!==z.to))) err(q+".edges","must contain a connected two-hop path");
      for (const [id, amounts] of outgoing) {
        const { n,path }=nodes.get(id);
        if (ledgerGraph||(n.role!=="source"&&incoming.has(id)&&amounts.length<2)) continue;
        if (!value(n.value)||!amounts.every(value)) continue;
        const total=amounts.reduce((sum,amount)=>sum+usdCents(amount),0), expected=usdCents(n.value);
        const tolerance=exactLedger?0:Math.floor(expected*.01);
        if (Math.abs(total-expected)>tolerance) {
          err(path+".value","outgoing transfers from "+(text(n.label)?n.label:id)+" total USD "+(total/100)+
            " but the node has USD "+n.value+(exactLedger?"; ledger amounts must match exactly":"; maximum rounding tolerance is 1%"));
        }
      }
    }
    if(b.shot==="cluster"&&record(b.points)) {
      const x=p+".points", data=b.points, reuse=Object.hasOwn(data,"same_as");
      const required=reuse?["same_as"]:["places","source","cue","near"];
      obj(data,x,required,reuse?["near"]:[]);
      if(!pointDataset(points)) err(x,"requires published point data supplied with the input");
      if(reuse) {
        if(!clusters.has(data.same_as)) err(x+".same_as","must name an earlier cluster beat that defines places");
      } else {
        if(!pointDataset(data)) err(x,"requires nonempty [latitude, longitude, count] places, near coordinates and published source credit");
        if(points&&(data.source!==points.source||JSON.stringify(data.places)!==JSON.stringify(points.places))) {
          err(x+".places","must copy the published source and point rows exactly");
        }
        cue(data.cue,b.narration,x+".cue");
        if(pointDataset(data)) clusters.set(b.id,data);
      }
      if(!reuse||Object.hasOwn(data,"near")) {
        if(obj(data.near,x+".near",["lat","lon",...(reuse?[]:["cue"])],reuse?["place","cue"]:["place"])) {
          if(!coordinates(data.near.lat,data.near.lon)) err(x+".near","requires valid latitude and longitude");
          const landmark=reuse?clusters.get(data.same_as)?.near:points?.near;
          if(landmark&&(data.near.lat!==landmark.lat||data.near.lon!==landmark.lon||
            (!reuse&&data.near.place!==landmark.place)||(reuse&&data.near.place!==undefined&&data.near.place!==landmark.place))) {
            err(x+".near","must use the supplied landmark");
          }
          if(!reuse||Object.hasOwn(data.near,"cue")) cue(data.near.cue,b.narration,x+".near.cue");
        }
      }
    } else if(b.shot==="cluster"&&Object.hasOwn(b,"points")) err(p+".points","must be an object");
    if (b.shot==="route" && obj(b.geo_route,p+".geo_route",["carrier","stops"])) {
      const q=p+".geo_route",r=b.geo_route;
      string(r.carrier,q+".carrier");
      if (!Array.isArray(r.stops) || r.stops.length<2) err(q+".stops","must contain at least 2 stops");
      if (Array.isArray(r.stops)) r.stops.forEach((s,j)=>{
        const x=q+".stops["+j+"]";
        if (!obj(s,x,["place","lat","lon","cue"])) return;
        string(s.place,x+".place"); cue(s.cue,b.narration,x+".cue");
        if (!Number.isFinite(s.lat)||Math.abs(s.lat)>90) err(x+".lat","must be between -90 and 90");
        if (!Number.isFinite(s.lon)||Math.abs(s.lon)>180) err(x+".lon","must be between -180 and 180");
      });
    }
    if (b.shot==="scale" && obj(b.scale,p+".scale",["items"])) {
      const q=p+".scale.items",items=b.scale.items, refs=new Set();
      if (!Array.isArray(items)||items.length!==2) err(q,"must compare exactly 2 items");
      if (Array.isArray(items)) items.forEach((item,j)=>{
        const x=q+"["+j+"]";
        if (!obj(item,x,["label","value","display","asset_id","cue"])) return;
        if (!safeId(item.asset_id) || (!storyOnly&&!assets.has(item.asset_id)) || refs.has(item.asset_id)) err(x+".asset_id","must reference a different asset from this beat");
        refs.add(item.asset_id);
        string(item.label,x+".label"); checkValue(item.value,item.display,x,ledgerGraph?sourceDollars:sourceValues); cue(item.cue,b.narration,x+".cue");
      });
    }
    if (Array.isArray(b.data_claims)&&!b.data_claims.length) warn(p+".data_claims","no grounding claims supplied for this beat");
  }
  if (ledgerGraph) {
    const canonical=new Map(ledgerGraph.nodes.map(n=>[n.id,n])), looks=new Map();
    const key=e=>[e?.from,e?.to,e?.value,e?.display,e?.carrier].join("|");
    const remaining=ledgerGraph.edges.map(key), order=new Map();
    for(const [i,b] of plan.beats.entries()) {
      if(b?.shot!=="flow"||!Array.isArray(b.money_flow?.nodes)||!Array.isArray(b.money_flow?.edges)) continue;
      const q="$.beats["+i+"].money_flow";
      if(b.money_flow.nodes.length>4) err(q+".nodes","must show at most 4 accounts");
      for(const [j,node] of b.money_flow.nodes.entries()) {
        const real=canonical.get(node?.id);
        if(!real||["label","value","display"].some(k=>node[k]!==real[k])) err(q+".nodes["+j+"]","must match the account in the ledger, with its total received");
        const art=assetsByBeat.get(b.id)?.get(node?.asset);
        if(!art) continue;
        const look=[art.subject,art.medium,art.kind,""].join("|");
        if(looks.has(node.id)&&looks.get(node.id)!==look) err("$.beats["+i+"].assets","show an account with the same subject, medium and kind each time");
        looks.set(node.id,look);
      }
      for(const [j,edge] of b.money_flow.edges.entries()) {
        const at=remaining.indexOf(key(edge));
        if(at<0) err(q+".edges["+j+"]","must be a ledger transfer that has not been shown yet");
        else { remaining[at]=undefined; order.set(at,i); }
      }
    }
    for(const [k,later] of order) for(const [j,earlier] of order)
      if(earlier>later&&arrivesFirst(ledgerGraph.edges[j],j,ledgerGraph.edges[k],k)) err("$.beats["+later+"].money_flow","shows a payment leaving an account before the payment it came from has arrived");
    const unseen=remaining.filter(Boolean);
    if(unseen.length) err("$.beats","show every ledger transfer once; missing "+unseen.join(", "));
  }
  const spokenOrClaimed=plan.beats.flatMap(b=>[b?.narration,...(Array.isArray(b?.data_claims)?b.data_claims:[])])
    .filter(text).flatMap(quantities);
  for (const fact of keyFacts) {
    if (!spokenOrClaimed.some(q=>q.n===fact.value && factKind(q)===fact.kind && (!fact.over||q.over))) {
      err("$.beats","retain source fact "+(fact.over?"more than ":"")+fact.value+
        (fact.kind==="count"?" (count)":" "+fact.kind)+" in narration or data_claims");
    }
  }
  const mins=metrics.narration_words/WORDS_PER_MINUTE;
  metrics.estimated_duration_seconds=+(mins*60).toFixed(2);
  if (mins) metrics.estimated_beats_per_minute=+(plan.beats.length/mins).toFixed(2);
  const target=plan.beats.length/mins;
  if (target<6 || target>10 || !Number.isFinite(target)) {
    const n=plan.beats.length;
    err("$.beats",PACING_ERROR_PREFIX+metrics.estimated_beats_per_minute+
      " beats/minute; require 6–10 ("+Math.ceil(n*WORDS_PER_MINUTE/10)+"–"+Math.floor(n*WORDS_PER_MINUTE/6)+" narration words for "+n+" beats)");
  }
  return result();
}

async function main() {
  if(process.argv.length!==4) throw new Error("Usage: node validate_plan.mjs <plan.json> <source.txt|csv|json>");
  const { readInput } = await import("./compile_plan.mjs");
  const source=await readInput(process.argv[3]);
  const result=validatePlan(JSON.parse(await readFile(process.argv[2],"utf8")),source);
  console.log(JSON.stringify(result,null,2));
  if(!result.valid) process.exitCode=1;
}

if(process.argv[1] && import.meta.url===pathToFileURL(resolve(process.argv[1])).href) {
  main().catch(e=>{ console.error(e.message); process.exitCode=1; });
}
