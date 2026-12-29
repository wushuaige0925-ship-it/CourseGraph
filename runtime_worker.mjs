// 本地推理进程。stdin/stdout 传输 JSON，不开放模型端口。
import {getLlama, LlamaCompletion} from "./runtime/node_modules/node-llama-cpp/dist/index.js";
import {fileURLToPath} from "node:url";
import {createInterface} from "node:readline";
const llama=await getLlama({gpu:false,build:"never",progressLogs:false,logLevel:"error"});
const model=await llama.loadModel({modelPath:fileURLToPath(new URL("./runtime/Qwen3-1.7B-Q8_0.gguf",import.meta.url))});
const context=await model.createContext({contextSize:4096,threads:6,sequences:1});
const completion=new LlamaCompletion({contextSequence:context.getSequence()});
const send=x=>process.stdout.write("COURSEGRAPH "+JSON.stringify(x)+"\n");
for await(const line of createInterface({input:process.stdin})) {
  try {
    const {system,question,choices,limit}=JSON.parse(line);
    const msg=(role,t)=>"<|im_start|>"+role+"\n"+t+"<|im_end|>\n";
    const prefix=msg("system",system)+msg("user",question+"\n/no_think")+"<|im_start|>assistant\n<think>\n\n</think>\n\n";
    const grammar=choices?.length ? await llama.createGrammar({grammar:'root ::= '+choices.map(c=>JSON.stringify(c)).join(' | ')+'\n'}):undefined;
    const tokens=model.tokenize(prefix,true);
    if(tokens.length>3600) throw Error("输入超过本地上下文上限");
    const text=await completion.generateCompletion(tokens,{
      temperature:0,maxTokens:limit,grammar,seed:73,
      customStopTriggers:["<|im_end|>","<|im_start|>"]
    });
    send({text:text.trim()});
  }catch(e){send({error:String(e)});}
}
await context.dispose();await model.dispose();await llama.dispose();

