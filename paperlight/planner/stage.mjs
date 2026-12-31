import { suggestPictures } from "./library.mjs";
import { cueTransfers, ledgerFacts } from "./story.mjs";
import { MOODS, ROLES, SHOTS, usdCue, words } from "./validate_plan.mjs";

const PICTURES_A_MINUTE=20;
const record=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const listed=x=>Array.isArray(x)?x.filter(record):[];
const nonempty=x=>typeof x==="string"&&!!x.trim();

export const stagePrompt=(ledger,cluster,library)=>`You direct short films acted out by paper cutouts on a table. The narration is finished and recorded. You decide what is seen while each part is spoken, so that somebody watching with the sound off could tell the story to a friend afterwards.

First set one world, and never leave it: when this happens, where, and what it looks like. A present-day story has phones, laptops, hoodies, vans and shop counters, never quills, couriers, vaults or engraved gentlemen. Say the time and place exactly as far as the narration gives them, and otherwise choose the ordinary, likely one.

Then set the cast: the few people, places and objects the story is about, each described once and used again and again. People do things to things: hand over, open, unload, count, hang up, walk out, find it empty. The main one is there at the start, and something that was seen early comes back at the end changed. Cast members are what the narration is really about: the builder, the pool, the hole. A comparison in the words ("like a creaky stair") is only for the ear; never build it as a picture, and never show an idea as an object (no scales, puzzles, magnifying glasses, barrels of coins, bridges for a network bridge). An institution is its doorway, counter or a person at work in it, dressed for the job.

Then stage each part. Write "seen" first: what visibly happens to whom, as one plain sentence that needs no narration. A theft is somebody taking something. A payment is somebody handing over or sending. An unknown is a door with nobody at it, an empty chair, an unsigned line. Each part follows from the one before: the same person goes on, the same thing is now open, full, gone. When the words turn to the listener or to today ("the window beside you"), show a person of today in today's clothes, new to the film, never somebody from the past.

Reply with JSON only:
{"world":{"time":"...","place":"...","look":"light, colours, materials"},
"cast":{"short_id":${library?`{"library":"p#","shows":"its own first words from the list"}`:`{"subject":"...","medium":"engraving|photo|painted"}`}},
${ledger?`"accounts":{"n1":{"cast":"short_id","explanation":"one plain sentence on what this account is"}},
`:""}"scenes":{"1":{"seen":"...","shot":"...","mood":"${MOODS.join("|")}","assets":[{"cast":"short_id",${library?"":`"doing":"...",`}"cue":"..."}],"claims":["facts this part states"]}}}

${library?`Cast: 3 to 7 members${ledger?", plus one for each account: every account is a person or a workplace of its own, clearly different from the others at a glance":""}. The film is made from the finished pictures listed at the end, and nothing else can be drawn. Go through the list for every member before anything else, and choose {"library":"p#","shows":"..."}, copying the first few words of that entry so that the number is certainly the right one. If the thing is there, use it as it is, even if you would have drawn it another way: a sealed parcel is a sealed parcel. Choose it only if it is true to the story: the right time, the right kind of person, thing or place, and what it is visibly doing fits the part. A picture of the wrong time or trade is worse than none. If it is right but loses something the story depends on, add "loose":"what it loses".
${ledger?'Only for an account that nothing listed is true to: {"subject":"12 to 30 words: one person or thing alone, with era, clothes, colours, and what it is doing; no lettering","medium":"engraving|photo"}, and somebody will go and find it.':'Nothing else exists, so every member has a "library" number. When a part needs somebody or something that is not listed, tell it with what is, and add to the reply "wanted":[{"part":5,"picture":"what would have shown it better, 8 to 20 words"}], at most three.'}
Words, units, readings, messages, instructions and figures are never a missing picture. The film makes those itself for nothing, and they carry the point of a part better than somebody at a desk: a typed "document" with the very words or figures that differ or went wrong, one to a line; a "scale" of two figures; a "headline". When the people in a part have no picture, show the thing they worked on, sent, read or missed. When the whole point is a mix-up or a difference, both sides of it must be readable on the table.
Assets in a part: 1 to 3 cast members, the main one first. "seen" says only what those pictures really show side by side, because nobody can be made to do anything else. When the words name several people or things that are in the list, show each of them; never let one picture stand in for a different person or thing. "maybe" beside a part lists pictures that share its words; look at those first. A thing in another state (wrapped, opened, piled up) has its own picture, so use that one instead of the plain one. The object the story opens on comes back at the end and at most once between; every other part has a picture of its own as long as the list has one that is true.
- "library" on an asset: another listed picture marked "the same one as" this member's, doing something else. Any other picture is a cast member of its own.
`:`Cast: 3 to 6 members${ledger?", plus one for each account: every account is a person or a workplace of its own, clearly different from the others at a glance":""}. "subject" is 12 to 40 words and fixes everything that must stay the same: for a person age, build, skin tone, hair, every garment down to the shoes, and colours; for a thing or place its material, colour, wear and era. It is one person, thing or building alone, seen from a stated angle. Never any lettering, screens of text, maps or pages in it.
Assets in a part: 1 to 3 cast members, the main one first. Something needed in one part only may be {"subject":"...","medium":"...","cue":"..."} instead, 10 to 20 words, but prefer the cast.
- "doing": for a person who comes back, the new action, whole figure and direction: "walks left carrying a cardboard box, seen from the side". Leave it out when they are simply there again.
- "change": for an object or place that comes back altered, one sentence on how it now looks, in a hero, collage or document part. "change_cue": words spoken after its cue, if we should see it happen.
- "poses": the main person or thing of a hero, collage or reveal part gets one when it is seen for the first time, and nothing else does: one short sentence in a list saying where one moving part is now ("The hand has moved across the keys"). "poses_play":"once" when it happens once.
`}- "cue": 2 to 5 words copied exactly from that part of the narration, when this comes in. Different for each asset, in spoken order.


Shots:
- hero: one thing or person large. collage: two or three together in one situation. reveal: the paper tears open on something hidden. multiply: one thing, then a great many of it, with "count" on its asset; only when quantity is the point.
${ledger?`- flow: exactly the parts that list payments, and never any other part. No assets; the accounts act it. Give "cues": for each payment in the order listed, the 2 to 5 words during which it moves. Payments spoken of together share one cue.
- closer: right after a flow, the camera goes in on one account already on the table: "closer":{"account":"n3","cue":"...","crowd":false}, no assets. "crowd":true mixes strangers' money into its pile, to show pooling. A good choice for a part that thinks about somebody just paid. Never two in a row.
- overview: the camera draws back over the whole table, no assets; at most once, and only if the shape of the whole is the point.
- document: a payment entry itself, when its exact wording matters. "record":"t3", a payment already shown, and 1 asset.
- scale: two amounts as two piles: exactly 2 assets and "scale":[{"label":"...","value":120000,"cue":"..."},{...}]. Rarely.`:
`- document: a typed page: "document":{"title":"...","lines":["..."],"key_line":"one of the lines","cue":"..."} on the part, and 1 cast member beside it in assets. Two to five short lines. Use only words, names and figures from the source; never make up a reading, code or number. If its lines are not word for word from the source, add "This document is illustrative." to claims.
- scale: two quantities of the same kind that are both in the source, as two piles: exactly 2 assets and "scale":[{"label":"...","value":120000,"display":"120,000 tonnes","cue":"..."},{...}].
- flow: money moving through at least three parties, if the source has it: "money_flow":{"currency":"USD","nodes":[{"id":"n1","label":"...","role":"${ROLES.join("|")}","cast":"short_id","value":18400000,"display":"$18.4M","plain_explanation":"..."}],"edges":[{"from":"n1","to":"n2","value":18400000,"display":"$18.4M","carrier":"banknotes","cue":"..."}]}, no assets. A path of at least two payments, every amount from the source and spoken or claimed in this part, and what leaves a party adds up to what it had.
- route: a map, when where something is or how far it goes matters: "geo_route":{"carrier":"short_id","stops":[{"place":"...","lat":51.5,"lon":-0.13,"cue":"..."}]}, 2 or more true places, and 2 assets. If the source names no exact places, use sensible real ones and add "The route shown is illustrative." to claims.
${cluster?`- cluster: the supplied cases on their map: "points":{"cue":"...","near":{"cue":"..."}}; to come back to it, "points":{"same_as":"scene_3"}. 1 asset.
`:""}`}
A shot is not used twice running, unless a cast member carries on from the part before${ledger?", or both are flow":""}.
"headline": {"text":"1-4 words or a figure, copied exactly from this part","cue":"...","style":"stamp|torn|typewritten"}, for a name, date, figure or word that the viewer must have and no picture can give, such as a unit, a price or where something is going. In up to a third of the parts, never two running.${library?`

