import assert from "node:assert/strict";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { compilePlan, analyzeLedger, materializePlan, readInput } from "./compile_plan.mjs";
import { assemblePlan, pictureCount, silentFilm } from "./stage.mjs";
import { misnumbered, missingPictures, passedOver, suggestPictures } from "./library.mjs";
import { cueTransfers, cutFalse, digits, parseRewrites, stageTransfers, toScenes, unsupported, inventedReasons } from "./story.mjs";
import { salientFacts, spelledNumbers, validatePlan, words } from "./validate_plan.mjs";

const load=name=>readInput(fileURLToPath(new URL("./inputs/"+name+".csv",import.meta.url)));

test("the ledger graph keeps every payment and rolls small ones into one bucket", async () => {
  for(const [name,bucket] of [["01_crypto_ledger",260000],["06_untuned_supply_ledger",140000],["08_unseen_bribery_ledger",180000]]) {
    const {ledgerGraph:graph}=await load(name);
    for(const node of graph.nodes) {
      const incoming=graph.edges.filter(e=>e.to===node.id), outgoing=graph.edges.filter(e=>e.from===node.id);
      assert.equal((incoming.length?incoming:outgoing).reduce((n,e)=>n+e.value,0),node.value);
    }
    assert.equal(graph.nodes.find(n=>n.label==="Other small transfers").value,bucket);
  }
});

test("payments are staged once each, within the board's limits", () => {
  const rows=[["A","B"],["B","C"],["C","A"],["A","D"]].map(([from,to],i)=>({from,to,amount_usd:10,timestamp:"2025-05-01T00:00:0"+i+"Z"}));
  const {ledgerGraph:graph}=analyzeLedger(rows), stage=(...parts)=>stageTransfers(parts.map(transfers=>({transfers})),graph);
  assert.deepEqual(stage(["t1","t2"],[],["t3","t4"]).errors,[]);
  assert.match(stage(["t1","t2","t3"],["t4"]).errors[0].problem,/closed loop/);
  assert.match(stage(["t1"],["t1","t2"],["t3","t4"]).errors[0].problem,/already shown/);
  assert.match(stage(["t1","t2"],["t3"]).errors[0].problem,/No scene shows t4/);
});

test("payments made at the same moment can still close a loop in a later scene", () => {
  const rows=[["A","B"],["B","C"],["C","A"]].map(([from,to])=>({from,to,amount_usd:10,timestamp:"2025-05-01T00:00:00Z"}));
  const {ledgerGraph:graph}=analyzeLedger(rows);
  assert.deepEqual(stageTransfers([{transfers:["t1","t2"]},{transfers:["t3"]}],graph).errors,[]);
});

test("a plan may not show money leaving before it arrives", () => {
  const rows=[["A","B",1],["B","C",2]].map(([from,to,day])=>({from,to,amount_usd:10,timestamp:"2025-05-0"+day+"T00:00:00Z"}));
  const {ledgerGraph:graph}=analyzeLedger(rows);
  const beat=edge=>({id:"scene_"+edge,shot:"flow",narration:"Money moves.",assets:[],money_flow:{currency:"USD",nodes:graph.nodes,edges:[graph.edges[edge]]}});
  const early=order=>validatePlan({beats:order.map(beat)},{ledgerGraph:graph}).errors.some(e=>e.message.includes("has arrived"));
  assert.equal(early([1,0]),true);
  assert.equal(early([0,1]),false);
});

test("a small payment to an account in the story is not hidden in the small bucket", () => {
  const rows=[["A","B",1000],["A","C",5000],["D","B",9],["D","C",90000],["B","E",1009]].map(([from,to,amount_usd],i)=>({from,to,amount_usd,timestamp:"2025-05-01T00:0"+i+":00Z"}));
  const {ledgerGraph:graph}=analyzeLedger(rows), b=graph.nodes.find(n=>n.label==="B");
  assert.equal(graph.edges.filter(e=>e.to===b.id).reduce((n,e)=>n+e.value,0),1009);
});

test("short paragraphs are joined until the pace is watchable", () => {
  const parts=toScenes(Array.from({length:8},()=>"Nine short words are spoken here in this part."));
  assert.ok(parts.reduce((n,p)=>n+words(p),0)/parts.length>=15);
});

