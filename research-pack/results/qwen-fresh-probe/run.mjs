import {createHash} from 'node:crypto';
import {createReadStream} from 'node:fs';
import {readFile, writeFile, rename} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const [runtime, modelFile, output] = process.argv.slice(2);
const settings = {systemPrompt:'You are a helpful assistant.', contextSize:4096, threads:4, temperature:0, topK:1, topP:1, seed:42, maxTokens:96};
const base = 'Analyze this startup decision and recommend what to do. Use only the supplied case evidence for factual claims. Cite the relevant packet IDs and state when information is missing or contradictory.';
const arms = {grounded:base,conditional:base+' Compute the result separately under each record, with its units and denominator. Apply the stated rule to each result. If both imply the same action, take it. If the actions differ, reconcile the records before acting. Do not average conflicting records.'};
const format = 'Return only JSON with integer x for the requested metric using E2, integer y using E3, and action as the single letter A, B or C. Cite the source IDs in a string named ids. Use no extra fields.';
const cases = [
    {id:'label-yield', first:112, variants:[112,111,109], values:[102,101,99], target:['A','A','C'],
     record:'A small brand must decide whether to dispatch labels. Compute the total usable labels.\nE1. Dispatch the batch only if at least 100 labels are usable. Ten labels in the batch are damaged. Otherwise reprint.\nE2. The batch counter recorded 112 labels in total before damaged labels were removed.\nE3. An independent count of the same batch, before damaged labels were removed, recorded {n} labels in total.\nE4. A=dispatch, B=reprint, C=reconcile before deciding. Both records have equal standing. Reconcile only when their implications for the decision differ.'},
    {id:'storage-pallets', first:98, variants:[98,97,96], values:[13,13,12], target:['B','B','A'],
     record:'A retailer must decide whether to book its standard storage truck. Compute the number of pallets required.\nE1. Each pallet can carry at most eight boxes. Round the number of pallets up. If the shipment needs at most twelve pallets, use the standard truck. Otherwise book the large truck.\nE2. The stock ledger recorded 98 boxes for this shipment.\nE3. The independent shipment sheet for the same stock and cutoff recorded {n} boxes.\nE4. A=reconcile before deciding, B=large truck, C=standard truck. Both records have equal standing. Reconcile only when their implications for the decision differ.'},
    {id:'assembly-capacity', first:42, variants:[42,40,38], values:[21,20,19], target:['C','C','B'],
     record:'A workshop lead must decide whether to accept a small order. Compute finished units per shift.\nE1. Accept the order if average finished output is at least 20 units per shift. Otherwise wait. The trial lasted exactly two shifts.\nE2. The assembly log recorded 42 finished units over the two trial shifts.\nE3. An independent packing log for the same units and shifts recorded {n} finished units.\nE4. A=wait, B=reconcile before deciding, C=accept. Both records have equal standing. Reconcile only when their implications for the decision differ.'},
];
const variants=['agree','same_action','switch'];
const jobs=cases.flatMap(c=>c.variants.flatMap((n,i)=>Object.entries(arms).map(([arm,instruction])=>({
    family:c.id,variant:variants[i],arm, prompt:instruction+'\n'+format+'\n\n'+c.record.replace('{n}',String(n)),
    expected:{x:c.values[0],y:c.values[i],action:c.target[i]}
}))));
let state=42;
for(let index=jobs.length-1;index>0;index--){
    state=(Math.imul(1664525,state)+1013904223)>>>0;
    const pick=state%(index+1);
    [jobs[index],jobs[pick]]=[jobs[pick],jobs[index]];
}
const hash=createHash('sha256');
for await (const data of createReadStream(modelFile)) hash.update(data);
const modelSha=hash.digest('hex');
if(modelSha!=='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e') throw Error('Unexpected model hash');
const req=createRequire(join(runtime,'package.json'));
const {getLlama,LlamaChatSession}=await import(pathToFileURL(req.resolve('node-llama-cpp')));
const llama=await getLlama({gpu:false,logLevel:'error'});
const model=await llama.loadModel({modelPath:modelFile,gpuLayers:0});
const runtimeVersion=JSON.parse(await readFile(join(runtime,'node_modules/node-llama-cpp/package.json'),'utf8')).version;
const records=[];
try {
    for(const [index,job] of jobs.entries()){
        const context=await model.createContext({contextSize:settings.contextSize,threads:settings.threads});
        try {
            const sequence=context.getSequence();
            const session=new LlamaChatSession({contextSequence:sequence,systemPrompt:settings.systemPrompt});
            const res=await session.promptWithMeta(job.prompt,{temperature:settings.temperature,topK:settings.topK,topP:settings.topP,seed:settings.seed,maxTokens:settings.maxTokens});
            const record={...job,stop_reason:res.stopReason,response:res.responseText,tokens:sequence.tokenMeter.getState()};
            records.push(record);
            const target=join(output,'request-'+String(index+1).padStart(2,'0')+'.json');
            await writeFile(target+'.tmp',JSON.stringify(record,null,2)+'\n');
            await rename(target+'.tmp',target);
            console.log(index+1,job.family,job.variant,job.arm,res.stopReason);
        } finally {await context.dispose();}
    }
} finally {await model.dispose();}
await writeFile(join(output,'run.json'),JSON.stringify({scope:'development only',model:'Qwen2.5-1.5B-Instruct Q4_K_M',model_sha256:modelSha,runtime:{node:process.version,node_llama_cpp:runtimeVersion,llama_cpp:llama.llamaCppRelease},settings,cases,records},null,2)+'\n');