Finished pictures:
${library}`:"\n\nEvery new subject, doing, change and pose is a picture that costs money: about 14 in a minute of film. Coming back unchanged is free."}`;

/** Turns cast names into first appearances and same_as references, so nobody is ever described twice. */
function castBook(cast,library) {
  const first=new Map(), picture=id=>library?.pictures.get(id);
  const print=e=>({library:e.name,subject:e.subject,medium:e.medium,kind:"cutout"});
  return (id,name,rest)=>{
    const member=cast?.[name];
    if(!record(member)) return {id,cast:name,...rest};
    const {doing,change,change_cue,library:shown,...plain}=rest;
    const act=picture(shown), own=picture(member.library), key=name+(act&&act!==own?"/"+act.name:"");
    if(act||own) {
      const {poses,poses_play,...bare}=plain, here=rest.beat+"/"+id, seen=first.get(key);
      if(seen) return {id,same_as:seen.ref,...bare};
      first.set(key,{ref:here,latest:here});
      return {id,...print(act??own),...bare};
    }
    const seen=first.get(name), here=rest.beat+"/"+id;
    if(seen) {
      const ref=nonempty(doing)?seen.ref:seen.latest;
      if(!nonempty(doing)&&nonempty(change)) seen.latest=here;
      return {id,same_as:ref,...plain,...(nonempty(doing)?{doing}:nonempty(change)?{change,...(change_cue?{change_cue}:{})}:{})};
    }
    first.set(name,{ref:here,latest:here});
    const subject=String(member.subject??"").trim().replace(/[.\s]+$/,"");
    return {id,subject:nonempty(doing)&&words(subject)+words(doing)<=55?subject+", "+doing.trim():subject,medium:member.medium,kind:"cutout",...plain};
  };
}

