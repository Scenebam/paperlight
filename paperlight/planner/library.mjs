import { readFile } from "node:fs/promises";

const INDEX=new URL("../library/index.json",import.meta.url);
const MOST=150;
const record=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const terms=s=>new Set((s??"").toLowerCase().match(/\p{L}{4,}/gu)??[]);

/** The finished pictures a film may use for nothing. Names are shortened to p1, p2... so the director can copy them safely. */
export async function openLibrary(script,path=process.env.PAPER_LIBRARY||INDEX) {
  let index;
  try { index=JSON.parse(await readFile(path,"utf8")); }
  catch(error) { if(error.code==="ENOENT") return null; throw error; }
  const wanted=terms(script), score=e=>[...terms(e.subject)].filter(t=>wanted.has(t)).length;
  const kept=Object.entries(index).map(([name,e],i)=>({name,i,...e})).sort((a,b)=>score(b)-score(a)||a.i-b.i).slice(0,MOST).sort((a,b)=>a.i-b.i);
  const pictures=new Map(kept.map((e,i)=>["p"+(i+1),e]));
  const list=[...pictures].map(([id,e])=>{
    const others=[...pictures].filter(([other,o])=>other!==id&&e.group!==undefined&&o.group===e.group).map(([other])=>other);
    return `${id} [${e.era}] ${e.subject}${others.length?` (the same one as ${others.join(", ")}, doing something else)`:""}`;
  }).join("\n");
  return {pictures,list};
}

const FILLER=new Set("about above after again along among another around back because been before being below beside between both down each every from front have here into just more most much near only other over same seen side some such than that their them then there these they this those through toward under until very were what when where which while whole with without your".split(" "));
const stems=s=>new Set([...terms(s)].filter(t=>!FILLER.has(t)).map(t=>t.replace(/(?:ing|ped|ed|es|s)$/,"").slice(0,7)));
/** For each part, the listed pictures that share its words, rarest words first: a reminder of what is there, not a choice. */
export function suggestPictures(parts,library,most=5) {
  if(!library) return parts.map(()=>[]);
  const all=[...library.pictures].map(([id,e])=>({id,has:stems(e.subject)})), seen=new Map();
  for(const {has} of all) for(const t of has) seen.set(t,(seen.get(t)??0)+1);
  return parts.map(part=>{
    const said=stems(part);
    return all.map(({id,has})=>({id,score:[...has].filter(t=>said.has(t)).reduce((n,t)=>n+1/seen.get(t),0)}))
      .filter(x=>x.score>0).sort((a,b)=>b.score-a.score).slice(0,most).map(({id})=>id);
  });
}

/** Parts that only show again what was already seen, though an unused picture shares two of their words. A hint for a part being redone, never a fault. */
export function passedOver(plan,library) {
  if(!library) return [];
  const looks=new Map(), shown=plan.beats.map(b=>(b.assets??[]).map(a=>{ const name=a.library??looks.get(a.same_as)??a.subject; looks.set(b.id+"/"+a.id,name); return name; }));
  const used=new Set(shown.flat()), unused=[...library.pictures].filter(([,e])=>!used.has(e.name)).map(([id,e])=>({id,subject:e.subject,has:stems(e.subject)}));
  return plan.beats.flatMap((beat,i)=>{
    const before=new Set(shown.slice(0,i).flat()), said=stems(beat.narration);
    if(!shown[i].length||shown[i].some(name=>!before.has(name))) return [];
    const near=unused.map(p=>({...p,hits:[...p.has].filter(t=>said.has(t)).length})).filter(p=>p.hits>1).sort((a,b)=>b.hits-a.hits)[0];
    return near?[{where:"part "+(i+1),problem:`this only shows again what was seen before; ${near.id} (${near.subject}) is not used yet, so show it here if it is true to the words`}]:[];
  });
}

/** What a finished plan still needs that no library picture shows, so it can be looked for before filming. */
export function missingPictures(plan) {
  const looks=new Map(), missing=[];
  for(const beat of plan.beats) for(const asset of beat.assets??[]) {
    const art=asset.same_as?looks.get(asset.same_as):asset, act=asset.doing??asset.change;
    looks.set(beat.id+"/"+asset.id,art);
    if(asset.kind==="document"||(asset.library&&!act)||(asset.same_as&&!act)) continue;
    missing.push({scene:beat.id,subject:art?.subject,...(act?{now:act}:{}),medium:art?.medium,era:plan.world?.time});
  }
  return missing;
}

/** Picture numbers that do not belong to what the director meant, for a member or for another picture of that member. */
export function misnumbered(cast,library,scenes={},{closed=false}={}) {
  if(!library) return [];
  const drawn=closed?[...Object.entries(cast).filter(([,m])=>record(m)&&!m.library).map(([name])=>({where:"cast "+name,problem:"this picture does not exist and nobody can draw it; leave the member out, and tell its parts with listed pictures, a typed document, a scale or a headline"})),
    ...Object.entries(scenes).filter(([,x])=>(Array.isArray(x?.assets)?x.assets:[]).some(a=>a?.subject&&!a.cast&&!a.library&&a.kind!=="document")).map(([part])=>({where:"part "+part,problem:"only listed pictures and typed documents exist; use those"}))]:[];
  const others=Object.entries(scenes).flatMap(([part,scene])=>(Array.isArray(scene?.assets)?scene.assets:[]).flatMap(a=>{
    if(!a?.library||!record(cast[a.cast])||a.library===cast[a.cast].library) return [];
    const shown=library.pictures.get(a.library), own=library.pictures.get(cast[a.cast].library);
    if(shown&&own&&shown.group!==undefined&&shown.group===own.group) return [];
    return [{where:"part "+part,problem:shown?`${a.library} is not another picture of "${a.cast}"; give it a cast member of its own`:`there is no picture ${a.library} in the list`}];
  }));
  return drawn.concat(others,Object.entries(cast).filter(([,m])=>m?.library).flatMap(([name,m])=>{
    const picture=library.pictures.get(m.library), meant=[...terms(m.shows)];
    if(!picture) return [{where:"cast "+name,problem:`there is no picture ${m.library} in the list`}];
    const real=terms(picture.subject);
    return meant.length&&meant.filter(t=>real.has(t)).length*2<meant.length?[{where:"cast "+name,problem:`${m.library} is "${picture.subject}", not "${m.shows}"; give the right number, or describe it with subject and medium if it is not listed`}]:[];
  }));
}
