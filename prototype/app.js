'use strict';
const $ = s => document.querySelector(s);
const root = $('#content'), modal = $('#modal'), bar = $('#bar');
const esc = x => String(x).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = n => n == null ? '—' : n.toLocaleString('vi-VN',{maximumFractionDigits:4});
const fullDate = d => d.split('-').reverse().join('/');
const day = n => '2026-12-'+String(n).padStart(2,'0');
const shift = (date,n) => new Date(Date.parse(date)+n*86400000).toISOString().slice(0,10);
const today = day(14);
const paths = {
 wave:'M2 12h3l3-8 4 16 4-13 3 5h3',home:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 calendar:'M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2 M7 3v4 M17 3v4 M3 10h18 M8 14h2 M14 14h2 M8 17h2',
 compare:'M3 4v16h18 M7 15l4-5 4 2 6-7 M17 5h4v4',
 file:'M5 3h10l4 4v14H5z M14 3v6h5 M9 13h6 M9 17h4',
 team:'M9 12a4 4 0 1 0 0-8 4 4 0 1 0 0 8 M2 21v-2q0-4 7-4t7 4v2 M16 5q6 3 0 6 M18 15q4 1 4 5',
 focus:'M3 9V4h5 M16 4h5v5 M3 15v5h5 M16 20h5v-5 M8 12a4 4 0 1 1 8 0 4 4 0 1 1-8 0',
 sleep:'M20.8 14a9 9 0 0 1-11-11A9.2 9.2 0 1 0 20.8 14Z M17 3v5 M14.5 5.5h5',
 check:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M8 12l3 3 5-6',
 clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 7v5l3 2',
 upload:'M12 16V3 M7 8l5-5 5 5 M4 14v5q0 2 2 2h12q2 0 2-2v-5',
 down:'M6 9l6 6 6-6',prev:'M15 6l-6 6 6 6',next:'M9 6l6 6-6 6',close:'M6 6l12 12M6 18 18 6',
 add:'M12 4v16M4 12h16',alert:'M12 4 2 21h20L12 4ZM12 10v4m0 3v.3',download:'M12 3v13M7 11l5 5 5-5M4 17v4h16v-4'
};
function icon(k,size=18){return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[k]}"/></svg>`}
const btn=(a,t,c='',ico='',args='')=>`<button type="button" data-act="${a}" class="${c}" ${args}>${ico?icon(ico):''}${t}</button>`;
const options=(rows,v)=>rows.map(pair=>{const [k,t]=Array.isArray(pair)?pair:[pair,pair];return `<option value="${esc(k)}" ${v===k?'selected':''}>${esc(t)}</option>`}).join('');
const select=(id,name,rows,v)=>`<select id="${id}" name="${id}" aria-label="${name}">${options(rows,v)}</select>`;
const badge=(t,c)=>`<span class="chip ${c}">${t}</span>`;
const nice = name => name==='Sleep'?'Giấc ngủ':'Tập trung';
const roles = {P:['Minh Anh','Người tham gia','MA'],S:['Hà Linh','Nhân viên · NV1','HL'],R:['An Bình','Duyệt viên · NV2','AB'],A:['Hoàng Nam','Quản trị viên','HN']};
const names={P01:'Minh Anh',P02:'Tuấn Minh',P03:'Thu Hà'};
const navs={home:['Tổng quan','home'],list:['Phiên đo','calendar'],compare:['So sánh','compare'],report:['Báo cáo','file'],admin:['Quản trị','team']};
const conditions=['Có âm thanh','Không có âm thanh','Chưa biết'];
let role='P', person='P01', page='home', date=today, month=today.slice(0,7), count=7, filter='Tất cả', rows=[], current, selected, draft, timer, toastTimer, closed=false, access=true, profile=1, logs=[], planned=2;
let counter=0;
const visible=()=>role==='P'||role==='R'?['P01']:role==='S'?(access?['P01','P03']:['P03']):Object.keys(names);
const records=()=>rows.filter(r=>r.person===person&&!r.hidden&&visible().includes(person));
const canEdit=()=>!closed && role!=='R' && (role!=='S'||visible().includes(person));
const official=r=>r.chosen && r.review==='ACCEPTED'&&!r.blocked&&!r.hidden;
function seed(){
  rows=[];counter=0;
  const series=[[7,11,8,13,11,10,14,12,18,15,23,17,21,24],[3,5,7,4,9,5,8,7,11,8,14,10,13,16]];
  for(const p of ['P01','P03','P02']) for(let j=14;j>=1;j--){
    if(p!=='P01'&&j!==12)continue;
    for(const [i,kind] of ['Sleep','Focus'].entries()){
      if(j===6&&i===0)continue;
      const waiting=j===14||j===13&&i===0;
      const r={id:++counter,person:p,kind,date:day(j),time:i?'14:20':'22:45',end:i?'14:31':'05:52',overnight:!i,
        name:`2026-12-${String(j).padStart(2,'0')}_${kind.toLowerCase()}_raw.csv`,n:i?156000+j*50:6300000+j*1250,
        rms:series[1-i][j-1],sound:conditions[j%2],review:waiting?'UNREVIEWED':'ACCEPTED',chosen:!waiting,version:1,revision:1,method:1,by:i&&p!=='P03'?p:'NV1',past:[],note:'',warn:j===13&&!i};
      rows.push(r);
    }
  }
}