const strip=({beat,...asset})=>asset;
/** The renderer draws two extra pictures so that a new lead figure is never frozen. */
const stirred=(beat,a)=>a.role==="hero"&&["hero","collage","reveal"].includes(beat.shot)&&(a.kind??"cutout")==="cutout"&&!["library","poses","motion","change","same_as","doing"].some(k=>a[k]?.length);
const pictures=beats=>beats.reduce((n,b)=>n+listed(b.assets).reduce((m,a)=>m+(a.same_as||a.library||a.kind==="document"?0:1)+(a.doing?1:0)+(a.change?1:0)+(a.poses?.length??0)+(stirred(b,a)?2:0),0),0);
export const pictureCount=plan=>pictures(plan.beats);

const ASSET_KEYS=["id","library","role","cue","same_as","subject","medium","kind","count","document","motion","poses","poses_play","change","change_cue","doing"];
/** Slips with only one sensible answer are put right here, because asking the model again costs money. */
function tidy(beats) {
  beats.forEach((beat,i)=>{
    beat.assets=beat.assets.map(a=>Object.fromEntries(Object.entries(a).filter(([k])=>ASSET_KEYS.includes(k))));
    for(const a of beat.assets) if(nonempty(a.change_cue)) {
      const at=cue=>beat.narration.toLowerCase().indexOf(String(cue).toLowerCase());
      if(!a.change||at(a.change_cue)<=at(a.cue)) delete a.change_cue;
    }
    const crowd=beat.assets.find(a=>a.role==="hero"&&Number.isInteger(a.count)&&a.count>1);
    if(!SHOTS.includes(beat.shot)||(beat.shot==="multiply"&&!crowd)) beat.shot=beat.assets.length>1?"collage":"hero";
    for(const a of beat.assets) if(beat.shot!=="multiply"||a!==crowd) delete a.count;
    if(beat.shot!==beats[i-1]?.shot||beat.assets.some(a=>a.same_as)) return;
    if(beat.shot==="collage") beat.shot="hero";
    else if(beat.shot==="hero"&&beat.assets.length>1) beat.shot="collage";
  });
}

