'use strict';
const $ = id => document.getElementById(id);
const local = document.documentElement.dataset.session==='local';
let session='';
async function connect(){
  if(!local) return;
  const ticket=location.hash.slice(1);
  if(!/^[A-Za-z0-9_-]{43}$/.test(ticket)) return;
  history.replaceState(null,'',location.pathname);
  const result=await fetch('./v1/session',{method:'POST',headers:{Authorization:'Bearer '+ticket},redirect:'error'});
  if(result.ok) session=(await result.json()).key;
}
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
};

// Contours of (x² + 9y²)/2 and the actual iterates, rotated for the page.
function plot() {
  const ctx = document.querySelector('canvas').getContext('2d');
  ctx.translate(480,210);
  ctx.rotate(-0.24);
  ctx.lineWidth = 1.7;
  for(let n=1;n<=29;n++){
    ctx.beginPath();
    ctx.ellipse(0,0,16*n,16*n/3,0,0,Math.PI*2);
    ctx.strokeStyle='rgba(168,54,17,'+(1-n/34)+')';
    ctx.stroke();
  }
  ctx.strokeStyle='#30251b';
  ctx.lineWidth=3;
  let x=-3.7,y=1.25;
  for(let i=0;i<36;i++){
    const xx=x*.88, yy=y*(-.08);
    ctx.beginPath();
    ctx.moveTo(86*x,-86*y);
    ctx.lineTo(86*xx,-86*yy);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(86*x,-86*y,i===0?12:Math.max(3,8-i/3),0,Math.PI*2);
    ctx.fillStyle=i===0?'#bb3a10':'#27231e';
    ctx.fill();
    x=xx; y=yy;
  }
}
plot();
const stop=new Set('la voi co nhung thi va mot cac cho cua khi trong bao nhieu o gi nao dc ve se tren tai hay duoc toi nhu the sao cho biet bang giup minh den do da ma'.split(' '));
function tokens(s){
  const a=s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').replaceAll('đ','d')
    .replace(/\b(?:k|5)\s*[- ]?nn\b/g,' knn ').replace(/(\d),(?=\d)/g,'$1.');
  return (a.match(/\d+(?:\.\d+)?|[a-z]+|[ηβ]/g)||[]).filter(w=>!stop.has(w));
}
function lexical(docs, question){
  const bags=docs.map(d=>tokens(d.title+' '+d.text));
  const avg=bags.flat().length/docs.length;
  const words=[...new Set(tokens(question))];
  const idf=words.map(w=>{
    const df=bags.filter(b=>b.includes(w)).length;
    return Math.log(1+(bags.length-df+.5)/(df+.5));
  });
  return bags.map((b,i)=>{
    const k=1.5*(.25+.75*b.length/avg);
    const score=words.reduce((s,w,j)=>{
      const f=b.filter(t=>t===w).length;
      return s+idf[j]*f*2.5/(f+k);
    },0);
    return {id:docs[i].id,score};
  }).filter(x=>x.score>0).sort((a,b)=>b.score-a.score).slice(0,3).map(x=>x.id);
}

