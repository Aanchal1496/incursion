// Download the pinned MiniLM revision at setup time. Only local assets are used at inference.
import { mkdir, writeFile, readFile, copyFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { fileURLToPath } from 'node:url'
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const dir='public/reader'
const model=dir+'/models/Xenova/all-MiniLM-L6-v2'
const revision='751bff37182d3f1213fa05d7196b954e230abad9'
await mkdir(model+'/onnx',{recursive:true})
for (const name of ['transformers.min.js','ort-wasm-simd-threaded.jsep.mjs','ort-wasm-simd-threaded.jsep.wasm']) {
  await copyFile('node_modules/@huggingface/transformers/dist/'+name,dir+'/'+name)
}
const files={
  'config.json':'72147e4ff4426ebedbfa2146c4a0999def51a313',
  'tokenizer.json':'c17ed520ed8438736732a54957a69306b8822215',
  'tokenizer_config.json':'37fca74771bc76a8e01178ce3a6055a0995f8093',
  'onnx/model_quantized.onnx':'afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1'
}
for(const [name,expected] of Object.entries(files)){
  const target=model+'/'+name
  function hash(bytes){
    const h=expected.length===64 ? createHash('sha256') : createHash('sha1').update('blob '+bytes.length+'\0')
    return h.update(bytes).digest('hex')
  }
  const existing=await readFile(target).catch(()=>null)
  if(existing && hash(existing)===expected) continue
  const url='https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/'+revision+'/'+name
  const response=await fetch(url,{signal:AbortSignal.timeout(120000)})
  if(!response.ok) throw Error(name+' HTTP '+response.status)
  const data=Buffer.from(await response.arrayBuffer())
  if(hash(data)!==expected) throw Error('Invalid asset: '+name)
  await writeFile(target,data)
  console.log(name,data.length)
}
