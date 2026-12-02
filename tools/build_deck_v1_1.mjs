import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const root=path.resolve('.');
const runtime='C:/Users/hb/.cache/codex-runtimes/codex-primary-runtime/dependencies';
process.env.RUNTIME_NODE_MODULES=runtime+'/node/node_modules';
const skill='C:/Users/hb/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations';
const {Presentation,PresentationFile}=await import(pathToFileURL(runtime+'/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs').href);
const {finalizePresentation,applyPresentationChartFont}=await import(pathToFileURL(skill+'/container_tools/artifact_tool_utils.mjs').href);
const deck=Presentation.create({slideSize:{width:1600,height:900}});
const font='Microsoft YaHei';
const C={ink:'#14313f',teal:'#087f83',muted:'#6b838e',pale:'#edf5f4',navy:'#102b38'};
const add=JSON.parse(await fs.readFile('evidence/npu/Add_910B_v2.json','utf8'));
const ca=JSON.parse(await fs.readFile('evidence/npu/Add_910C_v2.json','utf8'));
const cr=JSON.parse(await fs.readFile('evidence/npu/ReLU_910C_v2.json','utf8'));
const relu=JSON.parse(await fs.readFile('evidence/npu/ReLU_910B_v2.json','utf8'));
const output=path.join(root,'deliverables/v1.1/KernelSwarm_复赛答辩.pptx');
const renderDir=path.join(root,'.build/deck-render-v1.1');
await fs.mkdir(renderDir,{recursive:true});

function text(slide,value,x,y,w,h,size=28,color=C.ink,bold=false){
  const t=slide.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  t.text=value;t.text.style={typeface:font,fontSize:size,color,bold,verticalAlignment:'middle'};return t;
}
function page(title,sub=''){
  const s=deck.slides.add();s.background.fill='#ffffff';
  text(s,title,88,63,1410,75,44,C.ink,true);
  if(sub)text(s,sub,90,145,1410,55,23,C.muted);
  const n=deck.slides.items.length;
  text(s,'KernelSwarm 算子蜂群',90,848,500,27,16,C.muted);
  text(s,String(n).padStart(2,'0'),1440,848,60,27,16,C.muted);
  return s;
}
function paragraph(s,title,body,x,y,w=610){text(s,title,x,y,w,56,32,C.teal,true);text(s,body,x,y+72,w,140,28,C.ink);}
async function shot(s,name,x,y,w,h){return s.images.add({blob:new Uint8Array(await fs.readFile(path.join(root,'.build/screens',name+'.jpg'))),contentType:'image/jpeg',alt:'KernelSwarm 实际运行界面 '+name,fit:'contain',position:{left:x,top:y,width:w,height:h}});}
function table(s,rows,widths,y=240,height=500){
 const t=s.tables.add({rows:rows.length,columns:rows[0].length,left:90,top:y,width:1420,height,columnWidths:widths,values:rows});
 t.borders.assign({fill:'#d9e2e5',width:1,style:'solid'});
 for(let r=0;r<rows.length;r++)for(let c=0;c<rows[0].length;c++){
  const cell=t.getCell(r,c);cell.fill=r===0?'#dfeded':r%2?'#ffffff':'#f5f9f9';
  cell.text.style={typeface:font,fontSize:23,bold:r===0,color:C.ink,verticalAlignment:'middle'};
 }
 return t;
}

