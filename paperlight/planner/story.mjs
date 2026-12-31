import { READER, READINGS, TELLINGS, WRITER } from "./voice.mjs";
import { arrivesFirst, dustBucket, exactCue, factKind, quantities, usdCents, words, spelledNumbers } from "./validate_plan.mjs";

const MAX_ACCOUNTS=4;
const MAX_EDITS=4;
const MAX_TRIES=3;
const MAX_PLACINGS=4;
const record=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const nonempty=x=>typeof x==="string"&&!!x.trim();
const usd=n=>"$"+new Intl.NumberFormat("en-US",{maximumFractionDigits:2}).format(n);
const spoken=({value,kind})=>kind==="USD"?"$"+(value>=1e6&&Number.isInteger(value/1e4)?value/1e6+" million":new Intl.NumberFormat("en-US").format(value)):
  kind==="count"?new Intl.NumberFormat("en-US").format(value):kind==="year"?String(value):value+" "+kind+(["percent"].includes(kind)||value===1?"":"s");
const share=(part,whole)=>+(part/whole*100).toFixed(1)+"%";
const sum=items=>items.reduce((n,item)=>n+usdCents(item.value),0)/100;

function elapsed(ms) {
  const minutes=Math.round(ms/60000);
  if(minutes<120) return minutes+(minutes===1?" minute":" minutes");
  const hours=ms/3600000;
  return hours<48?+hours.toFixed(1)+" hours":+(hours/24).toFixed(1)+" days";
}

/** States what the ledger shows in sentences, so the writer reasons about events and not columns. */
export function ledgerFacts(graph) {
  const {nodes,edges}=graph, label=new Map(nodes.map(n=>[n.id,n.label]));
  const observations=[], amounts=[];
  const reach=(from,to,seen=new Set())=>from===to||(!seen.has(from)&&(seen.add(from),
    edges.some(e=>e.from===from&&reach(e.to,to,seen))));
  for(const node of nodes) {
    if(dustBucket(node.label)) continue;
    const incoming=edges.filter(e=>e.to===node.id), outgoing=edges.filter(e=>e.from===node.id);
    const received=sum(incoming), sent=sum(outgoing);
    if(incoming.length>1) {
      amounts.push(received);
      observations.push(`${node.label} received ${incoming.length} payments, ${usd(received)} in total, from ${[...new Set(incoming.map(e=>label.get(e.from)))].join(", ")}.`);
    }
    if(outgoing.length>1) {
      amounts.push(sent);
      observations.push(`${node.label} divided ${usd(sent)}: ${outgoing.map(e=>`${share(e.value,sent)} to ${dustBucket(label.get(e.to))?`${e.count} small payments`:label.get(e.to)}`).join("; ")}.`);
    }
    if(incoming.length&&outgoing.length) {
      const kept=(usdCents(received)-usdCents(sent))/100;
      if(kept>0) { amounts.push(kept); observations.push(`${node.label} received ${usd(received)} and sent ${usd(sent)}. The other ${usd(kept)} has no outgoing payment in this ledger.`); }
      else if(kept===0) observations.push(`${node.label} sent on exactly what it received; nothing is recorded as staying there.`);
      const last=Math.max(...incoming.map(e=>e.when)), next=outgoing.filter(e=>e.when>=last).map(e=>e.when);
      if(next.length) observations.push(`${elapsed(Math.min(...next)-last)} passed between the last payment into ${node.label} and the next one out.`);
    }
    if(incoming.length&&!outgoing.length) observations.push(`${node.label} is where this ledger loses sight of ${usd(received)}; no later payment from it is recorded.`);
  }
  for(const e of edges) if(reach(e.to,e.from)) observations.push(`${label.get(e.from)} paid ${label.get(e.to)}, and money later or earlier moved the other way through the same accounts: this is part of a loop.`);
  const times=edges.map(e=>e.when);
  observations.push(`The whole ledger spans ${elapsed(Math.max(...times)-Math.min(...times))}.`);
  return {amounts,evidence:{
    transfers:edges.map((e,i)=>({id:"t"+(i+1),time:new Date(e.when).toISOString().slice(0,16).replace("T"," ")+" UTC",from:label.get(e.from),
      to:e.count?`${e.count} small payments shown on screen as one: ${e.recipients.join(", ")}`:label.get(e.to),amount:usd(e.value),ledger_note:e.note})),
    observations,
  }};
}