test("payments spoken of together share a cue and never quote another amount", () => {
  const stage={nodes:[{id:"n1",label:"Fund"},{id:"n2",label:"North"},{id:"n3",label:"South"}],edges:[{from:"n1",to:"n2",value:500},{from:"n1",to:"n3",value:700}]};
  const said="The fund paid two suppliers in one afternoon, and $700 of it went south.";
  assert.deepEqual(cueTransfers(said,stage,["paid two suppliers","paid two suppliers"]),["paid two suppliers","paid two suppliers"]);
  assert.notEqual(cueTransfers(said,stage,["$700 of it"])[0],"$700 of it");
});

test("long paragraphs part at a sentence and short ones join a neighbour", () => {
  const long="The builder arrived on Monday with a digger and a cheerful sign for the gate. By Friday there was a hole in the ground and nobody left to fill it in again.";
  const scenes=toScenes([long,"It rained."]);
  assert.equal(scenes.join(" "),long+" It rained.");
  assert.ok(scenes.length>1&&scenes.every(p=>words(p)>=8));
});

test("a picture number that does not match what was meant is caught", () => {
  const library={pictures:new Map([["p3",{subject:"a large present-day airport cargo warehouse"}]])};
  assert.equal(misnumbered({craft:{library:"p3",shows:"a space orbiter with solar wings"}},library).length,1);
  assert.equal(misnumbered({shed:{library:"p3",shows:"a large present-day airport cargo"}},library).length,0);
});

test("the day of a date is not a figure the film must say", () => {
  assert.deepEqual(salientFacts("On 23 September 1999, after May 14, it was 57 kilometres up.").map(f=>f.value),[57]);
  assert.deepEqual(salientFacts("Last May 20 percent lost power. In June 30 people left. About 25 may have stayed. On July 12 police came. By May 14 police had arrived. On 23 SEPTEMBER it ended.").map(f=>f.value),[20,30,25]);
});

test("a sentence that stays false is taken out and the rest keeps its place", () => {
  const parts=["He paid the bill late on Monday. He was afraid.","She thought it was help.","The money moved on to a shop.","The shop sent some of it back.","Nobody has said why it did that."];
  const cut=cutFalse(parts,[{part:1,quote:"He was afraid"},{part:2,quote:"thought it was help"},{part:4,problem:"no quote"}]);
  assert.deepEqual(cut.parts,["He paid the bill late on Monday.",...parts.slice(2)]);
  assert.equal(cutFalse(["He paid the bill on Monday. He was afraid.",...parts.slice(1)],[{part:1,quote:"He was afraid"}]).parts.length,4);
  assert.deepEqual(cut.errors,[{part:3,problem:"no quote"}]);
});

test("another picture of a cast member has to be of the same one", () => {
  const library={pictures:new Map([["p1",{subject:"a woman",group:"g"}],["p2",{subject:"the woman walking",group:"g"}],["p3",{subject:"a man",group:"h"}]])};
  const wrong=n=>misnumbered({her:{library:"p1"}},library,{2:{assets:[{cast:"her",library:n}]}}).map(m=>m.where);
  assert.deepEqual([wrong("p2"),wrong("p3"),wrong("p9")],[[],["part 2"],["part 2"]]);
});

test("a film with a closed library may not describe a picture nobody has", () => {
  const library={pictures:new Map([["p1",{subject:"a woman",group:"g"}]])}, cast={her:{library:"p1"},him:{subject:"a man at a desk",medium:"photo"}};
  assert.deepEqual(misnumbered(cast,library,{},{closed:true}).map(m=>m.where),["cast him"]);
  assert.deepEqual(misnumbered(cast,library),[]);
});

test("a stated fact needs words from the evidence", () => {
  const parts=["The craft was lost with one unit nobody had checked.","It was like a cake."], evidence="The craft was lost in the atmosphere.";
  assert.deepEqual(unsupported([[1,"The craft was lost","was lost in the atmosphere"],[1,"nobody had checked","none"],[2,"like a cake","aside"],[1,"one unit","a unit that was never verified"]],evidence,parts).map(e=>e.quote),["nobody had checked","one unit"]);
});

