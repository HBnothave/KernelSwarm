import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const root=path.resolve('.');
const runtime='C:/Users/hb/.cache/codex-runtimes/codex-primary-runtime/dependencies';
process.env.RUNTIME_NODE_MODULES=runtime+'/node/node_modules';
const skill='C:/Users/hb/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations';
const {PresentationFile,FileBlob}=await import(pathToFileURL(runtime+'/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs').href);
const {finalizePresentation}=await import(pathToFileURL(skill+'/container_tools/artifact_tool_utils.mjs').href);
const out=path.join(root,'deliverables/v1.2');
const input=path.join(out,'KernelSwarm_复赛答辩_官方模板版.pptx');
const deck=await PresentationFile.importPptx(await FileBlob.load(input));
const before=await deck.inspect({kind:'slide,textbox,image,table,notes',maxChars:150000});
const records=before.ndjson.trim().split('\n').map(s=>JSON.parse(s));
await fs.writeFile('.build/release-deck-before.ndjson',before.ndjson);
for(const item of records.filter(x=>x.kind==='textbox')){
  const target=deck.resolve(item.id);
  const isTitle=(item.style?.fontSize||0)>=34;
  target.text.style={...item.style,typeface:isTitle?'SimSun':'SimHei',color:isTitle?'#151619':item.style?.color==='#1D6687'?'#454950':item.style?.color||'#243649'};
  if(item.text.includes('① 输入需求')) target.text='输入需求\nAdd / ReLU / GELU\nFP32 与张量形状\n\n确认设计\n逐步加载与真实验证\n\n导出工程\n源码、结果与清单';
  if(item.slideIndex===11 && item.text.startsWith('官网未明确')) target.text='当前角色由领域规则与工具组件执行。模型接口与受控工具闭环已实现，真实模型服务尚未配置。';
}
const imageNames={3:'v1_2_home',4:'v1_2_workflow',7:'v1_2_npu',8:'v1_2_repositories'};
for(const item of records.filter(x=>x.kind==='image' && imageNames[x.slideIndex])){
  const target=deck.resolve(item.id),frame=target.frame,crop=target.crop;
  target.replace({blob:new Uint8Array(await fs.readFile('.build/screens/'+imageNames[item.slideIndex]+'.jpg')),contentType:'image/jpeg',alt:'KernelSwarm v1.2 实际运行截图',fit:'contain'});
  target.frame=frame;target.crop=crop;
}
for(const item of records.filter(x=>x.kind==='table')){
  const target=deck.resolve(item.id);
  for(let r=0;r<item.rows;r++)for(let c=0;c<item.cols;c++)target.getCell(r,c).text.style={typeface:'SimHei',fontSize:'17pt',color:'#243649'};
  if(item.slideIndex===11) target.cells.set(4,0,'可选模型策略接口与受限表达式闭环');
  if(item.slideIndex===11) target.cells.set(4,1,'配置真实模型并验证工具调用轨迹');
}
for(const item of records.filter(x=>x.kind==='notes')){
  const target=deck.resolve(item.id);
  let text=item.text;
  if(item.slideIndex===3) text='实际运行的 v1.2 工作台。黑白玻璃材质、原创蜂巢轨道标志、Lucide 图标、宋体标题与黑体正文。每阶段至少展示1秒，方形流光仅为进度呈现，不改变实际执行与测量时间。';
  if(item.slideIndex===4) text+=' 所有阶段均来自实际后端状态。链路展示落后于执行时明确标为“链路展示中”。';
  target.text=text+'\n交付核对：2026-11-27。截图来自本项目真实运行实例，NPU 数据来自 evidence/npu 四份 v2 原始记录。';
}
await fs.mkdir('.build/deck-release',{recursive:true});
for(const [i,slide] of deck.slides.items.entries()){
  const blob=await deck.export({slide,format:'png',scale:1});
  await fs.writeFile('.build/deck-release/slide-'+String(i+1).padStart(2,'0')+'.png',new Uint8Array(await blob.arrayBuffer()));
}
const candidate=path.join(root,'.build/deck-release/candidate.pptx');
await(await PresentationFile.exportPptx(deck)).save(candidate);
const final=path.join(out,'KernelSwarm_复赛答辩_官方模板终稿.pptx');
const receipt=await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:final,pythonExecutable:runtime+'/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','7','--require-native-table-slide','12'],explicitTotalSlideCount:13,requiredNativeTableOwnerSlides:[7,12],verifyArtifactToolImport:true,receiptPath:path.join(root,'.build/deck-release/validation.json')});
console.log(JSON.stringify(receipt));