/** Turns the transfers each scene shows into exact graphs. Never touches a word of narration. */
export function stageTransfers(scenes,graph) {
  const errors=[], shown=new Map(), stages=[];
  const nodes=new Map(graph.nodes.map(n=>[n.id,n]));
  scenes.forEach((scene,i)=>{
    const ids=Array.isArray(scene?.transfers)?scene.transfers:[], fail=message=>errors.push({scene:i+1,problem:message});
    if(!ids.length) { stages.push(null); return; }
    const indexes=[...new Set(ids)].map(id=>/^t\d+$/.test(id)?Number(id.slice(1))-1:-1).sort((a,b)=>a-b);
    if(indexes.some(j=>!graph.edges[j])) { fail("transfers must be ids from the evidence"); stages.push(null); return; }
    for(const j of indexes) {
      if(shown.has(j)) fail(`t${j+1} is already shown in scene ${shown.get(j)+1}; show each transfer once`);
      else shown.set(j,i);
    }
    const edges=indexes.map(j=>graph.edges[j]), accounts=[...new Set(edges.flatMap(e=>[e.from,e.to]))];
    if(accounts.length>MAX_ACCOUNTS) fail(`these transfers involve ${accounts.length} accounts; one part holds at most ${MAX_ACCOUNTS}, so spread them over neighbouring parts`);
    const joined=new Set([accounts[0]]);
    for(const _ of accounts) for(const e of edges) if(joined.has(e.from)||joined.has(e.to)) { joined.add(e.from); joined.add(e.to); }
    if(joined.size!==accounts.length) fail("these transfers do not touch each other; a scene's transfers must share accounts");
    const left=new Set(accounts);
    for(let step;left.size&&(step=[...left].filter(id=>!edges.some(e=>e.to===id&&left.has(e.from)))).length;) step.forEach(id=>left.delete(id));
    if(left.size) fail("these transfers form a closed loop; put the payment that closes it in a later scene");
    stages.push(Object.freeze({currency:graph.currency,edges:Object.freeze(edges.map(({from,to,value,display,carrier})=>Object.freeze({from,to,value,display,carrier}))),
      nodes:Object.freeze(accounts.map(id=>Object.freeze({...nodes.get(id),role:!edges.some(e=>e.to===id)?"source":!edges.some(e=>e.from===id)?"destination":nodes.get(id).role})))}));
  });
  const missing=graph.edges.map((_,j)=>j).filter(j=>!shown.has(j));
  if(missing.length) errors.push({problem:`No scene shows ${missing.map(j=>"t"+(j+1)).join(", ")}. Add each to the transfers of a scene where it fits; it does not have to be spoken.`});
  graph.edges.forEach((e,j)=>graph.edges.forEach((f,k)=>{
    if(arrivesFirst(e,j,f,k)&&shown.get(j)>shown.get(k)) errors.push({scene:shown.get(k)+1,problem:`t${k+1} leaves an account before t${j+1} has arrived in it; show t${j+1} in the same scene or an earlier one`});
  }));
  return {stages,errors};
}