async function main(){
  await connect();
  const [docs,{rows,metrics:m}]=await Promise.all(['corpus','results'].map(async file=>{
    const response=await fetch('./'+file+'.json');
    if(!response.ok) throw Error();
    return response.json();
  }));
  const book=new Map(docs.map(d=>[d.id,d]));
  const input=$('q');
  if(local&&!session){
    $('mode').textContent='Phiên cục bộ đã khóa · Chỉ xem bản ghi';
    $('note').textContent='Mở lại Minh-Chung.command hoặc chạy python -m tools.open_ui để hỏi Qwen.';
  }
  if(session){
    $('mode').textContent='Qwen3.5 9B · Trên máy này';
    $('note').textContent='Bấm Hỏi Qwen để chạy mô hình trên máy. Danh sách đánh giá bên dưới luôn mở bản ghi cố định.';
    input.placeholder='Đặt câu hỏi cho Qwen…';
  }
  function busy(active){
    input.disabled=$('send').disabled=active;
    $('send').textContent=active?'Đang tìm…':session?'Hỏi Qwen ↗':'Tra cứu ↗';
    document.querySelectorAll('#chips button, #list button').forEach(b=>b.disabled=active);
  }
  function show(q,kind,answer,ids,verdict='',warn=false,rank=[],refs=[]){
    input.value=q;
    $('kind').textContent=kind;
    $('question').textContent=q;
    $('answer').textContent=answer;
    $('answer').classList.toggle('refusal',rank.length>0&&!ids.length);
    $('verdict').className=warn?'warn':'';
    $('verdict').textContent=verdict;
    $('src').textContent=rank.length?'Đoạn trích và đối chiếu':'Kết quả BM25';
    $('sources').replaceChildren();
    $('trail').replaceChildren();
    if(rank.length){
      $('trail').append('Top 5  /  ');
      rank.forEach(id=>$('trail').append(el(ids.includes(id)?'b':'span',id+'  ')));
    }
    const selected=[...new Set([...ids,...refs])];
    if(!selected.length) $('sources').append(el('p',rank.length?'Không có nguồn được trích dẫn.':'Không tìm thấy từ khóa phù hợp.'));
    selected.forEach(id=>{
      const doc=book.get(id);
      const card=el('section','');
      const link=el('a',doc.title+' ↗');
      link.href=doc.source;
      link.target='_blank';
      link.rel='noopener noreferrer';
      card.append(el('span',id+(ids.includes(id)?'':' · chuẩn'),'tag'),link,el('p',doc.text));
      $('sources').append(card);
    });
    document.querySelectorAll('#chips button').forEach(b=>b.setAttribute('aria-pressed',b.title===q));
  }
  function replay(r){
    const state=r.status==='unverified'?'Bộ lọc đã chặn đầu ra':r.status==='insufficient'?'Mô hình từ chối':'Mô hình trả lời';
    const gold=r.refs.length?'Cần khớp '+r.refs.join(', ')+' và “'+r.anchors.join('”, “')+'”.':'Mong đợi mô hình từ chối.';
    const verdict=state+' · '+(r.pass?'Đạt phép kiểm. ':'Chưa đạt. ')+gold;
    show(r.question,'Bản ghi Qwen · '+(r.ms/1000).toFixed(2)+' s',r.answer,r.cited,verdict,!r.pass,r.top5.hybrid,r.refs);
  }
  async function search(q){
    if(!q.trim()) return;
    if(!session){
      const matched=rows.find(r=>r.question.toLowerCase()===q.trim().toLowerCase());
      if(matched) return replay(matched);
      const ids=lexical(docs,q);
      return show(q,'Tìm từ khóa · Không gọi Qwen',ids.length?'Các đoạn gần nhất theo BM25. Hãy kiểm tra đúng mô hình và điều kiện trong nguồn.':'Hãy thử “dịch chéo”, “SVM” hoặc “Momentum”.',ids);
    }
    busy(true);
    try{
      const res=await fetch('./v1/ask',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+session},redirect:'error',body:JSON.stringify({question:q})});
      const data=await res.json();
      if(res.status===401){session='';$('mode').textContent='Phiên đã hết hạn';$('note').textContent='Mở lại Minh-Chung.command để hỏi Qwen. Trang đang dùng dữ liệu đã ghi.'}
      if(!res.ok) return show(q,'Chưa thể trả lời',data.error||'Hãy thử lại.',[]);
      show(q,'Qwen · Chạy trên máy',data.answer,data.sources.map(d=>d.id),'Hãy kiểm tra lại nội dung và điều kiện trong nguồn.',false,data.retrieved);
    }catch{show(q,'Mất kết nối','Hãy kiểm tra máy chủ cục bộ.',[]);}
    finally{busy(false);}
  }
  document.querySelector('form').onsubmit=e=>{e.preventDefault();search(input.value.trim());};
  for(const [name,n] of [['Dịch chéo',47],['Chữ số 8',35],['Hội tụ',39],['Thiếu dữ liệu',52]]){
    const b=el('button',name);
    b.title=rows[n-1].question;
    b.onclick=()=>search(b.title);
    $('chips').append(b);
  }
  for(const [k,item] of Object.entries(m.retrieval)){
    const bar=el('div','','bar');
    const meter=el('meter','');
    meter.max=m.positive;
    meter.value=item.all5;
    meter.setAttribute('aria-label',k);
    bar.append(el('span',k==='hybrid'?'Kết hợp':k),meter,item.all5+'/'+m.positive);
    $('bars').append(bar);
  }
  for(const [count,label] of [[m.joint+'/'+m.positive,'Khớp ý chính và nguồn'],[m.refused+'/'+m.negative,'Qwen tự từ chối'],[m.blocked+'/'+m.negative,'Bộ lọc chặn']]){
    const box=el('div','');
    box.append(el('strong',count),label);
    $('scores').append(box);
  }
  function render(){
    const filter=$('filter').value;
    $('list').replaceChildren();
    rows.forEach((r,i)=>{
      if(!(filter==='all'||filter===r.kind||(filter==='fail'&&!r.pass)||(filter==='negative'&&!r.refs.length)))return;
      const b=el('button','');
      b.append(el('span',String(i+1).padStart(2,'0'),'tag'),r.question,el('span',r.pass?'Đạt':'Chưa đạt',r.pass?'status':'status fail'));
      b.onclick=()=>{replay(r);document.querySelector('form').scrollIntoView({block:'start'});};
      $('list').append(b);
    });
    if(!$('list').childElementCount)$('list').append(el('p','Không có câu nào trong nhóm này ở lần chạy hiện tại.'));
    $('list').scrollTop=0;
  }
  $('filter').onchange=render;
  render();
  busy(false);
  replay(rows[46]);
}
main().catch(()=>{$('kind').textContent='Không tải được dữ liệu. Hãy tải lại trang.';});