test("a reason stands only when the script gives it", () => {
  const script="A stolen iPhone started ringing in a warehouse. Its owner had tracked it there. The gang wrapped phones in foil. It all came apart because one phone was still ringing.";
  const said=["A stolen iPhone started ringing in a warehouse, because its owner had tracked it there.","It all came apart because the foil wasn't enough.","It all came apart because one phone kept ringing."];
  assert.deepEqual(inventedReasons(said,script).map(e=>e.part),[1,2]);
  const strike="The warehouse flooded. The drivers were unpaid, so they stopped work.";
  assert.equal(inventedReasons(["The drivers stopped work because they were unpaid."],strike).length,0);
  assert.equal(inventedReasons(["The drivers stopped work because the warehouse flooded."],strike).length,1);
});

test("a repeated picture is pointed to an unused one that fits, and filler words do not count", () => {
  const library={pictures:new Map([["p1",{name:"plain",subject:"a plain smartphone"}],["p2",{name:"foil",subject:"a smartphone wrapped in crinkled foil"}],["p3",{name:"woman",subject:"a woman of about forty seen from above"}]])};
  const plan={beats:[{id:"s1",narration:"A smartphone rang.",assets:[{id:"a",library:"plain"}]},{id:"s2",narration:"They wrapped each one in foil.",assets:[{id:"a",same_as:"s1/a"}]},{id:"s3",narration:"It came in from about there, far above.",assets:[{id:"a",same_as:"s1/a"}]}]};
  assert.deepEqual(passedOver(plan,library).map(n=>[n.where,/p2/.test(n.problem)]),[["part 2",true]]);
});

test("a false sentence with a decimal in it is taken out whole", () => {
  const rest=["The money moved on to a shop that day.","The shop sent some of it back again.","Nobody has said why it did that."];
  const cut=cutFalse(["The wallet took in all of the money. Fees ate $1.5 million of it.",...rest],[{part:1,quote:"Fees ate"}]);
  assert.deepEqual(cut,{parts:["The wallet took in all of the money.",...rest],errors:[]});
});

test("a sentence that ends in a street name is not lost with the next one", () => {
  const rest=["The money moved on to a shop that day.","The shop sent some of it back again.","Nobody has said why it did that."];
  const cut=first=>cutFalse([first,...rest],[{part:1,quote:"He was afraid"}]).parts[0];
  assert.equal(cut("The van was left all night on King St. He was afraid."),"The van was left all night on King St.");
  assert.equal(cut("The van was left all night at St. Paul's. He was afraid."),"The van was left all night at St. Paul's.");
});

test("each part is reminded of the library pictures that share its words", () => {
  const library={pictures:new Map([["p1",{subject:"one black smartphone"}],["p2",{subject:"a smartphone wrapped in crinkled aluminium foil"}],["p3",{subject:"three men with wrists cuffed"}]])};
  assert.deepEqual(suggestPictures(["They wrapped each smartphone in foil.","Nothing here."],library),[["p2","p1"],[]]);
});

test("spelled amounts become digits without another call", () => {
  assert.equal(digits("As many as forty thousand phones, more than nine thousand kilometres and two people."),"As many as 40,000 phones, more than 9,000 kilometres and two people.");
  assert.equal(digits("It cost one hundred and twenty thousand dollars."),"It cost $120,000.");
  assert.equal(digits("It weighed five thousand pounds and held three thousand-dollar bills."),"It weighed 5,000 pounds and held three thousand-dollar bills.");
});

test("rewritten parts are read from JSON or from numbered prose", () => {
  assert.deepEqual(parseRewrites('Here: {"2":"New words."}'),{2:"New words."});
  assert.deepEqual(parseRewrites("2. New words.\n\n**4.** Other words."),{2:"New words.",4:"Other words."});
});

test("numbers written as words count as evidence", () => {
  assert.deepEqual(spelledNumbers("nine thousand five hundred and two boxes, forty thousand phones and five hundred pounds"),[9502,40000,500]);
});