/** Every phrase that could name this payment, best first: its amount, then who it reached, then who sent it. */
function mentions(narration,edge,label) {
  const found=quantities(narration).filter(q=>q.dollar&&q.n===edge.value).map(q=>q.at);
  for(const name of [label.get(edge.to),label.get(edge.from)]) for(const term of [name,...name.split(/\s+/).filter(w=>w.length>3)]) {
    const hit=new RegExp("(?<![\\p{L}\\p{N}])"+term.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")+"(?![\\p{L}\\p{N}])","iu").exec(narration);
    if(hit) found.push(hit.index);
  }
  return found;
}
const phraseAt=(narration,at)=>/^\S+(?:\s+\S+){0,2}/.exec(narration.slice(at))[0].replace(/[^\p{L}\p{N}%]+$/u,"");
const contradicts=(cue,edge)=>quantities(cue).some(q=>q.dollar&&q.n!==edge.value);

/** Times arrows to the locked narration. Payments spoken of together share a cue; the film lands them one after another. */
export function cueTransfers(narration,stage,hints=[]) {
  const label=new Map(stage.nodes.map(n=>[n.id,n.label]));
  let floor=0, last;
  return stage.edges.map((edge,i)=>{
    const hint=typeof hints[i]==="string"?hints[i].trim().replace(/[.,;:!?]+$/u,""):"";
    const at=hint?narration.toLowerCase().indexOf(hint.toLowerCase()):-1;
    let cue=exactCue(narration,hint)&&at>=floor&&!contradicts(hint,edge)?hint:undefined;
    if(!cue) {
      const spot=mentions(narration,edge,label).find(p=>p>=floor&&!contradicts(phraseAt(narration,p),edge));
      cue=spot===undefined?last??phraseAt(narration,0):phraseAt(narration,spot);
    }
    floor=Math.max(floor,narration.toLowerCase().indexOf(cue.toLowerCase()));
    return last=cue;
  });
}

const CHECK=`You check what a film says against its evidence. You do not judge style. Report only real errors: an amount, date, duration, count, name, order of events or direction that differs from the evidence; an event, belief, motive, purpose, crime, relationship, ownership, purchase, delivery physical detail, or kind of person, firm or place (a "bank", a "warehouse") stated as fact that the evidence does not give; something called missing or unknown that the evidence does give; a wrong explanation of how something works. Read every "because", "so", "since", "which is why", "led to" and "after" on its own: if the evidence does not itself give that cause, result or order, it is a serious error, even when both halves are true.
These are fine and must not be reported: plain rewording, calling an account by what it is, right arithmetic, comparisons and imagined everyday pictures that are clearly not claims about the case, hedged words ("could", "might", "seems"), correct general knowledge, a dry aside, saying what is not known or who might know it, calling the case invented when the evidence says fictional.
For each one say whether it is serious: true when a listener would go away believing something false about what happened, who did it or how much; false when it is a shade of emphasis. An invented detail about a real person, such as what they felt, expected, were still doing or did next, is always serious, however small.
First go through every part and write down each thing it states as fact, however small: who, what, how much, when, where, why, and what was or was not done. Beside it copy the words of the evidence that give it, exactly, 3 to 12 words. Write "none" if no words give it, and "aside" only for a comparison, an imagined picture or a remark that claims nothing about the case.
Return only JSON: {"claims":[[1,"words from the part","words from the evidence"],[1,"words from the part","none"]],"errors":[{"part":1,"quote":"exact words","problem":"what the evidence supports instead","serious":true}]}. An empty errors array is the right answer when there are none.`;
const plainWords=s=>String(s??"").toLowerCase().match(/[\p{L}\p{N}]+/gu)??[];
/** What a part states as fact without words in the evidence to show for it. The checker has to copy those words, and here they are looked up. */
export function unsupported(claims,evidence,parts) {
  const all=plainWords(evidence), known=new Set(all), run=` ${all.join(" ")} `;
  const copiedFrom=w=>w.filter(x=>known.has(x)).length>=w.length*.8&&(w.length<3?run.includes(` ${w.join(" ")} `):w.some((_,i)=>i+3<=w.length&&run.includes(` ${w.slice(i,i+3).join(" ")} `)));
  return (Array.isArray(claims)?claims:[]).flatMap(c=>{
    if(!Array.isArray(c)||!parts[Number(c[0])-1]) return [];
    const [part,said,given]=c, copied=plainWords(given);
    if(copied.join()==="aside"||(copied.join()!=="none"&&copied.length&&copiedFrom(copied))) return [];
    const quote=parts[part-1].toLowerCase().includes(String(said).toLowerCase())?{quote:said}:{};
    return [{part:Number(part),...quote,problem:`nothing in the evidence says "${said}"`,serious:true}];
  });
}

const CAUSE=/\b(?:because|which is why|that(?:['’]s| is) why|led to|as a result|therefore|due to|caused)\b/i;
const SMALL=new Set("that this with from they them were have been into over there their then when what which would could about only just more than still every each some very being after before other".split(" "));
const gist=s=>new Set(plainWords(s).filter(w=>w.length>3&&!SMALL.has(w)).map(w=>w.slice(0,5)));
const shares=(a,b)=>[...a].some(w=>b.has(w));
/** Reasons the script does not give. One stands only if a sentence of the script gives a cause and speaks of both halves. */
export function inventedReasons(parts,script) {
  const given=sentencesOf(script??""), reasons=given.flatMap((s,i)=>CAUSE.test(s)||/^so\b|, so\b(?! (?:far|many|much|that)\b)/i.test(s)?[gist((/\b(?:because|due to)\b/i.test(s)||!CAUSE.test(s)&&!/^so\b/i.test(s)?"":(given[i-1]??"")+" ")+s)]:[]);
  return parts.flatMap((part,i)=>sentencesOf(part).flatMap(said=>{
    const at=CAUSE.exec(said);
    if(!at) return [];
    const [a,b]=[gist(said.slice(0,at.index)),gist(said.slice(at.index+at[0].length))];
    if(reasons.some(r=>(!a.size||shares(a,r))&&(!b.size||shares(b,r)))) return [];
    return [{part:i+1,quote:said,problem:`the script does not give this reason ("${at[0]}"); say the two things without joining them as cause and result`,serious:true}];
  }));
}

const PLACE=`A narration is spoken over a table where paper figures pass money to each other. Decide during which part each payment travels across the table: the part that talks about it, or about what it led to. A part that imagines something, compares, asks or says what is unknown has none. Keep the payments in order from the first part to the last. Every payment goes to exactly one part. Payments in the same part must touch each other, involve at most ${MAX_ACCOUNTS} accounts between them and not close a circle. Leave at least two parts without payments when there are five parts or more.
Return only JSON: {"parts":{"2":["t1"],"3":["t2","t3"]}}`;

const SPELLED=/\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)[\s-]+(?:thousand|million|billion|dollars)\b(?![\s-]+dollar\b)/i;
const DIRECTION=/^(?:open|start|begin|end|close|finish) (?:on|with)\b/i;
const STOCK=/\b(?:follow the money|the trail (?:goes|runs|went) cold|raises? (?:more )?questions|only time will tell|here'?s the (?:thing|twist)|the (?:record|ledger) (?:shows|cannot|can't|does not|doesn't))\b/i;

const turns=pairs=>pairs.flatMap(([user,assistant])=>[{role:"user",content:user},{role:"assistant",content:assistant}]);
const listed=x=>Array.isArray(x)?x.filter(record):[];
const numbered=parts=>parts.map((part,i)=>`${i+1}. ${part}`).join("\n");

const NUMERAL="(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)";
const SPOKEN=new RegExp(`\\b${NUMERAL}(?:[\\s-]+(?:and\\s+)?(?:${NUMERAL}|hundred|thousand))*[\\s-]+(?:thousand(?:[\\s-]+(?:and\\s+)?(?:${NUMERAL}|hundred))*)(\\s+dollars)?\\b(?![\\s-]+dollar\\b)`,"gi");
/** Amounts the writer spelled out are put in digits here, so that never costs another call. */
export const digits=part=>part.replace(SPOKEN,(said,dollars)=>{ const [n,...more]=spelledNumbers(said); return n>=1000&&!more.length?(dollars?"$":"")+n.toLocaleString("en-US"):said; });

const sentencesOf=p=>p.split(/(?<=[.!?]["”’]?)(?<!\b(?:Mr|Mrs|Ms|Dr)\.|(?<!\p{Lu}[\p{L}’']*\s)\bSt\.)\s+/u);

/** One picture carries about 8 to 34 words, so long paragraphs part at a sentence and very short ones join a neighbour. */
export function toScenes(paragraphs) {
  paragraphs=paragraphs.map(digits);
  const split=p=>{
    const sentences=sentencesOf(p);
    if(sentences.length<2) return [p];
    let cut=1, best=Infinity;
    for(let i=1;i<sentences.length;i++) {
      const gap=Math.abs(words(sentences.slice(0,i).join(" "))-words(p)/2);
      if(gap<best) { best=gap; cut=i; }
    }
    const halves=[sentences.slice(0,cut).join(" "),sentences.slice(cut).join(" ")];
    return halves.every(h=>words(h)>=8)?halves:[p];
  };
  const parts=paragraphs.flatMap(p=>words(p)>30?split(p):[p]);
  for(let i=0;i<parts.length&&parts.length>1;i++) if(words(parts[i])<8) {
    const with_=i&&(i===parts.length-1||words(parts[i-1])<=words(parts[i+1]))?i-1:i;
    parts.splice(with_,2,parts[with_]+" "+parts[with_+1]);
    i=-1;
  }
  const total=parts.reduce((n,p)=>n+words(p),0);
  while(total/parts.length<15) {
    const at=parts.slice(1).map((p,i)=>[words(parts[i])+words(p),i]).sort((a,b)=>a[0]-b[0])[0];
    if(!at||at[0]>34) break;
    parts.splice(at[1],2,parts[at[1]]+" "+parts[at[1]+1]);
  }
  const spare=Math.ceil(total/24);
  while(parts.length<spare) {
    const at=parts.map((p,i)=>[words(p),i]).sort((a,b)=>b[0]-a[0]).map(([,i])=>i).find(i=>split(parts[i]).length>1);
    if(at===undefined) break;
    parts.splice(at,1,...split(parts[at]));
  }
  return parts;
}

/** Pictures change at least every ten seconds, so a slow telling is trimmed where it is longest. */
function paceProblems(parts,most=24) {
  const total=parts.reduce((n,p)=>n+words(p),0), spare=total-parts.length*most;
  if(spare<=0) return [];
  return parts.map((p,i)=>({part:i+1,n:words(p)})).sort((a,b)=>b.n-a.n).slice(0,Math.ceil(spare/8)).filter(p=>p.n>20)
    .map(({part,n})=>({part,problem:`${n} words is too slow for one picture; say it in at most ${Math.max(16,n-10)}, or as two full sentences of at least 8 words each`}));
}

/** A writer who keeps inventing gets the invented sentence taken out: that needs no call and can add nothing false. */
export function cutFalse(parts,errors) {
  const said=parts.map(sentencesOf), kept=[];
  for(const e of errors) {
    const at=Number(e.part)-1, quote=String(e.quote??"").toLowerCase().replace(/[.!?\s]+$/,"");
    const line=quote&&said[at]?said[at].findIndex(x=>x.toLowerCase().includes(quote)):-1;
    if(line<0) { if(said[at]) kept.push(e); } else said[at].splice(line,1);
  }
  const left=said.map(x=>x.join(" ")), alive=left.map((p,i)=>words(p)>=7||p===parts[i]);
  if(alive.filter(Boolean).length<4) return {parts,errors};
  const place=i=>alive.slice(0,i+1).filter(Boolean).length;
  return {parts:left.filter((_,i)=>alive[i]),errors:kept.filter(e=>alive[e.part-1]).map(e=>({...e,part:place(e.part-1)}))};
}

function parseTelling(text) {
  const blocks=(text??"").trim().split(/\n\s*\n/).map(b=>b.replace(/\s*\n\s*/g," ").trim()).filter(Boolean);
  if(blocks.length<4) return null;
  if(words(blocks[0])>9) blocks.unshift(blocks[0].split(/[,.;:]/)[0].split(/\s+/).slice(0,6).join(" "));
  return {title:blocks[0].replace(/^#+\s*|^\*+|\*+$/g,"").trim(),parts:toScenes(blocks.slice(1).map(b=>b.replace(/^\d+[.)]\s+/,"")))};
}

/** Rewritten parts by number, whether they come as the JSON asked for, as numbered lines, or as the whole telling again. */
export function parseRewrites(text) {
  const raw=text??"";
  try {
    const data=JSON.parse(raw.slice(raw.indexOf("{"),raw.lastIndexOf("}")+1));
    if(record(data)) return data;
  } catch { /* prose is read below */ }
  const lines=[...raw.matchAll(/^[\s"*#]*(?:part\s+)?(\d{1,2})[\s"*]*[.):][\s"*]*(\S.*?)["*,\s]*$/gim)];
  if(lines.length) return Object.fromEntries(lines.map(([,n,said])=>[n,said]));
  const whole=parseTelling(raw);
  return whole&&{all:whole.parts};
}

function proseProblems(parts,{allowed,ledger}) {
  const problems=[];
  parts.forEach((say,i)=>{
    const add=(problem,quote)=>problems.push({part:i+1,...(quote?{quote}:{}),problem});
    if(words(say)>38) add("too long for one breath and one picture; say it in at most 32 words");
    const figures=quantities(say).filter(q=>q.dollar);
    for(const bare of quantities(say)) if(ledger&&!bare.dollar&&bare.n>=1000&&!bare.year) add("write money with its $ sign",bare.phrase);
    for(const q of figures) if(!allowed.has(q.n)) add("this amount is not in the evidence",q.phrase);
    if(ledger&&figures.length>2) add("too many amounts to take in by ear; keep at most one and say what it means");
    if(SPELLED.test(say)) add("write the amount in digits, exactly as given, or leave it out",SPELLED.exec(say)[0]);
    if(DIRECTION.test(say)) add("this is an instruction, not something to say to a listener; say the thing itself",DIRECTION.exec(say)[0]);
    if(STOCK.test(say)) add("stock phrase; say the particular thing instead",STOCK.exec(say)[0]);
  });
  return problems;
}

const briefOf=(r,{script,keyFacts=[],place})=>[
  r.invented?"This case is invented; say so in passing, once.":"",
  `What it was meant to be: ${r.meant_to_be}`,`What spoils it: ${r.spoiler}`,`Who it touches: ${r.matters_to}`,
  `Who is in it: ${listed(r.people).map(p=>`${p.say} (${p.is})`).join("; ")}`,
  `What happens, in order:\n${numbered(listed(r.steps).map(s=>`${s.happens} It seems: ${s.seems} But: ${s.but}`))}`,
  listed(r.figures).length?`Figures you may use: ${listed(r.figures).map(f=>`${f.amount} (${f.why})`).join("; ")}`:"",
  r.compare?`A comparison, if you want one: ${r.compare}`:"",
  r.unknown?`What nobody can know from this: ${r.unknown.what}; who would know: ${r.unknown.who_knows}`:"",
  place?`Where: ${place}`:"",
  script?`The script it comes from. Everything true in the film comes from here; tell it in your own words, and keep its figures (${keyFacts.map(f=>(f.over?"more than ":"")+spoken(f)).join(", ")||"none"}):\n${script}`:"",
].filter(Boolean).join("\n");

/** Understand, tell, check. The teller hears what each step means, never the ledger's rows; pictures and cues are fitted to the finished words later. */
export async function writeStory({request,source}) {
  const graph=source.ledgerGraph, ledger=!!graph, script=source.prompt.script, log=[];
  const label=ledger&&new Map(graph.nodes.map(n=>[n.id,n.label]));
  const known=ledger?{...source.prompt,payments:graph.edges.map((e,i)=>`t${i+1}: ${label.get(e.from)} pays ${e.count?`${e.count} small payees (${e.recipients.join(", ")})`:label.get(e.to)} ${e.display}${e.note?` (${e.note})`:""}`),accounts:Object.fromEntries(label)}:source.prompt;
  const evidence="Evidence:\n"+JSON.stringify(ledger?{...source.prompt,...ledgerFacts(graph).evidence}:source.prompt);
  const ask=async(stage,system,messages,options,read=data=>record(data)?data:null)=>{
    for(let attempt=0;attempt<MAX_TRIES;attempt++) {
      const {data,errors}=await request(stage,system,messages,options), good=errors?null:read(data);
      if(good) return good;
      log.push({stage,errors:errors??[{path:"$",message:"Reply had the wrong shape"}]});
    }
    throw Object.assign(new Error(stage+": no usable reply"),{log});
  };
  const one=content=>[{role:"user",content}];

  const task=[...turns(READINGS),...one(JSON.stringify(known))];
  const reading=await ask("read",READER,task,{effort:"low",think:false},r=>record(r)&&nonempty(r.spoiler)&&listed(r.steps).length?r:null);
  log.push({stage:"read",reading});
  const given=words(script), target=given>=30?given:ledger?Math.min(220,(listed(reading.steps).length+4)*20):150;
  const checks={allowed:new Set([...source.ledgerAmounts??[],...quantities(source.corpus).filter(q=>q.dollar).map(q=>q.n)]),ledger};
  const brief=briefOf(reading,{script,keyFacts:source.keyFacts,place:source.mapBrief});
  const ways=(Array.isArray(reading.openings)?reading.openings:[]).filter(nonempty);
  if(script) ways.unshift("the moment the script itself opens on. If the script comes back to something at its end, end there too.");
  const ordered=way=>[...turns(TELLINGS),...one(`${brief}${way?`\nOne way in: ${way}`:""}\nLength: about ${target} words in ${Math.max(4,Math.round(target/23))} to ${Math.max(5,Math.round(target/18))} paragraphs.`)];
  const way=ways[0];
  let {title,parts}=await ask("tell",WRITER,ordered(way),{effort:"low",text:true},parseTelling);
  log.push({stage:"tell",way,title,parts});

  let problems, errors=[], changed;
  for(let round=0;round<=MAX_EDITS;round++) {
    const heard=await ask("check",CHECK,one(`${evidence}\n\nSaid:\n${numbered(parts)}${changed?`\n\nEverything else is already checked. Check only what is new: parts ${changed.join(", ")}.`:""}`),{effort:"low",think:false},r=>record(r)&&Array.isArray(r.errors)&&Array.isArray(r.claims)&&(r.claims.length||changed)?r:null);
    errors=[...errors,...[...listed(heard.errors),...unsupported(heard.claims,evidence.replace(/\\[nrt]/g," "),parts),...(script?inventedReasons(parts,script):[])].filter((e,i,all)=>all.findIndex(o=>Number(o.part)===Number(e.part)&&String(o.quote)===String(e.quote))===i).filter(e=>e.serious!==false&&(!changed||changed.includes(Number(e.part))))];
    if(round>=2&&errors.length) ({parts,errors}=cutFalse(parts,errors));
    const missing=(source.keyFacts??[]).filter(fact=>!quantities(parts.join(" ")).some(q=>q.n===fact.value&&factKind(q)===fact.kind&&(!fact.over||q.over)))
      .map(fact=>({problem:`the script's figure ${fact.over?"more than ":""}${spoken(fact)} is missing; work it into the part it belongs to, in digits`}));
    problems=[...proseProblems(parts,checks),...paceProblems(parts,round?25:24),...missing,...errors];
    log.push({stage:round?"mend":"told",title,parts,problems});
    if(!problems.length) break;
    if(round===MAX_EDITS) throw Object.assign(new Error("Narration still has problems after "+MAX_EDITS+" rounds:\n"+JSON.stringify(problems,null,2)),{log});
    const fixed=await ask("mend",WRITER,[...ordered(way),{role:"assistant",content:title+"\n\n"+parts.join("\n\n")},
      ...one(`Read back to you, numbered:\n${numbered(parts)}\n\nThese parts need another go:\n${JSON.stringify(problems)}\n\nRewrite only those parts, in the same voice, so that each still follows from the part before and leads into the one after. Where something was not true, take it out and say only what the evidence gives, with nothing new imagined in its place, and without adding a caution; and do not put in amounts, dates or account names that were not there. Reply with JSON only, each rewritten part under its number: {"3":"..."}. Use "" to drop a part the story does not need.`)],{effort:"low",text:true,think:false},parseRewrites);
    const before=parts, flagged=new Set(problems.map(e=>Number(e.part)));
    parts=Array.isArray(fixed.all)?fixed.all:toScenes(parts.map((part,i)=>typeof fixed[i+1]==="string"&&(fixed[i+1].trim()||flagged.has(i+1))?fixed[i+1].trim():part).filter(Boolean));
    changed=parts.flatMap((part,i)=>before.includes(part)?[]:[i+1]);
    errors=errors.flatMap(e=>{ const at=parts.indexOf(before[Number(e.part)-1]); return at<0?[]:[{...e,part:at+1}]; });
  }

  let stages=parts.map(()=>null), scenes=parts.map(narration=>({narration,transfers:[]}));
  if(ledger) {
    const input=`Payments:\n${known.payments.join("\n")}\n\nParts:\n${numbered(parts)}`;
    let wrong=[], last;
    for(let attempt=0;attempt<=MAX_PLACINGS;attempt++) {
      const placed=await ask("place",PLACE,last?[...one(input),{role:"assistant",content:JSON.stringify(last)},...one("Fix these and reply with the whole JSON again:\n"+JSON.stringify(wrong))]:one(input),{effort:"low"});
      last=placed;
      scenes=parts.map((narration,i)=>({narration,transfers:Array.isArray(placed.parts?.[i+1])?placed.parts[i+1]:[]}));
      const staged=stageTransfers(scenes,graph);
      wrong=staged.errors.map(({scene,...e})=>({...(scene?{part:scene}:{}),...e})); stages=staged.stages;
      log.push({stage:"place",problems:wrong});
      if(!wrong.length) break;
      if(attempt===MAX_PLACINGS) throw Object.assign(new Error("Payments could not be placed on the narration:\n"+JSON.stringify(wrong)),{log});
    }
  }
  return {story:{title,topic:reading.meant_to_be,reading,scenes},stages,log};
}
