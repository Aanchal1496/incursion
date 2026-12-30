// Run all inference inside this tab's worker. Only static same-origin assets are needed.
import { env, pipeline } from './reader/transformers.min.js'
env.allowLocalModels = true
env.allowRemoteModels = false
env.localModelPath = '/reader/models/'
env.useBrowserCache = false
env.backends.onnx.wasm.wasmPaths = new URL('./reader/',self.location.href).href
env.backends.onnx.wasm.numThreads = 1
let model
let vectors = []
let passages = []
const topics = [
  ['Qualifications', 'What previous work experience, eligibility and financial turnover must a bidder demonstrate?'],
  ['Bid security', 'How much earnest money, bank guarantee or security deposit is required?'],
  ['Time limits', 'What is the final date and time for submitting an offer?'],
  ['Scope of supply', 'What product, quantity, dimensions and technical specifications must be supplied?'],
  ['Delivery obligations', 'When and where must the supplier deliver the goods?'],
  ['Competition conditions', 'Does the purchaser require a particular brand, manufacturer or proprietary model?']
]
async function encode(inputs) {
  return (await model(inputs, {pooling:'mean',normalize:true})).tolist()
}
// Prefer the actual figure over boilerplate that points back to a table.
// Display raw cosine similarity even when a nearby value changes result order.
function figureBonus(prompt, text) {
  const fields = [
    [/\b(turnover|revenue)\b/i, /turn\s*over|revenue/i, /\d[\d,.]*\s*(?:lakhs?|crores?|million|inr|rupees)|(?:₹|\brs\.?|\binr)\s*[\d,]+/i],
    [/\b(deadline|closing|last date|final date)\b/i, /end date|deadline|closing|last date/i, /\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}/],
    [/\b(delivery|deliver|arrive)\b/i, /deliver|dispatch/i, /\d+\s*(?:days?|weeks?|months?)/i],
    [/\b(quantity|how many)\b/i, /quantity/i, /\d+/]
  ]
  for(const [intent,key,value] of fields){
    const start=text.search(key)
    if(intent.test(prompt) && start>=0 && value.test(text.slice(start,start+95))) return 0.5
  }
  return 0
}
function best(query, limit, prompt) {
  return vectors.map((v,i)=>({i,score:v.reduce((sum,x,j)=>sum+x*query[j],0)}))
    .map(r=>({...r,rank:r.score+figureBonus(prompt,passages[r.i])}))
    .filter(r=>r.score>=0.25)
    .sort((a,b)=>b.rank-a.rank).slice(0,limit)
}
self.onmessage = async ({data})=>{
  try {
    if(data.texts){
      model=await pipeline('feature-extraction','Xenova/all-MiniLM-L6-v2',{dtype:'q8',device:'wasm',local_files_only:true})
      vectors=[]
      passages=data.texts
      for(let i=0;i<data.texts.length;i+=8){
        vectors.push(...await encode(data.texts.slice(i,i+8)))
        self.postMessage({progress:vectors.length})
      }
    }
    const prompts=data.question ? [['Question',data.question]] : topics
    const queries=await encode(prompts.map(p=>p[1]))
    const matches=queries.flatMap((q,j)=>best(q,data.question?4:1,prompts[j][1]).map(hit=>({...hit,label:prompts[j][0]})))
    self.postMessage({matches})
  } catch (error) {
    console.error('Local model failed',error.message)
    self.postMessage({failed:true})
  }
}