/** Moving parts are the first thing to go when a film asks for more pictures than it may buy. */
function keepWithinBudget(beats) {
  const limit=Math.max(12,Math.round(beats.reduce((n,b)=>n+words(b.narration),0)/150*PICTURES_A_MINUTE));
  for(const beat of beats.toReversed()) for(const asset of listed(beat.assets)) {
    if(pictures(beats)<=limit) return;
    if(!asset.poses||stirred(beat,{...asset,poses:undefined})) continue;
    delete asset.poses; delete asset.poses_play;
  }
}

const SHEET="Creased cream typed record lying flat, seen from above, with worn edges and one folded corner";
/** A typed page always has its key line among its lines, so a slip there is not worth another call. */
const typed=({title,lines,key_line})=>{ const said=(Array.isArray(lines)?lines:[lines]).filter(nonempty).slice(0,8); return {title,lines:said,key_line:said.find(l=>nonempty(key_line)&&l.includes(key_line))?key_line:said[0]}; };

/** Joins the finished narration, the exact ledger graph and the direction into a scene plan. */
export function assemblePlan(story,stages,art,source,usdDisplay) {
  const graph=source.ledgerGraph, book=castBook(art.cast,source.library), listedPicture=id=>source.library?.pictures.get(id);
  const beats=story.scenes.map((scene,i)=>{
    const given=record(art.scenes?.[i+1])?art.scenes[i+1]:{}, nested=record(given.shot)?Object.keys(given.shot)[0]:null;
    const look=nested?{...given,...given.shot,shot:nested}:given, id="scene_"+(i+1), narration=scene.narration.trim(), stage=stages[i];
    const beat={id,shot:stage?"flow":look.shot,narration,mood:look.mood,narrative_role:look.purpose??look.seen,visual_intent:look.seen,
      data_claims:Array.isArray(look.claims)?look.claims.filter(nonempty):[],...(record(look.headline)?{headline:look.headline}:{})};
    const flowAssets=(nodes,edges,castOf)=>nodes.map((n,j)=>strip(book("node_"+n.id,castOf(n),{beat:id,role:j?"support":"hero",cue:(edges.find(e=>e.to===n.id)??edges.find(e=>e.from===n.id))?.cue})));
    if(stage) {
      const cues=cueTransfers(narration,stage,Array.isArray(look.cues)?look.cues:[]);
      const edges=stage.edges.map((edge,j)=>({...edge,cue:cues[j]}));
      const nodes=stage.nodes.map(n=>({...n,asset:"node_"+n.id,plain_explanation:art.accounts?.[n.id]?.explanation}));
      return {...beat,assets:flowAssets(nodes,edges,n=>art.accounts?.[n.id]?.cast),money_flow:{currency:graph.currency,nodes,edges}};
    }
    if(look.shot==="closer") return {...beat,assets:[],closer:{node:look.closer?.account??look.closer?.node,cue:look.closer?.cue,...(look.closer?.crowd===true?{crowd:true}:{})}};
    if(look.shot==="overview") return {...beat,assets:[]};
    if(!graph&&look.shot==="flow"&&record(look.money_flow)) {
      const nodes=listed(look.money_flow.nodes), moves=listed(look.money_flow.edges);
      const cues=cueTransfers(narration,{nodes:nodes.map(n=>({...n,label:String(n.label??"")})),edges:moves},moves.map(e=>e.cue)), edges=moves.map((e,j)=>({...e,cue:cues[j]}));
      return {...beat,assets:flowAssets(nodes,edges,n=>n.cast),money_flow:{currency:"USD",nodes:nodes.map(({cast,...n})=>({...n,asset:"node_"+n.id})),edges}};
    }
    const ids=new Map(), paper=!graph&&look.shot==="document"&&record(look.document)?look.document:null;
    const shown=listed(look.assets).filter(a=>!paper||(!record(a.document)&&a.kind!=="document"));
    const assets=[...(paper?[{kind:"document",document:paper,cue:paper.cue}]:[]),...shown].map(a=>record(a.document)?{cue:a.cue,kind:"document",subject:SHEET,medium:"photo",document:typed(a.document)}:a).slice(0,4).map((asset,j)=>{
      const {cast,role,...rest}=asset, assetId="asset_"+(j+1);
      if(cast) ids.set(cast,assetId);
      const given={...rest,role:j?"support":"hero",beat:id};
      return strip(cast?book(assetId,cast,given):listedPicture(rest.library)?{id:assetId,library:listedPicture(rest.library).name,subject:listedPicture(rest.library).subject,medium:listedPicture(rest.library).medium,kind:"cutout",role:given.role,cue:rest.cue,...(rest.count?{count:rest.count}:{}),beat:id}
        :{...given,id:assetId,kind:rest.kind??"cutout"});
    });
    if(look.shot==="multiply"&&assets[0]) assets[0].count=Number(look.count??assets.find(a=>a.count)?.count);
    for(const [j,a] of assets.entries()) if(j||look.shot!=="multiply") delete a.count;
    if(graph&&look.shot==="document") {
      const edge=graph.edges[Number(/^t(\d+)$/.exec(look.record)?.[1])-1], name=n=>graph.nodes.find(x=>x.id===n).label;
      if(edge) {
        const line=name(edge.from)+" → "+name(edge.to)+" · "+edge.display;
        assets.push({id:"transfer_record",subject:"Creased cream paper transfer record lying flat overhead with rough edges and a folded corner",medium:"photo",kind:"document",
          role:assets.length?"support":"hero",cue:usdCue(narration,edge.value)??assets[0]?.cue,document:{title:"Ledger transfer summary",lines:[line,...(edge.note?[edge.note]:[])],key_line:edge.note||line}});
      }
    }
    const items=Array.isArray(look.scale)?look.scale:look.scale?.items;
    const route=record(look.geo_route)?{...look.geo_route,carrier:ids.get(look.geo_route.carrier)??look.geo_route.carrier}:undefined;
    return {...beat,assets,...(look.shot==="scale"?{scale:{items:listed(items).map((item,j)=>({label:item.label,value:item.value,
      display:graph&&Number.isFinite(item.value)?usdDisplay(item.value):item.display,cue:item.cue,asset_id:"asset_"+(j+1)}))}}:{}),
      ...(look.shot==="route"&&route?{geo_route:route}:{}),...(look.shot==="cluster"&&look.points?{points:look.points}:{})};
  });
  tidy(beats);
  keepWithinBudget(beats);
  return {schema_version:"scene-plan-v1",source_type:source.sourceType,title:story.title,topic_domain:story.topic,world:art.world,beats};
}