test("a cast member is described once, then acts, changes and stays changed", () => {
  const cast={man:{subject:"A man of forty in a grey wool coat, black trousers and brown shoes",medium:"painted"},
    door:{subject:"A green wooden door with a brass handle, seen straight on in daylight",medium:"photo"}};
  const scene=(shot,...assets)=>({shot,seen:"Something happens.",mood:"calm",assets,purpose:"Tell it",claims:["It happened."]});
  const says=["The man stood at the door for a very long time.","Then he took the handle off and walked away with it.","Nobody has opened that door since the day he left."];
  const art={world:{time:"1960",place:"A village",look:"Soft light"},cast,scenes:{
    1:scene("collage",{cast:"man",cue:"The man stood"},{cast:"door",cue:"at the door"}),
    2:scene("collage",{cast:"door",cue:"took the handle",change:"The handle is gone"},{cast:"man",cue:"walked away",doing:"walks left holding a brass handle"}),
    3:scene("hero",{cast:"door",cue:"opened that door"})}};
  const story={title:"The door",topic:"A door",scenes:says.map(narration=>({narration}))};
  const plan=assemblePlan(story,[null,null,null],art,{sourceType:"plain_script"},String);
  const [first,second,third]=plan.beats.map(b=>b.assets);
  assert.equal(first[1].subject,cast.door.subject);
  assert.equal(second[0].same_as,"scene_1/asset_2");
  assert.equal(second[1].same_as,"scene_1/asset_1");
  assert.equal(third[0].same_as,"scene_2/asset_1");
  assert.equal(pictureCount(plan),6);
  assert.deepEqual(validatePlan(plan,{corpus:says.join(" ")}).errors.filter(e=>e.path.includes("assets")),[]);
  assert.ok(!silentFilm(plan).includes(says[0]));
});

test("library pictures are used by name, and another action is another picture of the same person", () => {
  const entry=(name,subject)=>({name,subject,medium:"engraving",era:"today",group:"g"});
  const library={pictures:new Map([["p1",entry("aaa","a woman seated at a laptop in a dark jacket")],["p2",entry("bbb","the same woman walking with a cardboard box")]])};
  const scene=(...assets)=>({shot:"collage",seen:"Something happens.",mood:"calm",assets,purpose:"Tell it",claims:["It happened."]});
  const art={world:{time:"today"},cast:{her:{library:"p1"},van:{subject:"a plain white delivery van with a dented rear door",medium:"photo"}},
    scenes:{1:scene({cast:"her",cue:"She sat",poses:["x"]},{cast:"van",cue:"a van"}),2:scene({cast:"her",library:"p2",cue:"she left"}),3:scene({cast:"her",cue:"She sat"})}};
  const says=["She sat and watched a van.","Then she left.","She sat again."];
  const plan=assemblePlan({title:"t",topic:"t",scenes:says.map(narration=>({narration}))},[null,null,null],art,{sourceType:"plain_script",library},String);
  const [first,second,third]=plan.beats.map(b=>b.assets);
  assert.equal(first[0].library,"aaa"); assert.equal(first[0].poses,undefined);
  assert.equal(second[0].library,"bbb"); assert.equal(third[0].same_as,"scene_1/asset_1");
  assert.deepEqual(missingPictures(plan).map(m=>m.subject),[art.cast.van.subject]);
});


test("an empty plan is rejected", () => {
  assert.equal(validatePlan({schema_version:"scene-plan-v1",title:"Test",topic_domain:"finance",source_type:"structured_data",beats:[]}).valid, false);
});