function chart(data){
  const days=Array.from({length:count},(_,j)=>shift(date,j+1-count));
  const series=['Focus','Sleep'].map(k=>days.map(d=>{
    const a=data.filter(r=>r.kind===k&&r.date===d&&r.rms!=null&&official(r)&&r.method===profile);
    return a.length? a.reduce((s,r)=>s+r.rms,0)/a.length:null;
  }));
  const max=Math.max(4,Math.ceil(Math.max(...series.flat())/4)*4), mobile=innerWidth<600, width=mobile?410:690, h=mobile?265:220;
  const x=i=>40+(width-58)*i/(count-1),y=n=>h-26-(h-50)*n/max;
  let drawing=Array.from({length:5},(_,j)=>`<text x="26" y="${y(max*j/4)+5}" text-anchor="end">${fmt(max*j/4)}</text><path d="M40 ${y(max*j/4)}H${width-12}" stroke="#e5e9f1" stroke-dasharray="4 4"/>`).join('');
  series.forEach((values,j)=>{
    const color=j?'#12a893':'#7352ea';
    drawing+=`<defs><linearGradient id="fill${j}" x2="0" y2="1"><stop stop-color="${color}" stop-opacity=".19"/><stop offset="1" stop-color="${color}" stop-opacity=".01"/></linearGradient></defs>`;
    let points=[];
    values.forEach((v,i)=>{
      if(v!=null)points.push([x(i),y(v)]);
      if(points.length&&(v==null||i===count-1)){
        const d=curve(points);
        drawing+=`<path d="${d} L${points.at(-1)[0]} ${y(0)} H${points[0][0]} Z" fill="url(#fill${j})"/><path d="${d}" stroke="${color}" stroke-width="3" fill="none"/>`;
        points=[];
      }
      if(v!=null)drawing+=`<circle cx="${x(i)}" cy="${y(v)}" r="4.6" stroke="white" stroke-width="2" fill="${color}"/>`;
    })
  });
  days.forEach((d,i)=>{
    const title=`${fullDate(d)} · Focus ${fmt(series[0][i])} · Sleep ${fmt(series[1][i])}`;
    if(!mobile||count===7||i%2===1)drawing+=`<text x="${x(i)}" y="${h+1}" text-anchor="middle">${fullDate(d).slice(0,5)}</text>`;
    drawing+=`<g class="hit" tabindex="0" aria-label="${title}" data-tip="${title}"><path d="M${x(i)} 10V${h-26}" stroke="#9985ec" stroke-dasharray="4 4"/><rect x="${x(i)-19}" y="4" width="38" height="${h-25}" fill="transparent"/></g>`
  });
  return `<section class="panel"><div class="between"><h2>Biến động tín hiệu</h2><div class="tabset">${[7,14].map(n=>btn('range-'+n,n+' ngày',count===n?'active':'')).join('')}</div></div>
  <div class="legend">${key}<small>RMS ch1 · trung bình phiên đã chọn · v${profile}</small></div>
  <div class="chart"><svg viewBox="0 0 ${width} ${h+12}" font-size="${mobile?16:14}" aria-label="Biến động RMS theo ngày">${drawing}</svg><div class="tip" hidden></div></div>
  <details><summary>Xem số liệu</summary><div class="sub">RMS theo đơn vị gốc chưa xác định. Dấu — là ngày thiếu dữ liệu.</div><table><thead><tr><th>Ngày</th><th>Focus</th><th>Sleep</th></tr></thead><tbody>${days.map((d,i)=>`<tr><td>${fullDate(d)}</td><td>${fmt(series[0][i])}</td><td>${fmt(series[1][i])}</td></tr>`).join('')}</tbody></table></details></section>`
}
function render(){
  const [name,title,initials]=roles[role];
  const nav=role==='A'?['admin','home','list','compare','report']:['S','R'].includes(role)?['people','home','list','compare','report']:['home','list','compare','report'];
  if(role==='S')nav.splice(nav.indexOf('report'),1);
  navs.people=['Người tham gia','team'];
  bar.innerHTML=`<button class="brand" data-act="${nav[0]}"><span class="logo">${icon('wave',28)}</span>PulseLab</button><nav aria-label="Điều hướng">${nav.map(k=>btn(k,navs[k][0],page===k?'active':'',navs[k][1],page===k?'aria-current="page"':'')).join('')}</nav><button class="person" data-act="account"><span class="avatar">${initials}</span><span>${name}<small>${title}</small></span>${icon('down',16)}</button>`;
  const data=records().sort((a,b)=>b.date.localeCompare(a.date)||b.time.localeCompare(a.time));
  const people=role!=='P'?select('person','Người tham gia',visible().map(k=>[k,k+' · '+names[k]]),person):'';
  const surveyButton=role==='P'&&page==='home'?btn('surveys','Khảo sát','outline','file'):'';
  const controls=page==='admin'||page==='people'?'':people+surveyButton+(role!=='R'&&(page==='home'||page==='list')?btn('new','Tạo phiên đo','primary','add',canEdit()?'':'disabled'):'');
  const subtitle=page==='admin'?'Quản lý nghiên cứu và quyền truy cập':page==='people'?'Chọn người để xem các phiên được giao':`Nghiên cứu âm thanh · ${person}${page==='home'?' · '+fullDate(shift(date,-6)).slice(0,5)+' – '+fullDate(date):''}`;
  let html=`<div class="between title"><div><h1>${page==='home'?'Tổng quan thử nghiệm':navs[page][0]}</h1><p class="sub">${subtitle}</p></div>${actions(controls)}</div>`;
  if(closed)html+=note('Nghiên cứu đã đóng. Chỉ xem dữ liệu đã có.','warn');
  if(page==='home'){
    const daily=data.filter(r=>r.date===date);
    const status=date>today?'Chưa đến ngày đo':!planned||date<day(1)?'Chưa đặt lịch':`Đã nộp ${['Focus','Sleep'].slice(0,planned).filter(k=>daily.some(r=>r.kind===k)).length}/${planned} loại theo lịch`;
    html+=stats(data)+`<div class="grid board">${chart(data)}${calendar(data)}</div>`+table(daily,`Ngày ${fullDate(date)} <small> · ${status}</small>`,true);
  }else if(page==='people'){
    html+=`<section class="panel"><h2>Danh sách được phân công</h2><div class="stack">${visible().map(k=>btn('who-'+k,`<span>${k} · ${names[k]}</span><small>${k==='P03'?'Chưa có tài khoản · Nộp thay':'Có tài khoản · Xem lịch'}</small>`,'item')).join('')}</div></section>`
  }else if(page==='list'){
    html+=`<div class="row" style="margin-bottom:16px">${select('kindFilter','Loại phiên',['Tất cả','Focus','Sleep','Chờ duyệt','Cần sửa'],filter)}<input type="date" id="dayFilter" aria-label="Lọc ngày">${btn('clear','Xóa lọc','outline')}</div><div id="list"></div>`
  }else if(page==='compare'){
    html+=`<section class="panel"><div class="between"><h2>Phiên đã chọn kết quả</h2><div class="row">${select('compareKind','Loại phiên',['Focus','Sleep'],'Focus')}${select('methodFilter','Phương pháp',['Mọi phương pháp',...Array.from({length:profile},(_,i)=>'v'+(i+1))],'Mọi phương pháp')}${select('metricFilter','Chỉ số',['RMS ch1','RMS ch2','Số mẫu'],'RMS ch1')}${select('audioFilter','Âm thanh',['Tất cả',...conditions],'Tất cả')}</div></div><div id="comparison" class="stack"></div></section>`
  }else if(page==='report'){
    html+=`<section class="panel"><h2>Xuất kết quả phiên</h2><p class="sub">Chọn một phiên để tải CSV hoặc xem mẫu trình bày.</p><div class="stack">${data.filter(r=>!r.blocked).map(r=>btn('export-'+r.id,`<span>${r.kind} · ${fullDate(r.date)} · ${r.time} · v${r.version}</span>${label(r)}`,'item')).join('')||'Chưa có kết quả.'}</div></section>`
  }else if(page==='admin'){
    html+=`<section class="panel"><div class="between"><h2>Nghiên cứu âm thanh</h2>${badge(closed?'Đã đóng':'Đang mở',closed?'warn':'ok')}</div>
    <div class="stack"><div class="item">Thu thập dữ liệu ${btn('study',closed?'Mở lại':'Đóng nghiên cứu','outline')}</div>
    <div class="item">Nhân viên Hà Linh · P01 ${btn('access',access?'Thu hồi phân công':'Phân công lại','outline')}</div>
    <div class="item">Lịch thu tháng 12 · mỗi người ${select('plan','Lịch thu',[[0,'Chưa đặt lịch'],[1,'Focus'],[2,'Focus và Sleep']],planned)}</div>
    <div class="item">Phân tích mô tả · v${profile} ${btn('publish','Công bố bản mới','outline')}</div>
    <div class="item">Tài khoản và người tham gia ${btn('members','Xem phân quyền','outline')}</div>
    <div class="item">Cách ly dữ liệu gán sai ${btn('list','Chọn phiên đo','outline')}</div>
    <h3>Nhật ký thao tác</h3>${logs.map(l=>note(esc(l))).join('')||note('Nghiên cứu được tạo với 3 người tham gia.')}</div></section>`;
  }
  root.innerHTML=html;
  if(page==='list')showList();
  if(page==='compare')compare();
  document.querySelectorAll('.hit').forEach(g=>{
    g.onfocus=g.onmouseenter=()=>{const tip=$('.tip');tip.textContent=g.dataset.tip;tip.hidden=false};
    g.onblur=g.onmouseleave=()=>$('.tip').hidden=true;
  })
}
function showList(){
 const d=$('#dayFilter').value;
 $('#list').innerHTML=table(records().filter(r=>(!d||d===r.date)&&(filter==='Tất cả'||r.kind===filter||(filter==='Chờ duyệt'&&!r.blocked&&r.review==='UNREVIEWED')||(filter==='Cần sửa'&&r.blocked))),'Danh sách phiên đo')
}
function compare(){
 const k=$('#compareKind').value,a=$('#audioFilter').value;
 const method=$('#methodFilter').selectedIndex,metric=$('#metricFilter').value;
 const value=r=>metric==='Số mẫu'?r.n:metric==='RMS ch2'?r.rms/2:r.rms;
 const results=records().filter(r=>(!method||r.method===method)&&official(r)&&r.kind===k&&(a==='Tất cả'||r.sound===a));
 $('#comparison').innerHTML=note(metric+' theo từng phiên đã duyệt và chọn. Mỗi phiên bản phương pháp hiển thị riêng. Đơn vị gốc chưa xác định.')+[...new Set(results.map(r=>r.method))].map(v=>{
   const list=results.filter(r=>r.method===v),max=Math.max(...list.map(value),1);
   const spans=list.filter(r=>r.time&&r.end).map(r=>[Date.parse(r.date+'T'+r.time+'Z'),Date.parse(shift(r.date,+r.overnight)+'T'+r.end+'Z')]).sort((a,b)=>a[0]-b[0]);
   const overlap=spans.some(([start],i)=>i&&start<spans[i-1][1]);
   const missing=Array.from({length:7},(_,i)=>shift(date,i-6)).filter(d=>!list.some(r=>r.date===d));
   return (overlap?note('Các phiên chồng giờ. Không cộng thời lượng.','warn'):'')+note('Thiếu trong 7 ngày đến '+fullDate(date)+' · '+(missing.map(d=>fullDate(d).slice(0,5)).join(', ')||'Không thiếu')+'. Chưa đủ cơ sở tính độ bao phủ thời gian.')+`<h3>Phương pháp v${v} · ${list.length} phiên ${k}</h3>`+list.map(r=>`<div class="item"><span>${fullDate(r.date)} · ${r.time}</span><progress aria-label="${metric} ${fullDate(r.date)}" max="${max}" value="${value(r)}" style="accent-color:var(--purple);width:40%"></progress><strong>${fmt(value(r))}</strong></div>`).join('')
 }).join('')+(results.length?'':note('Không có phiên phù hợp.','warn'));
}
seed();
function toast(t){clearTimeout(toastTimer);$('#toast').textContent=t;toastTimer=setTimeout(()=>$('#toast').textContent='',3500)}
function popup(title,html){
  modal.innerHTML=`<div class="between"><h2 tabindex="-1" id="heading">${title}</h2>${btn('dismiss','','ico','close','aria-label="Đóng"')}</div><div class="stack">${html}</div>`;
  if(!modal.open)modal.showModal();
  modal.scrollTop=0;$('#heading').focus({preventScroll:true});
}
const note=(s,c='muted')=>`<div class="notice ${c}">${s}</div>`;
const actions=(...items)=>`<div class="actions">${items.join('')}</div>`;
const pair=(k,v)=>`<span>${k}</span><strong>${v}</strong>`;
function setRole(k){
  role=k;person=visible()[0];filter='Tất cả';date=today;month=date.slice(0,7);page=k==='A'?'admin':['S','R'].includes(k)?'people':'home';modal.close();render();
}
function label(r){
  if(r.blocked)return badge('Cần sửa','bad');
  if(r.review==='REJECTED')return badge('Từ chối','bad');
  if(official(r))return badge('Đã chọn','ok');
  return r.review==='ACCEPTED'?badge('Đã duyệt','ok'):badge('Chờ duyệt','warn');
}
function table(data,title,more=false){
  return `<section class="panel tablebox"><div class="between"><h2>${title}</h2>${more?btn('list','Xem tất cả','link'):badge(data.length+' phiên','muted')}</div>
  ${data.length?`<table><thead><tr><th>Phiên đo</th><th>Ngày đo</th><th>Số mẫu</th><th>Kiểm tra</th><th>Kết quả</th><th aria-label="Thao tác"></th></tr></thead><tbody>${data.map(r=>`<tr>
  <td><span class="row"><span class="tile ${r.kind==='Sleep'?'':'tone1'}">${icon(r.kind.toLowerCase())}</span><b>${r.kind}</b><small>${r.time||'—'}${r.overnight?' · qua đêm':''}</small></span></td>
  <td>${fullDate(r.date)}</td><td data-label="Mẫu">${fmt(r.n)}</td><td>${r.blocked?badge('Bị chặn','bad'):r.warn?badge('Cảnh báo','warn'):badge('Đạt','ok')}</td><td>${label(r)}</td><td>${btn('open-'+r.id,'Chi tiết','link')}</td></tr>`).join('')}</tbody></table>`:'<div class="empty">Chưa có phiên đo phù hợp.</div>'}</section>`
}
function curve(points){
  return points.map(([x,y],i)=>{if(!i)return 'M'+x+' '+y;const [px,py]=points[i-1],mid=(px+x)/2;return ` C${mid} ${py} ${mid} ${y} ${x} ${y}`}).join('')
}
function stats(data){
  const week=data.filter(r=>r.date<=date&&r.date>=shift(date,-6));
  const specs=[['Tổng phiên đo','calendar',()=>true,'#7357dc'],['Đã phân tích','wave',r=>!r.blocked,'#10a590'],['Đã chọn kết quả','check',official,'#487bdc'],['Chờ duyệt','clock',r=>!r.blocked&&r.review==='UNREVIEWED','#df942b']];
  return `<div class="grid">${specs.map(([t,ico,fn,color],i)=>{
    const events=week.filter(fn);let total=0;
    const counts=Array.from({length:7},(_,j)=>total+=events.filter(r=>r.date===shift(date,j-6)).length);
    const line=curve(counts.map((n,j)=>[j*14,32-n/Math.max(1,total)*27]));
    return `<section class="panel stat"><div class="row"><span class="tile tone${i}">${icon(ico,20)}</span>${t}</div><div class="between"><b>${total}</b><svg viewBox="-2 0 88 36" width="84" height="36" aria-hidden="true"><defs><linearGradient id="s${i}" x2="0" y2="1"><stop stop-color="${color}" stop-opacity=".22"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs><path d="${line} L84 36 H0Z" fill="url(#s${i})"/><path d="${line}" fill="none" stroke="${color}" stroke-width="2.4" stroke-linecap="round"/></svg></div></section>`
  }).join('')}</div>`
}
const dots=(data)=>['Focus','Sleep'].map(k=>data.some(r=>r.kind===k)?`<i class="dot ${k.toLowerCase()}"></i>`:'').join('');
const key=`<span><i class="dot"></i>Focus</span><span><i class="dot sleep"></i>Sleep</span>`;
function calendar(data){
  const first=month+'-01', offset=(new Date(first).getUTCDay()+6)%7, size=Math.ceil((offset+new Date(Date.UTC(+month.slice(0,4),+month.slice(5),0)).getUTCDate())/7)*7;
  const days=Array.from({length:size},(_,i)=>{
    const d=shift(first,i-offset),sessions=data.filter(r=>r.date===d);
    return btn('day-'+d,`${+d.slice(-2)}<span class="markers">${dots(sessions)}</span>`,d===date?'selected':d.startsWith(month)?'':'outside','',`aria-pressed="${d===date}" aria-label="${fullDate(d)}, ${sessions.length} phiên"`)
  }).join('');
  return `<section class="panel"><div class="between"><h2>Tháng ${+month.slice(-2)}, ${month.slice(0,4)}</h2><div class="row">${btn('prev','','ico','prev','aria-label="Tháng trước"')}${btn('next','','ico','next','aria-label="Tháng sau"')}</div></div>
  <div class="calendar">${['T2','T3','T4','T5','T6','T7','CN'].map(d=>`<small>${d}</small>`).join('')}${days}</div><div class="between calfoot"><div class="row">${key}</div>${btn('today','Hôm nay','link')}</div></section>`
}
