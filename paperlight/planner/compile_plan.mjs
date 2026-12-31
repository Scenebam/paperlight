import { misnumbered, missingPictures, openLibrary, passedOver } from "./library.mjs";
import { readFile, writeFile } from "node:fs/promises";
import { extname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { MOODS, spelledNumbers, exactCue, pointDataset, salientFacts, usdCue, validatePlan, words } from "./validate_plan.mjs";
import { assemblePlan, pictureCount, stageMaterial, stagePrompt, watchSilently } from "./stage.mjs";
import { ledgerFacts, writeStory } from "./story.mjs";

const MODEL = process.env.PLANNER_MODEL?.trim() || "local";
const THINKS = process.env.PLANNER_MODEL_THINKS === "1";
/** A model on our own card is slow, so one reply may take this many milliseconds. */
const PATIENCE = 900_000;
const LEDGER_FIELDS = ["from","to","amount_usd","timestamp","label"];
const MAX_BYTES = 650_000;
const MAX_TRANSFERS = 24;
const MAX_STAGINGS = 5;
/** At this share of main events understood in silence, another staging call costs more than it improves. */
const CLEAR = .7;
const MEDIA = ["photo","engraving","painted"];
const record = x => x !== null && typeof x === "object" && !Array.isArray(x);
const nonempty = x => typeof x === "string" && !!x.trim();
function mapBrief(script) {
  if (!script) return null;
  if (/\b(?:mapped|plotted) [^.!?\n]{0,90}\b(?:by address|by street address|on a street map)\b/i.test(script)) {
    return "Route required: orient from the named neighborhood or city to the focal street or site. This is map orientation, not a claim that anyone walked that route.";
  }
  if (/\bacross (?:an ocean|the (?:Atlantic|Pacific|Indian) Ocean)\b/i.test(script)) {
    return "Route required: give the crossing a physical geography. Use two real opposite shores as explicitly illustrative anchors if actual endpoints are not in the script.";
  }
  return null;
}

export function parseCsv(raw) {
  const lines=[]; let row=[], cell="", quoted=false, closed=false;
  const field=()=>{ row.push(cell); cell=""; closed=false; };
  const finish=()=>{ field(); if(row.some(x=>x.trim())) lines.push(row); row=[]; };
  for(let i=0;i<raw.length;i++) {
    const c=raw[i];
    if(quoted) {
      if(c!=='"') cell+=c;
      else if(raw[i+1]==='"') { cell+='"'; i++; }
      else { quoted=false; closed=true; }
    } else if(c===",") field();
    else if(c==="\r" || c==="\n") { finish(); if(c==="\r"&&raw[i+1]==="\n") i++; }
    else if(closed) throw new Error("Unexpected text after a quoted CSV field");
    else if(c==='"') {
      if(cell) throw new Error("Unexpected quote in an unquoted CSV field");
      quoted=true;
    } else cell+=c;
  }
  if(quoted) throw new Error("Unclosed quoted CSV field");
  if(cell||row.length||closed) finish();
  if(lines.length<2) throw new Error("CSV must contain a header and at least one data row");
  const header=lines.shift().map(s=>s.trim());
  if(header.some(h=>!h) || new Set(header).size!==header.length) throw new Error("CSV headers must be nonempty and unique");
  return lines.map((r,i)=>{
    if(r.length!==header.length) throw new Error("CSV record "+(i+2)+" has "+r.length+" fields; expected "+header.length);
    return Object.fromEntries(header.map((h,j)=>[h,r[j]]));
  });
}

function cents(input) {
  const decimal=String(input).trim();
  if(!/^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$/.test(decimal)) return null;
  const [d,c=""]=decimal.replaceAll(",","").split(".");
  const n=Number(d)*100+Number(c.padEnd(2,"0"));
  return Number.isSafeInteger(n)&&n>0 ? n : null;
}
const dollars = n => n/100;

export function analyzeLedger(rows) {
  if(!Array.isArray(rows)||!rows.length) throw new Error("Ledger must contain at least one row");
  const transactions=rows.map((r,i)=>{
    const fail=message=>{throw new Error("Ledger row "+(i+1)+": "+message);};
    if(!record(r)||!nonempty(r.from)||!nonempty(r.to)||r.from.trim()===r.to.trim()) fail("from and to must be different nonempty entity names");
    const amount=cents(r.amount_usd);
    if(amount===null) fail("amount_usd must be positive USD with at most two decimal places");
    const when=Date.parse(r.timestamp);
    if(typeof r.timestamp!=="string" || !/^\d{4}-\d{2}-\d{2}T.*(?:Z|[+-]\d{2}:\d{2})$/i.test(r.timestamp) || !Number.isFinite(when)) {
      fail("timestamp must be ISO 8601 with a timezone");
    }
    return { id:"tx-"+(i+1), from:r.from.trim(), to:r.to.trim(), amount, when, timestamp:new Date(when).toISOString(), label:nonempty(r.label)?r.label.trim():"" };
  }).sort((a,b)=>a.when-b.when);
  const gross=transactions.reduce((n,r)=>n+r.amount,0);
  if(!Number.isSafeInteger(gross)) throw new Error("Ledger gross USD outflow exceeds safe integer cents");
  const totals=new Map(), outgoing=new Map(), incoming=new Map();
  const entity=name=>{
    if(!totals.has(name)) totals.set(name,{ entity:name, in:0, out:0, count:0 });
    return totals.get(name);
  };
  for(const row of transactions) {
    entity(row.from).out+=row.amount; entity(row.from).count++;
    entity(row.to).in+=row.amount; entity(row.to).count++;
    if(!outgoing.has(row.from)) outgoing.set(row.from,[]);
    if(!incoming.has(row.to)) incoming.set(row.to,[]);
    outgoing.get(row.from).push(row); incoming.get(row.to).push(row);
  }
  const small=transactions.filter(r=>new Set(outgoing.get(r.from).map(row=>row.to)).size>1&&BigInt(r.amount)*50n<BigInt(gross)&&totals.get(r.to).count===1);
  const dust=new Set(small.map(r=>r.id));
  const graph=buildLedgerGraph(transactions.filter(r=>!dust.has(r.id)),small,totals);
  if(graph.edges.length>MAX_TRANSFERS) throw new Error("A film can show at most "+MAX_TRANSFERS+" transfers; split this ledger into excerpts");
  const ledgerAmounts=[...new Set([...transactions.map(r=>dollars(r.amount)),...[...totals.values()].flatMap(r=>[dollars(r.in),dollars(r.out)]),
    ...graph.nodes.map(n=>n.value),...graph.edges.map(e=>e.value),...ledgerFacts(graph).amounts])].filter(x=>x>0);
  return { ledgerAmounts, ledgerGraph:graph };
}

const usdDisplay = amount => "$"+new Intl.NumberFormat("en-US",{maximumFractionDigits:2}).format(amount);

function buildLedgerGraph(rows,small,totals) {
  const nodes=[], ids=new Map();
  const node=(key,label,total)=>{
    if(!ids.has(key)) {
      const value=dollars(total);
      ids.set(key,"n"+(nodes.length+1));
      nodes.push({id:ids.get(key),label,value,display:usdDisplay(value)});
    }
    return ids.get(key);
  };
  const account=name=>node("account:"+name,name,totals.get(name).in||totals.get(name).out);
  const buckets=Map.groupBy(small,row=>row.from);
  const moves=[...rows,...[...buckets].map(([from,group])=>({from,group,when:group[0].when,amount:group.reduce((n,r)=>n+r.amount,0),label:[...new Set(group.map(r=>r.label))].join("; ")}))]
    .sort((a,b)=>a.when-b.when);
  const edges=moves.map(({from,to,amount,when,label,group})=>{
    const sender=account(from), receiver=group?node("small:"+from,"Other small transfers",amount):account(to), value=dollars(amount);
    const target=to??"";
    const carrier=group||/\b(?:cash|cash-out)\b/i.test(target)?"banknotes":
      /\b(?:deposit|escrow|dealership)\b/i.test(target)?"bank slip":
      /\b(?:wallet|mixer|bridge|exchange)\b/i.test(from+" "+target)?"ledger slip":
        /\b(?:vendor|consulting|advisory)\b/i.test(target)?"check":"wire slip";
    return Object.freeze({from:sender,to:receiver,value,display:usdDisplay(value),carrier,when,note:label,
      ...(group?{count:group.length,recipients:group.map(r=>r.to)}:{})});
  });
  return Object.freeze({currency:"USD",edges:Object.freeze(edges),nodes:Object.freeze(nodes.map(n=>Object.freeze({...n,role:
    !edges.some(e=>e.from===n.id)?"destination":!edges.some(e=>e.to===n.id)?"source":/\bmix(?:er|ing)\b/i.test(n.label)?"mixer":
      /\bshell\b/i.test(n.label)?"shell":/\bexchange\b/i.test(n.label)?"exchange":"intermediary"})))});
}

/** The narration is final, so a cue that misquotes it moves to the closest words that are really there. */
export function repairCue(narration,cue,...anchors) {
  if(!nonempty(narration)) return cue;
  for (const phrase of [cue,...anchors]) {
    if (typeof phrase!=="string") continue;
    const clean=phrase.trim().replace(/[.,;:!?]+$/u,"");
    if (exactCue(narration,clean)) return clean;
  }
  const spoken=typeof cue==="string"?cue.trim().split(/\s+/):[];
  for(let size=spoken.length-1;size>1;size--) for(let i=0;i+size<=spoken.length;i++) {
    const run=spoken.slice(i,i+size).join(" ").replace(/^[^\p{L}\p{N}$]+|[^\p{L}\p{N}%]+$/gu,"");
    if(exactCue(narration,run)) return run;
  }
  const word=spoken.map(w=>w.replace(/[^\p{L}\p{N}$%]/gu,"")).filter(w=>w.length>4&&exactCue(narration,w)).sort((a,b)=>b.length-a.length)[0];
  return word??narration.trim().split(/\s+/).slice(0,3).join(" ").replace(/[^\p{L}\p{N}%]+$/u,"");
}

export function materializePlan(plan,source) {
  if (!Array.isArray(plan?.beats)) return plan;
  for (const b of plan.beats) {
    if (!record(b)) continue;
    if(!MOODS.includes(b.mood)) b.mood="calm";
    if(b.shot==="cluster"&&source.points&&record(b.points)) {
      const prior=b.points, {places,near,source:credit}=source.points;
      b.points=Object.hasOwn(prior,"same_as")?{same_as:prior.same_as,near:{lat:near.lat,lon:near.lon}}:
        {places,source:credit,cue:prior.cue,near:{...near,cue:prior.near?.cue}};
    }
    const assets=Array.isArray(b.assets)?b.assets:[];
    for(const asset of assets) {
      if(!record(asset)) continue;
      if(nonempty(asset.poses)) asset.poses=[asset.poses];
      if(Array.isArray(asset.poses)) asset.poses=asset.poses.filter(nonempty).slice(0,3).map(pose=>pose.trim().split(/(?<=[.!?])\s+/)[0]);
      if(asset.poses_play!=="once"||!asset.poses?.length) delete asset.poses_play;
      if(Object.hasOwn(asset,"medium")&&!MEDIA.includes(asset.medium)) asset.medium="engraving";
      if(asset.poses===null||(Array.isArray(asset.poses)&&!asset.poses.length)) delete asset.poses;
      if(asset.motion===null) delete asset.motion;
    }
    for (const f of [b.headline,...(Array.isArray(b.geo_route?.stops)?b.geo_route.stops:[]),
      ...(Array.isArray(b.scale?.items)?b.scale.items:[]),b.closer,...(b.points?.same_as?[]:[b.points,b.points?.near]),...(!source.ledgerGraph&&Array.isArray(b.money_flow?.edges)?b.money_flow.edges:[]),...assets]) {
      if (record(f)) f.cue=repairCue(b.narration,f.cue,f.place,f.label,f.text,usdCue(b.narration,f.value));
    }
    const docLines=assets.flatMap(a=>a?.kind==="document"&&Array.isArray(a.document?.lines)?[a.document.title,...a.document.lines]:[]);
    if (docLines.some(line=>nonempty(line)&&!source.corpus.toLowerCase().includes(line.toLowerCase())) &&
        Array.isArray(b.data_claims)&&!b.data_claims.some(c=>typeof c==="string"&&/\billustrative\b/i.test(c))) {
      b.data_claims.push("The document shown is illustrative, not a facsimile.");
    }
  }
  return plan;
}

export async function readInput(path) {
  const extension=extname(path).toLowerCase();
  if(![".txt",".csv",".json"].includes(extension)) throw new Error("Input must be .txt, .csv, or .json");
  const bytes=await readFile(path);
  if(bytes.length>MAX_BYTES) throw new Error("Input exceeds "+MAX_BYTES+" bytes");
  const corpus=bytes.toString("utf8").replace(/^\uFEFF/,"").trim();
  if(!corpus) throw new Error("Input is empty");
  const spelled=spelledNumbers(corpus).filter(n=>n>=10), evidence_text=corpus+(spelled.length?"\n"+spelled.join("\n"):"");
  if(extension===".txt") return { sourceType:"plain_script", corpus:evidence_text, keyFacts:salientFacts(corpus),
    mapBrief:mapBrief(corpus), prompt:{ script:corpus, input_word_count:words(corpus) } };
  const data=extension===".csv"?parseCsv(corpus):JSON.parse(corpus);
  if((!record(data)&&!Array.isArray(data))||!Object.keys(data).length) throw new Error("Structured input must be a nonempty object or array");
  const script=record(data)&&nonempty(data.script)?data.script.trim():null;
  const sourceType=script&&Object.keys(data).some(k=>k!=="script")?"hybrid":"structured_data";
  const points=record(data)?data.points:undefined;
  if(points!==undefined&&!pointDataset(points)) throw new Error("Input points require published source credit, nonempty [latitude, longitude, count] places, and a near location");
  const array=Array.isArray(data)?data:
    ["transactions","ledger","rows","evidence"].map(k=>data[k]).find(Array.isArray);
  const explicitLedger=record(data)&&(Object.hasOwn(data,"transactions")||Object.hasOwn(data,"ledger"));
  const inferredLedger=array?.some(r=>record(r)&&Object.hasOwn(r,"amount_usd")&&
    LEDGER_FIELDS.slice(0,4).filter(k=>Object.hasOwn(r,k)).length>=2);
  if(explicitLedger||inferredLedger) {
    const {ledgerAmounts,ledgerGraph}=analyzeLedger(array);
    const context=Array.isArray(data)?{}:Object.fromEntries(Object.entries(data).filter(([k,v])=>v!==array&&k!=="script"&&k!=="points"));
    return {sourceType,corpus,ledgerAmounts,ledgerGraph,keyFacts:salientFacts(script),mapBrief:mapBrief(script),prompt:{...(script?{script}:{}),context}};
  }
  if(points) {
    const evidence=Object.fromEntries(Object.entries(data).filter(([key])=>key!=="points"&&key!=="script"));
    return {sourceType,corpus,points,keyFacts:salientFacts(script),mapBrief:mapBrief(script),
      prompt:{...(script?{script}:{}),evidence,published_cluster:{source:points.source,near_label:points.near.place,location_count:points.places.length}}};
  }
  return {sourceType,corpus,mapBrief:mapBrief(script),prompt:{evidence:data}};
}

/** The model we run ourselves, behind an OpenAI-style address. There is no default and no key, so nothing here can reach a paid service unasked. */
function ownModel(usage) {
  const base=process.env.PLANNER_MODEL_URL?.trim().replace(/\/+$/,"");
  if(!base) throw new Error("Set PLANNER_MODEL_URL to the address of the model we run ourselves; the planner has no default model");
  return async (stage,system,input,{room=9000,text=false,think=true}={})=>{
    const began=performance.now(), messages=[{role:"system",content:system},...(typeof input==="string"?[{role:"user",content:input}]:input)];
    let reply, body;
    try {
      reply=await fetch(base+"/v1/chat/completions",{method:"POST",redirect:"error",signal:AbortSignal.timeout(PATIENCE),headers:{"content-type":"application/json"},
        body:JSON.stringify({model:MODEL,max_tokens:room,messages,chat_template_kwargs:{enable_thinking:think&&THINKS},...(text?{}:{response_format:{type:"json_object"}})})});
      if(reply.ok) body=await reply.json();
    } catch { return {errors:[{path:"$",message:"The planner's model did not answer"}]}; }
    if(!reply.ok) {
      if(reply.status===429||reply.status>=500) return {errors:[{path:"$",message:"The planner's model answered HTTP "+reply.status}]};
      throw new Error(stage+": the planner's model answered HTTP "+reply.status);
    }
    const said=body.choices?.[0]??{}, raw=(said.message?.content??"").replace(/^[\s\S]*<\/think>/,"");
    usage.push({stage,seconds:+((performance.now()-began)/1000).toFixed(1),input_tokens:body.usage?.prompt_tokens??0,output_tokens:body.usage?.completion_tokens??0});
    if(text) return {data:raw};
    try { return {data:JSON.parse(raw.slice(raw.indexOf("{"),raw.lastIndexOf("}")+1))}; }
    catch { return {errors:[{path:"$",message:said.finish_reason==="length"?"Response ran out of tokens before finishing the JSON":"Response was not a complete JSON object"}]}; }
  };
}

export async function compilePlan(source,{usage=[],request=ownModel(usage)}={}) {
  const graph=source.ledgerGraph;
  const finish=extra=>({usage,model_seconds:+usage.reduce((n,u)=>n+u.seconds,0).toFixed(1),...extra});
  let told;
  try { told=await writeStory({request,source}); }
  catch(error) { throw Object.assign(error,finish({failures:error.log??[]})); }
  const {story,stages,log}=told, failures=[], system=stagePrompt(!!source.ledgerGraph,!!source.points,source.library?.list), material=stageMaterial(story,stages,source);
  const art={cast:{},accounts:{},scenes:{}};
  let plan, checked, best, ask=material;
  for(let attempt=0;attempt<MAX_STAGINGS;attempt++) {
    const {data,errors}=await request("stage",system,ask,{room:14000,effort:"low",think:!attempt});
    if(errors) { failures.push({stage:"stage",errors}); continue; }
    if(record(data.world)) art.world=data.world;
    if(Array.isArray(data.wanted)) art.wanted=data.wanted.filter(w=>typeof w?.picture==="string").slice(0,3);
    for(const part of ["cast","accounts","scenes"]) if(record(data[part])) Object.assign(art[part],data[part]);
    plan=materializePlan(assemblePlan(story,stages,structuredClone(art),source,usdDisplay),source);
    checked=validatePlan(plan,source);
    const stray=graph?story.scenes.flatMap((_,i)=>!stages[i]&&art.scenes[i+1]?.shot==="flow"?[i]:[]):[];
    let notes=checked.errors.map(e=>({where:e.path.replace(/^\$\.?/,"").replace(/beats\[(\d+)\]/,(_,i)=>"part "+(Number(i)+1)),problem:e.message}));
    const inUse=new Set(Object.values(art.scenes).flatMap(x=>[...(Array.isArray(x?.assets)?x.assets.map(a=>a?.cast):[]),...(Array.isArray(x?.money_flow?.nodes)?x.money_flow.nodes:[]).map(n=>n?.cast)]).concat(Object.values(art.accounts).map(a=>a?.cast)));
    const used=Object.fromEntries(Object.entries(art.cast).filter(([name])=>inUse.has(name)));
    const mixed=misnumbered(used,source.library,art.scenes,{closed:!graph});
    if(mixed.length) { notes.unshift(...mixed); checked={...checked,valid:false,errors:[...checked.errors,...mixed.map(m=>({path:"$."+m.where,message:m.problem}))]}; }
    const strangers=[...new Set(Object.values(art.scenes).flatMap(x=>Array.isArray(x?.assets)?x.assets:[]).map(a=>a?.cast).filter(name=>name&&!art.cast[name]))];
    if(strangers.length) notes.unshift({where:"cast",problem:"these are used but never described; add them to cast, or use a member that is there: "+strangers.join(", ")});
    if(graph) notes=notes.filter(e=>!/^part (\d+)/.test(e.where)||!stray.includes(Number(/^part (\d+)/.exec(e.where)[1])-1)).concat(stray.map(i=>({where:"part "+(i+1),problem:"no payment moves in this part, so it cannot be a flow; stage it as a hero or collage with cast members"})));
    if(checked.valid) {
      const seen=await watchSilently(request,plan);
      if(best) { if((seen.understood??0)>(best.seen.understood??0)) best={plan,checked,seen,cast:structuredClone(art.cast)}; break; }
      best={plan,checked,seen,cast:structuredClone(art.cast)};
      if(!best.seen.missed.length||best.seen.understood>=CLEAR) break;
      notes=best.seen.missed.map(({scene,show,...note})=>({where:"part "+scene,...note,...(source.library?{}:{show})}));
      notes.push(...passedOver(plan,source.library));
      failures.push({stage:"watch",...best.seen});
    } else {
      failures.push({stage:"stage",errors:checked.errors});
      if(best) break;
    }
    // What was wrong twice is left out, because the film still stands without it.
    if(failures.length>1&&!best) for(const {path} of checked.errors) {
      const [,i,what]=/^\$\.beats\[(\d+)\]\.(headline|scale|geo_route)/.exec(path)??[], scene=what&&art.scenes[Number(i)+1];
      if(scene) { delete scene[what]; if(what!=="headline") scene.shot="collage"; }
    }
    ask=material+"\n\nStaged so far:\n"+JSON.stringify(art)+"\n\nPut these right. Reply in the same JSON shape with only what changes: whole parts"+(source.ledgerGraph?", accounts":"")+" and cast members. Keep the world and everybody's look."+(source.library?" A picture cannot be made to show anything new: use different or further listed pictures, a headline or a route, and let \"seen\" say only what those pictures show. Leave a part out of your reply if nothing listed would show it better.":"")+"\n"+JSON.stringify(notes);
  }
  if(best) return finish({plan:best.plan,checked:best.checked,watched:best.seen,pictures:pictureCount(best.plan),missing_pictures:missingPictures(best.plan),wanted_pictures:art.wanted??[],loose_pictures:Object.entries(best.cast).filter(([,m])=>m?.loose).map(([cast,m])=>({cast,shows:source.library?.pictures.get(m.library)?.subject,misses:m.loose})),attempts:failures.length+1,failures,story:log});
  throw Object.assign(new Error("Pictures failed validation after "+MAX_STAGINGS+" attempts:\n"+JSON.stringify(failures.at(-1),null,2)),finish({candidate:plan,failures,story:log}));
}

if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href) {
  try {
    const keepInvalid=process.argv[4]==="--keep-invalid";
    if(process.argv.length!==(keepInvalid?5:4)||extname(process.argv[3]).toLowerCase()!==".json") {
      throw new Error("Usage: node compile_plan.mjs <input.txt|csv|json> <out.json> [--keep-invalid]");
    }
    const input=resolve(process.argv[2]), out=resolve(process.argv[3]);
    if(input===out) throw new Error("Output may not overwrite the input");
    const source=await readInput(input);
    source.library=await openLibrary(source.corpus);
    const t=performance.now();
    let outcome;
    try { outcome=await compilePlan(source); }
    catch(error) {
      if(!keepInvalid) throw error;
      outcome={plan:error.candidate,checked:error.candidate?validatePlan(error.candidate,source):{valid:false,errors:[{path:"$",message:error.message}]},
        failures:error.failures,story:error.story??error.log,usage:error.usage,model_seconds:error.model_seconds};
      process.exitCode=1;
    }
    const {plan,checked,...run}=outcome;
    if(plan) await writeFile(out,JSON.stringify(plan,null,2)+"\n");
    console.log(JSON.stringify({plan:plan?out:null,model:MODEL,seconds:+((performance.now()-t)/1000).toFixed(3),...checked,...run},null,2));
  } catch(e) { console.error(e.message); process.exitCode=1; }
}