test("Paperlight poses, object changes, and repeat references use earlier pictures", () => {
  const opening="An iron latch sits on the closed door before the warehouse opens for the morning.";
  const change="The keeper reaches for the latch and removes it before pushing the wooden door open.";
  const end="Later the open door shows the empty brackets where the heavy iron latch had been.";
  const asset=(id,cue)=>({id,cue,role:"hero",kind:"cutout",medium:"engraving",
    subject:"Weathered iron latch seen from the front, fixed beside the edge of a wooden door"});
  const beat=(id,shot,narration,hero)=>({id,shot,narration,narrative_role:"Follow the record",visual_intent:"Show the door",
    mood:"calm",data_claims:["The latch was removed."],assets:[hero,{...asset("other",hero.cue),role:"support"}]});
  const plan={schema_version:"scene-plan-v1",title:"The latch",topic_domain:"History",source_type:"plain_script",beats:[
    beat("opening","collage",opening,{...asset("latch","iron latch"),poses:["The iron lever has lifted slightly"]}),
    beat("edit","hero",change,{id:"changed",role:"hero",same_as:"opening/latch",cue:"reaches for the latch",
      change:"The latch is gone, leaving two open bolt holes",change_cue:"removes it"}),
    beat("end","hero",end,{id:"return",role:"hero",same_as:"changed",cue:"the open door"}),
  ]};
  plan.beats[2].assets[1].motion="spin";
  plan.beats[2].assets[1].subject="Worn brass coin lying flat in an overhead view with a single worn brushed rim";
  assert.deepEqual(validatePlan(plan).errors,[]);
  const modelOutput=structuredClone(plan);
  modelOutput.beats[0].assets[0].poses="The iron lever has lifted slightly";
  Object.assign(modelOutput.beats[0].assets[1],{poses:[],motion:null});
  materializePlan(modelOutput,{corpus:""});
  assert.deepEqual(modelOutput.beats[0].assets[0].poses,["The iron lever has lifted slightly"]);
  assert.equal(Object.hasOwn(modelOutput.beats[0].assets[1],"poses"),false);
  assert.equal(Object.hasOwn(modelOutput.beats[0].assets[1],"motion"),false);
  assert.deepEqual(validatePlan(modelOutput).errors,[]);
  for(const [i,update,message] of [
    [0,{kind:"print"},"only allowed on cutouts"],
    [0,{kind:"document"},"only allowed on cutouts"],
    [0,{poses:[]},"one to three"],
    [0,{change:"The latch is gone"},"requires same_as"],
    [1,{same_as:"end/return"},"an asset from an earlier beat"],
    [1,{subject:"Do not provide a new subject when referencing an earlier asset"},"not in scene-plan-v1"],
    [1,{change_cue:"not in the narration"},"exact consecutive words"],
    [1,{change_cue:"The keeper"},"after the asset cue"],
  ]) {
    const invalid=structuredClone(plan);
    Object.assign(invalid.beats[i].assets[0],update);
    assert.ok(validatePlan(invalid).errors.some(e=>e.message.includes(message)),message);
  }
});

test("published cluster points are copied from input, not generated", () => {
  const points={source:"Survey tables",places:[[51.5,-0.12,2],[51.51,-0.13,1]],near:{lat:51.5,lon:-0.1,place:"Public square"}};
  const narration="The survey plots the cases near the public square, where the addresses form a cluster.";
  const art={id:"paper",cue:"public square",role:"hero",kind:"cutout",medium:"engraving",
    subject:"Scuffed stone bollard standing at an angle in a front view beside the square"};
  const beat={id:"plot",shot:"cluster",narration,narrative_role:"Plot cases",visual_intent:"Show their distribution",mood:"calm",
    data_claims:["Surveyed cases are shown."],assets:[art,{...art,id:"second",role:"support"}]};
  const plan={schema_version:"scene-plan-v1",title:"The square",topic_domain:"Research",source_type:"hybrid",beats:[
    {...beat,points:{cue:"plots the cases",places:[[0,0,99]],near:{lat:0,lon:0,cue:"public square"}}},
    {...beat,id:"context",shot:"collage"},
    {...beat,id:"return",points:{same_as:"plot",near:{lat:0,lon:0}}},
  ]};
  assert.ok(validatePlan(plan,{points}).errors.some(e=>e.message.includes("copy the published source")));
  materializePlan(plan,{points,corpus:""});
  assert.deepEqual(plan.beats[0].points.places,points.places);
  assert.deepEqual(plan.beats[2].points.near,{lat:51.5,lon:-0.1});
  assert.deepEqual(validatePlan(plan,{points}).errors,[]);
  assert.ok(validatePlan(plan).errors.some(e=>e.message.includes("published point data supplied")));
  plan.beats[2].points.same_as="missing";
  assert.ok(validatePlan(plan,{points}).errors.some(e=>e.message.includes("earlier cluster beat")));
  delete plan.beats[2].points;
  assert.ok(validatePlan(plan,{points}).errors.some(e=>e.path==="$.beats[2].points"));
});

