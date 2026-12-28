// Run beside the pinned node-llama-cpp installation. No study text is generated.
import { getLlama, LlamaChatSession } from "node-llama-cpp";
import { createReadStream, readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import assert from "node:assert/strict";

const [file, preview] = process.argv.slice(2);
const hash = createHash("sha256");
for await (const block of createReadStream(file)) hash.update(block);
const snapshot = hash.digest("hex");
assert([
  "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
  "406ef000efa9ac8e34cee98aac6af00fcbd0c0287288642c034b7501d416bf8d"
].includes(snapshot));
const prompts = JSON.parse(readFileSync(preview, "utf8"));
assert.equal(prompts.length, 351);
assert.equal(new Set(prompts.map(p => p.text)).size, 351);
for (const p of prompts) {
  assert.equal(createHash("sha256").update(p.text).digest("hex"), p.sha256);
}
const promptSet = createHash("sha256").update(prompts.map(p => p.sha256).sort().join("\n")).digest("hex");
const warnings = [];
const llama = await getLlama({gpu:false, build:"never", logLevel:"warn",
  logger(level, message) {
    if (level === "warn" || level === "error") {
      warnings.push(message);
      console.error(level, message);
    }
  }
});
const options = {temperature:0, seed:42, maxTokens:1400};
const systemPrompt = "Use only the supplied case and instructions.";
const result = {snapshot, promptSet, node:process.version, backend:llama.llamaCppRelease, options,
                warnings, probes:[], context:4096};
try {
  const model = await llama.loadModel({modelPath:resolve(file), gpuLayers:0});
  result.eos = model.tokens.eos;
  assert.equal(result.eos, 151645);
  result.flags = [128247,151643,151644,151645].map(id =>
    [id, model.isSpecialToken(id), model.isEogToken(id)]);
  result.boundaries = ["</s>", "a</s>b", "<|im_end|>", "<|endoftext|>", "OK"].map(s =>
    [model.tokenize(s, false), model.tokenize(s, true)]);
  for (const arm of ["baseline","evidence-only","structured"]) {
    const context = await model.createContext({contextSize:4096,sequences:1});
    try {
      const seq = context.getSequence();
      const session = new LlamaChatSession({contextSequence:seq,systemPrompt});
      const wrapper = session.chatWrapper;
      assert.equal(wrapper.wrapperName,"Qwen");
      if (!result.tokenHash) {
        const ids = prompts.map(({text}) => wrapper.generateContextState({chatHistory:[
          {type:"system",text:systemPrompt},{type:"user",text},{type:"model",response:[]}
        ]}).contextText.tokenize(model.tokenizer));
        result.tokenHash = createHash("sha256").update(JSON.stringify(ids)).digest("hex");
        result.maxInput = Math.max(...ids.map(row => row.length));
        result.withTarget = ids.filter(row => row.includes(128247)).length;
        assert(result.maxInput + options.maxTokens < result.context);
      }
      const reply = await session.promptWithMeta("Connectivity test "+arm+". Reply only with OK.", options);
      assert.equal(reply.responseText.trim(),"OK");
      assert.equal(reply.stopReason,"eogToken");
      result.probes.push([arm,reply.responseText,reply.stopReason,seq.tokenMeter.getState()]);
    } finally { await context.dispose(); }
  }
  await model.dispose();
} finally { await llama.dispose(); }
console.log(JSON.stringify(result));