/** What somebody with the sound off would see: no narration, purpose or claims. */
export function silentFilm(plan) {
  const looks=new Map();
  return plan.beats.map((b,i)=>{
    const nodes=new Map(listed(b.money_flow?.nodes).map(n=>[n.id,n.label]));
    const things=b.money_flow?[]:listed(b.assets).map(a=>{
      const subject=a.subject??looks.get(a.same_as)?.subject, again=!!a.same_as;
      return (again?"again: ":"")+(subject??"a sheet of paper")+(a.doing?" — now "+a.doing:"")+(a.change?" — now changed: "+a.change:"")+(a.count?` — ${a.count} of them`:"")+(a.document?" — it reads: "+[a.document.title,...a.document.lines].join(" / "):"");
    });
    for(const a of listed(b.assets)) if(a.subject) looks.set(b.id+"/"+a.id,a);
    const moves=listed(b.money_flow?.edges).map(e=>`${nodes.get(e.from)} pays ${nodes.get(e.to)} ${e.display}`);
    const places=listed(b.geo_route?.stops).map(s=>s.place);
    return `${i+1}. [${b.shot}] `+[...things,...(moves.length?["Figures with name tags pass money: "+moves.join("; ")]:[]),...(places.length?["A map line through "+places.join(", ")]:[]),
      ...listed(b.scale?.items).map(s=>`A pile marked ${s.label} ${s.display}`),...(b.closer?[`The camera goes in on ${b.closer.node}${b.closer.crowd?", as strangers' notes mix into the pile":""}`]:[]),
      ...(b.shot==="overview"?["The camera pulls back over everything on the table"]:[]),...(b.headline?["On-screen words: "+b.headline.text]:[])].join(". ");
  }).join("\n");
}