test("a whole plan is made from saved replies, with its slips put right and nothing invented", async () => {
  const script="On 23 September 1999 the orbiter passed behind the planet and was never heard from again. The ground software reported each push in pound-force seconds. The navigation software expected newton-seconds. The craft arrived at about 57 kilometres when it needed to stay above 80. It was lost in the atmosphere that day.";
  const parts=["On 23 September 1999 the orbiter passed behind the planet and was never heard from again by anybody on the ground.",
    "The ground software reported each push in pound-force seconds, and the navigation software expected newton-seconds for every one.",
    "The craft arrived at about 57 kilometres when it needed to stay above 80, and nobody had checked the units.",
    "It was lost in the atmosphere that same day, and the orbiter was never heard from again after it."];
  const library={list:"p1, p2",pictures:new Map([["p1",{name:"orbiter",subject:"a gold spacecraft with one solar wing and a dish antenna",medium:"photo",era:"1999",group:"a"}],
    ["p2",{name:"sheet",subject:"a blank sheet of printer paper with punched holes along both edges",medium:"photo",era:"1999",group:"b"}]])};
  const scene=(shot,extra)=>({shot,seen:"The craft is there.",mood:"calm",purpose:"Tell it",claims:["It happened."],...extra});
  const craft=cue=>({cast:"craft",cue}), sheet=cue=>({cast:"sheet",cue});
  const scenes={1:scene("hero",{assets:[craft("the orbiter passed")]}),
    2:scene("document",{assets:[sheet("navigation software")],claims:["This document is illustrative."],document:{title:"Ground software",lines:["pound-force seconds","newton-seconds"],key_line:"newtons",cue:"pound-force seconds"}}),
    3:scene("scale",{assets:[craft("about 57 kilometres"),sheet("above 80")],scale:[{label:"arrived",value:57,display:"57",cue:"57 kilometres"},{label:"made up",value:12,display:"12",cue:"above 80"}]}),
    4:scene("headline",{assets:[craft("the orbiter was never"),sheet("It was lost")]})};
  const asked=[], replies={
    read:()=>({meant_to_be:"A craft was sent to another planet",spoiler:"units",steps:[{happens:"It was lost",seems:"",but:""}],openings:[]}),
    tell:()=>"Lost\n\n"+parts.join("\n\n"),
    check:n=>n?{claims:[],errors:[]}:{claims:[[1,"never heard from again","never heard from again"],[3,"nobody had checked the units","none"]],errors:[]},
    mend:()=>JSON.stringify({3:"The craft arrived at about 57 kilometres, and it needed to stay above 80 for the whole of its pass."}),
    stage:n=>n?{scenes:{}}:{world:{time:"1999",place:"Mars",look:"dark"},cast:{craft:{library:"p1",shows:"a gold spacecraft"},sheet:{library:"p2",shows:"a blank sheet"}},scenes},
    watch:()=>({scenes:{1:"A craft is lost"}}), compare:()=>({missed:[],understood:.9})};
  const request=async stage=>{ const n=asked.filter(s=>s===stage).length; asked.push(stage); return {data:replies[stage](n)}; };
  const {plan,checked}=await compilePlan({sourceType:"plain_script",corpus:script,keyFacts:[],prompt:{script},library},{usage:[],request});
  assert.deepEqual(checked.errors,[]);
  assert.ok(!JSON.stringify(plan).includes("nobody had checked"));
  assert.deepEqual(plan.beats.map(b=>b.shot),["hero","document","collage","collage"]);
  assert.equal(plan.beats[1].assets[0].document.key_line,"pound-force seconds");
  assert.equal(asked.filter(s=>s==="mend").length,1);
});

test("without the address of our own model the planner stops before any call", async () => {
  const kept=process.env.PLANNER_MODEL_URL, real=globalThis.fetch; let calls=0;
  delete process.env.PLANNER_MODEL_URL; globalThis.fetch=async()=>{ calls++; throw new Error("no"); };
  try { await assert.rejects(compilePlan({sourceType:"plain_script",corpus:"x",prompt:{script:"x"}}),/PLANNER_MODEL_URL/); }
  finally { globalThis.fetch=real; if(kept!==undefined) process.env.PLANNER_MODEL_URL=kept; }
  assert.equal(calls,0);
});
