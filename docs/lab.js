'use strict';
const $=id=>document.getElementById(id), methods=['BM25','E5','RRF','BGE'];
const fmt=x=>x.toLocaleString('vi-VN',{minimumFractionDigits:3,maximumFractionDigits:3});
const avg=xs=>xs.reduce((s,x)=>s+x,0)/xs.length;
let lab,qa,docs,tests,q=46,method=2,selected,top,gold;
function btn(root,str,fn){
  const b=document.createElement('button');b.textContent=str;b.onclick=fn;$(root).append(b);return b;
}
function source(id){
  selected=id;
  $('doc').value=id;
  const d=docs.find(doc=>doc.id===id);
  const a=document.createElement('a');
  a.href=d.source;a.textContent=d.id+' · '+d.title+' ↗';a.target='_blank';a.rel='noopener';
  $('evidence').replaceChildren(a,d.text);
  for(const b of $('ranks').children)b.setAttribute('aria-current',String(b.dataset.id===id));
  draw();
}
function query(){
  const r=lab.local.rows[q],record=qa[q];
  $('full').textContent=record.question;
  top=r.top[method].slice(0,5);gold=r.gold;
  $('count').textContent=gold.length?gold.filter(id=>top.includes(id)).length+'/'+gold.length+' nguồn chuẩn trong top 5':'Không có nguồn chuẩn';
  [...$('methods').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===method)));
  $('ranks').replaceChildren();
  top.forEach((id,i)=>{
    const b=btn('ranks','',()=>source(id));b.dataset.id=id;
    b.innerHTML='<b>0'+(i+1)+'</b><span></span><em></em>';
    b.children[1].textContent=docs.find(d=>d.id===id).title;
    b.children[2].textContent=(gold.includes(id)?'✓ ':'')+id;
  });
  if(!top.length)$('ranks').textContent='Không có tài liệu khớp từ khóa.';
  $('reply').textContent=(record.answer||'Không có câu trả lời.')+' · '+record.ms+' ms · '+(record.cited.join(', ')||'Không trích dẫn');
  source(top[0]||gold[0]||docs[0].id);
}
const canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d');
let yaw=.56,pitch=.35,w,h,points=[],drag,playing=!matchMedia('(prefers-reduced-motion: reduce)').matches,visible=false;
function project([x,y,z]){
  const a=x*Math.cos(yaw)-z*Math.sin(yaw), b=x*Math.sin(yaw)+z*Math.cos(yaw);
  const d=b*Math.cos(pitch)+y*Math.sin(pitch), factor=Math.min(w*1.37,h*1.21)/(1.1-d*.62);
  return {x:w/2+a*factor,y:h/2+(b*Math.sin(pitch)-y*Math.cos(pitch))*factor,d};
}
function line(a,b,color,thickness=1){
  ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.strokeStyle=color;ctx.lineWidth=thickness;ctx.stroke();
}
function circle(p,r,color,stroke=false){
  ctx.beginPath();ctx.arc(p.x,p.y,r,0,Math.PI*2);
  if(stroke){ctx.strokeStyle=color;ctx.lineWidth=1.25;ctx.stroke()}else{ctx.fillStyle=color;ctx.fill()}
}
function draw(){
  if(!w||!top)return;
  ctx.clearRect(0,0,w,h);
  for (const x of [22,w-22])for(const y of [78,h-62]){
    const dx=x<w/2?12:-12,dy=y<h/2?12:-12;
    line({x,y},{x:x+dx,y},'#e7cf9955');line({x,y},{x,y:y+dy},'#e7cf9955');
  }
  const xyz=lab.local.xyz;
  const queryPoint=project(xyz[docs.length+q]);
  points=docs.map((d,i)=>({...project(xyz[i]),id:d.id})).sort((a,b)=>a.d-b.d);
  ctx.save();ctx.beginPath();ctx.rect(0,46,w,h-84);ctx.clip();
  for(let i=0;i<3;i++){
    const axis=[0,0,0];axis[i]=.29;
    const pt=project(axis);
    line(project([0,0,0]),pt,'#ffcf8666');
    ctx.font='11px monospace';ctx.fillStyle='#f5d7ac';ctx.fillText('PC'+(i+1),pt.x+4,pt.y+12);
  }
  for(let i=-6;i<=6;i++){
    const t=i*.05;
    line(project([t,-.18,-.3]),project([t,-.18,.3]),'#d8bb9133');
    line(project([-.3,-.18,t]),project([.3,-.18,t]),'#d8bb9133');
  }
  for(const p of points){
    const raw=xyz[docs.findIndex(d=>d.id===p.id)];
    line(p,project([raw[0],-.18,raw[2]]),'#f2d7ad26');
    if(top.includes(p.id))line(queryPoint,p,gold.includes(p.id)?'#ffe499':'#f59d67aa',1.6);
  }
  const labels=[];
  function tag(p,label,color){
    const tw=label.length*7+11;
    let x=Math.max(2,Math.min(w-tw,p.x+11)),y=Math.max(60,Math.min(h-54,p.y-5));
    for(let n=0;n<6&&labels.some(l=>Math.abs(l.x-x)<tw&&Math.abs(l.y-y)<18);n++)y+=y>h-75?-36:18;
    line(p,{x:x+3,y:y-4},'#f7ead188');
    labels.push({x,y});ctx.fillStyle='#28201dee';ctx.fillRect(x,y-13,tw,18);
    ctx.fillStyle=color;ctx.font='bold 11px monospace';ctx.fillText(label,x+5,y);
  }
  for(const p of points){
    const found=gold.includes(p.id),hit=top.includes(p.id),active=p.id===selected;
    const radius=(found||hit?6.4:4.6)+p.d*5;
    const color=found?'#ffdf79':hit?'#fff6d7':'#dfb998';
    ctx.globalAlpha=hit||found||active?1:.7+p.d;
    if(found||active){ctx.shadowColor=color;ctx.shadowBlur=16}
    circle(p,radius,color);ctx.shadowBlur=0;ctx.globalAlpha=1;
    if(hit||active)circle(p,radius+4,active?'#ff9766':'#ffeac599',true);
  }
  for(const p of points)if(top.includes(p.id)||gold.includes(p.id)||p.id===selected)tag(p,p.id,gold.includes(p.id)?'#ffdf79':'#fff5df');
  ctx.save();ctx.translate(queryPoint.x,queryPoint.y);ctx.rotate(Math.PI/4);ctx.fillStyle='#ff8650';ctx.fillRect(-7,-7,14,14);ctx.restore();
  tag(queryPoint,'Q'+(q+1),'#ff9766');ctx.restore();
}
function initMap(){
  const update=()=>{$('play').textContent=playing?'Tạm dừng':'Tự xoay'};
  update();$('play').onclick=()=>{playing=!playing;update()};
  $('reset').onclick=()=>{yaw=.56;pitch=.35;draw()};
  new ResizeObserver(()=>{
    const d=Math.min(2,devicePixelRatio);w=canvas.clientWidth;h=canvas.clientHeight;
    canvas.width=w*d;canvas.height=h*d;ctx.setTransform(d,0,0,d,0,0);draw();
  }).observe(canvas);
  new IntersectionObserver(entries=>{visible=entries[0].isIntersecting}).observe(canvas);
  const rotate=(x,y)=>{playing=false;update();yaw+=x;pitch=Math.max(-1.2,Math.min(1.2,pitch+y));draw()};
  canvas.onfocus=()=>rotate(0,0);
  $('left').onclick=()=>rotate(-.35,0);
  $('right').onclick=()=>rotate(.35,0);
  matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change',e=>{if(e.matches)rotate(0,0)});
  canvas.onkeydown=e=>{
    const d={ArrowRight:[.1,0],ArrowLeft:[-.1,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key];
    if(d){e.preventDefault();rotate(...d)}
  };
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag={x:e.clientX,y:e.clientY,n:0};rotate(0,0)};
  canvas.onpointermove=e=>{
    if(!drag)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    rotate(dx*.009,dy*.009);drag={x:e.clientX,y:e.clientY,n:drag.n+Math.hypot(dx,dy)};
  };
  canvas.onpointerup=e=>{
    if(drag&&drag.n<7){
      const dist=p=>Math.hypot(p.x-e.offsetX,p.y-e.offsetY);
      const p=points.slice().sort((a,b)=>dist(a)-dist(b))[0];
      if(p&&dist(p)<22)source(p.id);
    }
    drag=null;
  };
  canvas.onpointercancel=()=>{drag=null};
  let last=0;
  function tick(t){
    if(playing&&visible&&!document.hidden&&t-last>=32){yaw+=Math.min(60,t-last)*.00013;last=t;draw()}
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}
function table(id,head,rows){
  $(id).innerHTML='<table><thead><tr>'+head.map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(s=>'<td>'+s+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
function score(){
  const name=$('dataset').value,k=+$('k').value,rows=lab[name].rows.filter(r=>r.gold.length);
  const gain=r=>1/Math.log2(1+r),sum=a=>a.reduce((s,x)=>s+x,0);
  const values=methods.map((method,i)=>{
    const scores=rows.map(r=>{
      const ranks=r.rank[i].filter(v=>v>0&&v<=k);
      return [ranks.length/r.gold.length,ranks.length?1/Math.min(...ranks):0,
        sum(ranks.map(gain))/sum(r.gold.slice(0,k).map((x,j)=>gain(j+1))),+(ranks.length===r.gold.length)];
    });
    return [0,1,2].map(j=>avg(scores.map(s=>s[j]))).concat(sum(scores.map(s=>s[3])));
  });
  const best=Math.max(...values.map(r=>r[1]));
  table('table',['Mô hình','Recall','MRR','nDCG','Đủ nguồn'],values.map(([r,m,n,c],i)=>[
    methods[i],fmt(r),'<svg width="90" height="10" aria-hidden="true"><rect width="'+(m*100)+'%" height="10" fill="'+(m===best?'#b54b29':'#c6b99f')+'"/></svg>'+fmt(m),fmt(n),c+'/'+rows.length]));
  $('take').textContent=methods.filter((_,i)=>values[i][1]===best).join(' và ')+' đạt MRR cao nhất ở top '+k+'. '+(k===8?'BGE chỉ sắp xếp lại tám nguồn của RRF nên hai phương pháp có cùng Recall@8.':'So sánh theo cùng câu hỏi và cùng tập ứng viên ban đầu.');
  $('stats').textContent=name==='external'&&k===5?'MRR@5 của BGE tăng '+fmt(values[3][1]-values[2][1])+' so với RRF. Khoảng bootstrap 95% theo bài viết ['+lab.external.ci.map(fmt).join(' – ')+'], 2.000 lần lấy mẫu.':name==='external'?'Mỗi câu chỉ có một đoạn chuẩn, nên Recall bằng tỷ lệ câu có đủ nguồn.':'Một câu có thể cần nhiều nguồn. Hạng đúng đầu tiên chưa phản ánh độ đầy đủ.';
}
const statusNames={declined:'Từ chối',malformed:'Sai định dạng',untraced:'Không truy vết',wrong_source:'Sai nguồn',other_quote:'Trích đoạn khác',other_span:'Khác đáp án mẫu',exact:'Khớp'};
function probe(){
  const gated=tests.pop(), checked=tests[2];
  tests.splice(2,0,checked.map(r=>({...r,status:r.initial,f1:r.initial_f1})));
  tests.push(gated.rows);
  const names=['Gốc','Chặt hơn','Trích ngắn','Kiểm tra hai lượt','BGE + Qwen'];
  const summaries=tests.map((rows,i)=>{
    const on=rows.filter(r=>r.present),off=rows.filter(r=>!r.present&&!r.contains_reference);
    const t=rows.map(r=>r.ms).sort((a,b)=>a-b);
    return {exact:on.filter(r=>r.status==='exact').length,f1:fmt(avg(on.map(r=>r.f1))),
      absent:off.filter(r=>r.status==='declined').length,miss:on.filter(r=>r.status==='declined').length,
      speed:i===2?'—':avg(t.slice(47,49))+' / '+t[91]};
  });
  table('compare',['Cách đọc','Khớp / 48','F1','Từ chối / 40','Bỏ sót / 48','p50 / p95 (ms)'],
    summaries.map((s,i)=>[names[i],s.exact,s.f1,s.absent,s.miss,s.speed]));
  const reason={declined:'Qwen từ chối',unsupported:'Lượt kiểm tra không xác nhận',untraced:'Không trích được nguyên văn',format:'Sai định dạng',disagreement:'Hai lượt không thống nhất',verified:'Đã qua hai lượt',low_score:'Điểm BGE dưới ngưỡng',quoted:'Đã trích nguyên văn',invalid:'Đầu ra không hợp lệ'};
  names.forEach((n,i)=>$('variant').add(new Option(n,i)));
  $('variant').value=3;
  let active=0;
  function select(i){
    active=i;
    const j=+$('variant').value;
    const a=tests[j][2*i],b=tests[j][2*i+1];
    [...$('pairs').children].forEach((el,k)=>el.setAttribute('aria-current',String(i===k)));
    $('trace').replaceChildren();
    const title=document.createElement('strong');
    title.textContent='Cặp '+(i+1)+' / '+names[j];$('trace').append(title);
    [a,b].forEach((r,n)=>{
      const p=document.createElement('p');
      p.textContent=(n?'Gỡ nguồn · ':'Có nguồn · ')+statusNames[r.status]+(j>=3?' · '+reason[r.reason]:'')+(j===2?'':' · '+r.ms+' ms');
      $('trace').append(p);
    });
    const info=document.createElement('p');info.className='meta';
    info.textContent='Đoạn '+a.context.join(' / ')+' → '+b.context.join(' / ')+(b.contains_reference?' · Vẫn còn chuỗi đáp án mẫu':'');
    $('trace').append(info);
  }
  function change(){
    const j=+$('variant').value,rows=tests[j],s=summaries[j];
    $('summary').replaceChildren();
    for(const [label,n,total] of [['Trích đúng',s.exact,48],['Từ chối khi thiếu chuỗi đáp án',s.absent,40],['Từ chối dù có nguồn',s.miss,48]]){
      const item=document.createElement('div'),meter=document.createElement('meter'),strong=document.createElement('strong');
      strong.textContent=n+'/'+total;meter.max=total;meter.value=n;meter.setAttribute('aria-label',label);
      item.append(label,strong,meter);$('summary').append(item);
    }
    $('pairs').replaceChildren();
    for(let i=0;i<48;i++){
      const score=+(rows[2*i].status==='exact')+ +(rows[2*i+1].status==='declined');
      const b=btn('pairs',['○','◐','●'][score]+' '+(i+1),()=>select(i));b.className='score'+score;
      b.setAttribute('aria-label','Cặp '+(i+1)+', đạt '+score+' trên 2 điều kiện');
    }
    select(active);
  }
  $('variant').onchange=change;
  change();
}
async function init(){
  [lab,qa,docs,...tests]=await Promise.all(['lab','results','corpus','probe','strict','verified','gated'].map(async file=>{
    const response=await fetch('./'+file+'.json');if(!response.ok)throw Error(file);return response.json();
  }));
  qa=qa.rows;
  qa.forEach((r,i)=>$('case').add(new Option('Câu '+(i+1)+' / 64',i)));
  $('case').value=q;$('case').onchange=()=>{q=+$('case').value;query()};
  methods.forEach((m,i)=>btn('methods',m,()=>{method=i;query()}));
  $('variance').textContent=(100*lab.local.variance).toFixed(2).replace('.',',')+'%';
  $('k').onchange=score;$('dataset').onchange=score;
  docs.forEach(d=>$('doc').add(new Option(d.id+'  /  '+d.title,d.id)));
  $('doc').onchange=()=>source($('doc').value);
  initMap();query();score();probe();
}
init().catch(e=>{$('count').textContent='Lỗi tải thí nghiệm. Vui lòng tải lại.';console.error(e)});