const RETELL=`Below is everything seen in a short silent film made of paper cutouts, scene by scene. There is no sound and nobody has told you the subject. Say what you understand from the pictures alone; do not be generous. Return only JSON: {"scenes":{"1":"what I think is happening, in under 20 words"}}`;
const COMPARE=`On the left, what each part of a film says. On the right, what a viewer with the sound off thought was happening. Find the parts where the main event or point was missed or misread in a way that would lose the story. A missed detail, comparison, aside or caveat does not count, and nobody can see why something matters. Return only JSON: {"missed":[{"scene":2,"problem":"what the picture failed to show","show":"one concrete thing a cast member could visibly do or that could visibly change here"}],"understood":0.8}. "understood" is the share of main events the viewer got. At most four, worst first.`;

export function stageMaterial(story,stages,source) {
  const graph=source.ledgerGraph, near=suggestPictures(story.scenes.map(x=>x.narration),source.library);
  return JSON.stringify({parts:Object.fromEntries(story.scenes.map((scene,i)=>[i+1,{narration:scene.narration,...(stages[i]?{shot:"flow",payments:scene.transfers}:{}),...(near[i].length?{maybe:near[i]}:{})}])),
    about:story.reading,...(graph?{payments:ledgerFacts(graph).evidence.transfers.map(({id,from,to,amount,ledger_note})=>`${id}: ${from} → ${to} ${amount} (${ledger_note})`),
      accounts:Object.fromEntries(graph.nodes.map(n=>[n.id,n.label]))}:{source:source.prompt}),...(source.mapBrief?{map:source.mapBrief}:{})});
}

export async function watchSilently(request,plan) {
  const seen=await request("watch",RETELL,JSON.stringify(plan.world)+"\n"+silentFilm(plan),{effort:"low",think:false});
  if(!record(seen.data)) return {missed:[]};
  const judged=await request("compare",COMPARE,JSON.stringify(plan.beats.map((b,i)=>({scene:i+1,says:b.narration,viewer:seen.data.scenes?.[i+1]}))),{effort:"low",think:false});
  return {retold:seen.data.scenes,understood:judged.data?.understood,missed:listed(judged.data?.missed)};
}