// Cover uses typography, with no stock imagery or invented engineering illustration.
{
 const s=deck.slides.add();s.background.fill=C.navy;
 text(s,'算子蜂群',100,170,1200,120,80,'#ffffff',true);
 text(s,'KernelSwarm',100,310,1320,110,80,'#3bd1ba',true);
 text(s,'昇腾算子工程的证据驱动工作流',105,475,1310,65,36,'#d5e4e9');
 text(s,'天空属于哈夫卡队',108,686,1000,45,26,'#d5e4e9');
 text(s,'openJiuwen 智能体创新大赛 · 复赛 DEMO · 2026.11',108,747,1300,45,23,'#90adb9');
 s.speakerNotes.text='介绍：这是初赛算子蜂群 KernelSwarm 的可运行复赛版本。我们聚焦可接续流程、正确性门禁和实测证据。项目当前提供本地交互原型和独立 NPU 工程，两种执行来源在产品与报告中明确标注。';
}
{
 const s=page('算子开发中的工程交接','面向昇腾算子工程师、ISV 与高校开发者');
 paragraph(s,'流程分散','需求、实现、验证和性能日志分布在不同工具中，交接时容易遗漏版本与验收条件。',90,245,640);
 paragraph(s,'结果难复现','只有代码或一个加速数字，后续工程师很难还原测试输入、比较基线和运行环境。',850,245,640);
 paragraph(s,'失败反馈缺少约束','性能比较必须建立在数值正确的候选上。失败需要留下现场，并中止后续采纳。',90,520,640);
 paragraph(s,'经验缺少验证上下文','保存算子、形状、设备和原始证据。\n新任务需要重新验证。',850,520,640);
 s.speakerNotes.text='这是我们从初赛方案与现有原型中提取的目标问题，尚未进行行业规模问卷。产品首先服务有真实昇腾算子任务的小团队，后续用试点任务验证节时和复现收益，不虚构客户数据或市场规模。';
}
{
 const s=page('可操作的算子工作台','描述需求后，规格、先验和设计先行，人工确认后进入执行');
 await shot(s,'01_workbench',90,225,1110,595);
 text(s,'真实执行',1250,280,280,50,32,C.teal,true);
 text(s,'CPU 数值计算\nAscend C 工程生成\n结构化执行轨迹',1250,350,280,180,27);
 text(s,'来源明确',1250,585,280,50,32,C.teal,true);
 text(s,'本地任务与\n910B 实测记录\n分别展示',1250,655,280,140,27);
 s.speakerNotes.text='这是实际网页截图，不是静态原型图。默认本地任务采用 NumPy CPU 计算；NPU 证据页显示独立上板采集结果。用户可以输入不同的受支持形状、预算和容差，查看阶段状态并下载工程。截图来源：本项目实际运行界面。';
}
{
 const s=page('系统架构与实际生态接入','openJiuwen 0.1.21 负责工作流节点执行，项目负责持久化与审批');
 table(s,[['层次','当前实现','验证方式'],['交互','Web 工作台、证据页、技能与经验页','浏览器实际操作'],['编排','Workflow / WorkflowComponent / Start / End','实际 SDK 运行回执'],['执行','规则规格、NumPy、Ascend C 直调工程','数值与实机结果'],['证据','任务快照、事件、原始采样、SHA-256','下载包逐文件校验']], [185,815,420],235,460);
 text(s,'当前角色是领域工具组件，不依赖外部 LLM。WorkSwarm / A2A 为后续扩展。',90,750,1420,50,25,C.muted);
 s.speakerNotes.text='这里仅列已使用的 SDK 公开 API。我们没有把自建 JSON 经验库描述为 SDK Memory，也没有把七个规则组件描述为七个 LLM 自主推理 Agent。实际集成见 src/kernelswarm/oj_runtime.py、evidence/validation/openjiuwen_integration.json。SDK 官方来源：https://gitcode.com/openJiuwen/agent-core，版本：https://pypi.org/project/openjiuwen/0.1.21/。';
}
{
 const s=page('七个角色的输入与交付','确认前后分为两段图，任务中断后读取磁盘阶段检查点');
 table(s,[['阶段','领域角色','交付与门禁'],['01 规格','规格 Agent','算子、形状、FP32 与容差契约'],['02 先验','先验 Agent','同设备经验与固定 commit 仓库路径'],['03 设计','设计 Agent','分块与尾块设计，等待人工确认'],['04 实现','实现 Agent','参考计算与 Add / ReLU NPU 工程'],['05 验证','验证 Agent','混合容差门禁，失败即停止'],['06 优化','性能 Agent','候选精度回归与重复实测'],['07 交付','交付 Agent','工程包、原始数据与验证经验']], [210,300,910],225,560);
 s.speakerNotes.text='前一段图执行三个节点后落盘并等待确认，后一段图在批准后执行四个节点。失败直接阻断后继节点。检查点与取消状态由应用层维护，支持重启接续。这里的自动接续范围是最近完成的阶段，未完成阶段重新执行。';
}
{
 const s=page('精度失败后立即停止','故障演示明确向尾部注入偏差，验证组件识别后拒绝继续');
 await shot(s,'05_fault_gate',90,235,1030,570);
 text(s,'混合容差',1170,265,360,50,32,C.teal,true);
 text(s,'绝对误差与相对误差\n逐元素判定\nFP64 独立参考',1170,335,350,170,27);
 text(s,'失败现场保留',1170,560,360,50,32,C.teal,true);
 text(s,'可查看失败用例\n不执行性能搜索\n不沉淀成功经验',1170,630,350,170,27);
 s.speakerNotes.text='故障注入只在本地 CPU 路径进行，候选输出最后一个元素增加 0.25。验证失败后不进入 optimize 和 deliver，也不会污染成功经验库。实际精度规则是 abs(actual-reference) <= atol + rtol*abs(reference)，另检查有限输出。边界规模包括 1、7、8、15、16、31、32、33、127、255、256、257、1023、1024、1025 及任务规模。';
}
{
 const s=page('910B4 上的 Ascend C 直调工程','真实编译与回读校验，保留每一步的命令和日志');
 await shot(s,'06_npu_terminal',90,230,1050,580);
 text(s,'已验证环境',1190,275,330,50,32,C.teal,true);
 text(s,'Ascend 910B4\nCANN 9.2.1\naarch64 Linux\nPython 3.11.18',1190,350,330,200,27);
 text(s,'核心实现',1190,615,330,50,32,C.teal,true);
 text(s,'32B 对齐分核\nDataCopyPad\n尾块处理与返回值检查',1190,685,330,130,27);
 s.speakerNotes.text='独立 NPU 工程覆盖 Add 和 ReLU。内核使用 TQue 与队列同步，主机程序执行 ACL 内存管理、启动、同步和结果回读。截图来自用户授权的 AtomGit Notebook，源文件摘要与结果 JSON 一致。没有 msprof 或 mssanitizer 通过结论，设备计时通过 ACL 事件完成。源数据：evidence/npu/Add_910B_v2.json、ReLU_910B_v2.json。';
}
{
 const s=page('实测候选比较','1,048,576 个 FP32 元素，设备事件耗时中位数，单位 µs');
 const chart=s.charts.add('bar',{
  position:{left:90,top:255,width:1020,height:480},
  categories:['1024 / 8 核 / 1 缓冲','2048 / 20 核 / 2 缓冲','4096 / 20 核 / 2 缓冲'],
  series:[{name:'Add',values:add.candidates.slice(1).map(x=>x.median_us),fill:C.teal},
          {name:'ReLU',values:relu.candidates.slice(1).map(x=>x.median_us),fill:'#88a7b2'}],
  hasLegend:true,legend:{position:'bottom',textStyle:{typeface:font,fontSize:23}},
  barOptions:{direction:'column',grouping:'clustered',gapWidth:100},
  dataLabels:{showValue:true,position:'outEnd',textStyle:{typeface:font,fontSize:22}},
  xAxis:{textStyle:{typeface:font,fontSize:21}},
  yAxis:{minimumScale:0,maximumScale:40,textStyle:{typeface:font,fontSize:21},majorGridlines:{fill:'#e6ecee',width:1,style:'solid'}},
  chartFill:'#ffffff',plotAreaFill:'#ffffff',
 });
 applyPresentationChartFont(chart,{fontFamily:font});
 text(s,'5.52×',1170,275,330,100,74,C.teal,true);text(s,'Add 相对起始配置',1170,385,350,55,27);
 text(s,'5.19×',1170,495,330,100,74,C.teal,true);text(s,'ReLU 相对起始配置',1170,605,350,55,27);
 text(s,'基线是本项目 8 核配置。两种算子各通过 30 组边界回归，不代表优于官方算子库。',90,770,1420,52,24,C.muted);
 s.speakerNotes.text='910B v2 原始数据保存在对应 JSON，最佳 Add 6.170、ReLU 6.303 微秒。5 次预热，9 组采样，每组串行执行 20 次，ACL 设备事件计时除以执行次数，排除主机分配与传输。比较同时改变核数、分块和缓冲分配，不能归因于单一策略。不将单核 tile=256 的慢速对照用于报告加速比。来源：evidence/npu/Add_910B_v2.json 与 ReLU_910B_v2.json，2026-11-26 采集。';
}
{
 const s=page('真实 CANN 仓库成为任务依据','8 个仓库，24,734 条相关代码与文档路径，固定 commit 后离线检索');
 await shot(s,'10_repositories',90,225,1110,595);
 text(s,'跨平台关联',1250,275,280,50,32,C.teal,true);
 text(s,'GitCode\nGitee\nGitHub',1250,345,280,160,27);
 text(s,'引用可追溯',1250,570,280,50,32,C.teal,true);
 text(s,'commit 与 blob 摘要\n任务自动保留引用\n人工核对适配条件',1250,640,280,150,27);
 s.speakerNotes.text='固定 commit 的路径检索，不是全文语义搜索。任务自动导出 repository_references.json。公开索引见 src/kernelswarm/data/repositories.json 及 evidence/repositories/catalog.json。未自动采用或执行第三方代码。旧 Gitee ascendc-api-adv 标注停止维护。截图为实际检索页面。';
}
{
 const s=page('完成度与验证覆盖','89 项工作区回归通过，其中 43 项为新增产品与实际 SDK 测试');
 table(s,[['能力','本次验证','交付证据'],['工作流与门禁','SDK 顺序、失败传播、人工确认','SDK 回执与测试记录'],['数值正确性','3 种 CPU 算子、错误注入拦截','precision.json'],['恢复与任务隔离','重启接续、并发、取消保护','产品测试'],['NPU 工程','Add / ReLU 编译运行、边界回归','原始日志与采样'],['可追溯交付','下载 ZIP、逐文件 SHA-256','manifest.json']], [260,700,460],235,490);
 text(s,'免安装版可离线体验。源码版支持 Python 3.11–3.13，实际编排后端在界面标注。',90,760,1420,55,25,C.muted);
 s.speakerNotes.text='工作区完整回归包含原有 46 项和新增 43 项。独立交付包只携带新的 43 项产品测试，未安装 SDK 时真实 SDK 测试会跳过。本次开发环境已安装 0.1.21，真实集成测试通过。报告同时披露第三方 SDK 的弃用告警，不把告警消失作为功能正确性的证据。';
}
{
 const s=page('先服务有真实算子任务的小团队','商业价值由用户任务验证，不预设未经验证的收入与提效数字');
 paragraph(s,'首批用户','昇腾算子开发团队、算子库维护者与高校实验室。\n围绕可复现验收与工程交接建立试点。',90,245,640);
 paragraph(s,'收费假设','团队订阅、私有部署与工程支持。\n价格、付费意愿与服务成本通过试点验证。',850,245,640);
 paragraph(s,'试点设计','2 个团队，每队 10 项真实任务。\n对比人工与工作流辅助的完成情况。',90,530,640);
 paragraph(s,'验证指标','完成时间、首次验收通过率、复现成功率与证据齐备率，记录任务复杂度与失败原因。',850,530,640);
 s.speakerNotes.text='本页为商业假设与后续试点计划。当前没有客户、收入、人工节时对照实验或市场规模验证。产品潜在价值来自减少交接遗漏、失败现场可复盘和跨人员复现。我们将用真实任务的对照记录验证，而不是从两个算子的微基准推导整体开发效率。';
}
{
 const s=page('910B 与 910C / A3 均完成实机验证','相同源码、候选与输入，各算子 30 个不同边界规模通过');
 table(s,[['环境','Add 基线 / 最佳 µs','ReLU 基线 / 最佳 µs'],['910B4 / CANN 9.2.1',`${add.baseline_us.toFixed(3)} / ${add.best_us.toFixed(3)}`,`${relu.baseline_us.toFixed(3)} / ${relu.best_us.toFixed(3)}`],['Ascend910_9362 / CANN 9.3.0',`${ca.baseline_us.toFixed(3)} / ${ca.best_us.toFixed(3)}`,`${cr.baseline_us.toFixed(3)} / ${cr.best_us.toFixed(3)}`]], [560,430,430],245,295);
 text(s,'设备身份由运行时记录',90,595,1420,50,32,C.teal,true);
 text(s,'固定输入并保留 SHA-256，证据导入核对日志、样本及数值一致性。',90,665,1420,55,28);
 text(s,'CANN 与编译器版本不同，严格比较门禁拒绝将耗时差直接归因于芯片。',90,755,1420,60,26,C.muted);
 s.speakerNotes.text='A3 实测使用用户提供的 CANNLab，逻辑设备1，运行时 SoC Ascend910_9362。npu-smi 另一芯片显示 Alarm，原始状态保留，不视为独占无干扰环境。所有 v2 源码 SHA-256 相同，设备端精度回读和30组不同规模边界通过。数据见 evidence/npu/*_v2.json。这里展示环境观察，不计算 B/C 芯片加速比。';
}
{
 const s=page('能力边界与下一步','本次提交以已运行能力和证据为验收基准');
 table(s,[['范围','本次实现','后续验证'],['算子','CPU：Add / ReLU / GELU tanh\nNPU：Add / ReLU FP32','更多算子与融合任务'],['编排','SDK Workflow 与领域工具组件','LLM 受控工具调用与 WorkSwarm'],['执行','本地交互与独立 NPU 工程','Notebook / SSH 在线连接器'],['工程质量','精度门禁、原始采样与哈希','mssanitizer、NPU CI 与生产隔离']], [210,720,490],240,425);
 text(s,'交付',90,715,220,50,31,C.teal,true);
 text(s,'可运行原型    中文演示视频    可编辑答辩 PPT    技术报告与原始证据',90,780,1420,50,27);
 s.speakerNotes.text='结束时邀请评委实际创建任务、触发精度失败并查看可下载证据。已实现和后续规划分开列出。历史初赛的广泛 Skill 库、跨设备永续 Agent 与自动上库构想是路线图，不是本版本已经完成的功能。四项提交材料依据官网 DEMO 要求，核对日期 2026-11-26：https://developer.huaweicloud.com/competition/information/1300000328/circumstance。';
}

for(let i=0;i<deck.slides.items.length;i++){
 const png=await deck.export({slide:deck.slides.items[i],format:'png',scale:1});
 await fs.writeFile(path.join(renderDir,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const draft=path.join(root,'.build/deck-candidate-v1.1.pptx');
await (await PresentationFile.exportPptx(deck)).save(draft);
const result=await finalizePresentation({
 workspaceDir:root,candidatePath:draft,finalPath:output,
 pythonExecutable:runtime+'/python/python.exe',
 integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',
 layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',
 layoutArgs:['--expected-slide-size-emu','15240000,8572500','--validate-bullet-geometry','--validate-heading-fit',...[4,5,10,12,13].flatMap(n=>['--require-native-table-slide',String(n)])],
 requiredNativeTableOwnerSlides:[4,5,10,12,13],requiredNativeChartOwnerSlides:[8],
 materializeLiteralChartWorkbooks:true,
 fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,
 receiptPath:path.join(root,'.build/deck-validation-'+Date.now()+'.json'),
});
console.log(JSON.stringify(result));
