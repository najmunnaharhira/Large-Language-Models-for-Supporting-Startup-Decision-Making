import {getLlama,LlamaChatSession} from "node-llama-cpp";
import {createHash} from "node:crypto";
import {createReadStream,readFileSync} from "node:fs";
import {createInterface} from "node:readline";
import {fileURLToPath} from "node:url";
process.chdir(fileURLToPath(new URL("..",import.meta.url)));
const hash=createHash("sha256");
for await(const chunk of createReadStream("candidate.gguf"))hash.update(chunk);
if(hash.digest("hex")!=="6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e")throw Error("Unexpected snapshot");
const l=await getLlama({gpu:false,build:"never",logLevel:"error"});
if(l.llamaCppRelease.release!=="v1.0.0"||process.version!=="v24.11.1")throw Error("Runtime changed");
const model=await l.loadModel({modelPath:"candidate.gguf",gpuLayers:0});
for await(const line of createInterface({input:process.stdin})){
 const req=JSON.parse(line);
 let ctx,receipt={id:req.id,started:new Date().toISOString()};
 const start=performance.now();
 try{
 ctx=await model.createContext({contextSize:4096,sequences:1});
 const seq=ctx.getSequence();
 const session=new LlamaChatSession({contextSequence:seq,systemPrompt:"Use only the supplied case and instructions."});
 if(session.chatWrapper.wrapperName!=="Qwen")throw Error("Unexpected chat template");
 const r=await session.promptWithMeta(req.text,{temperature:0,seed:42,maxTokens:32});
 Object.assign(receipt,{text:r.responseText,finish:r.stopReason,tokens:seq.tokenMeter.getState()});
 }catch(e){receipt.error=String(e)}
 finally{if(ctx)await ctx.dispose()}
 receipt.duration_ms=performance.now()-start;
 console.log(JSON.stringify(receipt));
}
await model.dispose();await l.dispose();
