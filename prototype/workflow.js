'use strict';
// Bản mẫu trong bộ nhớ. Các tình huống thay cho máy chủ, kho tệp và worker.
const actor=()=>({P:'P01',S:'NV1',R:'NV2',A:'ADMIN'}[role]);
const log=t=>logs.unshift(actor()+' · '+t);
const field=(name,control)=>`<label>${name}${control}</label>`;
const input=(id,type,value,extra='')=>`<input id="${id}" type="${type}" value="${esc(value)}" ${extra}>`;
const context=r=>note(`<b>${r.person} · ${names[r.person]} · ${r.kind}</b><br>${fullDate(r.date)} · ${r.time||'Chưa rõ giờ'} ${r.overnight?'· qua đêm':''} · CSV v${r.version} · hồ sơ r${r.revision}`,'pending');
const snapshot=r=>({...r,past:[],next:null});
let simulated='', report, callback;
const submitReason=(title,fn,target=current)=>{
  callback=fn;
  popup(title,(target?context(target):'')+field('Lý do *','<textarea required maxlength="500" id="reason"></textarea>')+actions(btn('dismiss','Hủy','outline'),btn('confirm','Xác nhận','primary')));
};
function account(login=false){
  const choices=Object.entries(roles).map(([k,[n,t]])=>btn('role-'+k,`<span>${n} · ${t}</span>${icon('next')}`,'item')).join('');
  const samples=btn('wrong','Sai thông tin','link')+btn('locked','Bị khóa','link')+btn('temp','Mật khẩu tạm','link');
  popup(login?'Đăng nhập thử':'Tài khoản mẫu',note('Chọn vai trò để dùng thử. Tất cả dữ liệu sẽ mất khi tải lại trang.')+choices+actions(login?samples:btn('logout','Đăng xuất','outline'))+'<div role="alert" id="loginError"></div>');
  if(login){bar.innerHTML='';root.innerHTML=btn('login','Đăng nhập thử','primary')}
}
function form(edit=false){
  const r=edit?current:{date,time:'',end:'',kind:'Focus',sound:conditions[2]};
  popup(edit?'Sửa thông tin phiên':'Tạo phiên đo',note(`Người được đo <b>${person} · ${names[person]}</b><br>Người nộp <b>${actor()} · ${roles[role][0]}</b>`,'pending')+
  `<form id="metadata" class="stack"><div class="fields">
  ${field('Loại phiên *',edit?'<b>'+r.kind+'</b>':select('kind','Loại phiên',['Focus','Sleep'],r.kind))}
  ${field('Ngày thử nghiệm *',input('date','date',r.date,'required max="'+today+'"'))}
  ${field('Múi giờ *',select('timezone','Múi giờ',['Asia/Ho_Chi_Minh','UTC'],r.zone))}
  ${field('Điều kiện âm thanh *',select('sound','Điều kiện âm thanh',conditions,r.sound))}
  ${field('Giờ bắt đầu',input('start','time',r.time))}
  ${field('Giờ kết thúc',input('end','time',r.end))}
  ${field('Ngày kết thúc',select('overnight','Ngày kết thúc',['Cùng ngày','Hôm sau'],r.overnight?'Hôm sau':'Cùng ngày'))}
  ${field('Model thiết bị',input('model','text',r.model||'','maxlength="100"'))}</div>
  ${edit?field('Lý do chỉnh sửa *',input('why','text','','required maxlength="500"')):''}
  ${note('* Bắt buộc. Thiếu mốc giờ hoặc tần số đã xác minh sẽ giới hạn chỉ số thời gian.')}
  ${actions(btn('dismiss','Hủy','outline'),'<button class="primary">'+(edit?'Lưu và kiểm tra lại':'Tiếp tục chọn tệp')+'</button>')}</form>`);
  $('#metadata').onsubmit=e=>{
    e.preventDefault();
    const end=$('#end'), time=$('#start').value, night=$('#overnight').selectedIndex===1;
    if(end.value&&(!time||!night&&end.value<=time)){
      end.setCustomValidity('Cần giờ bắt đầu và giờ kết thúc sau đó. Chọn Hôm sau nếu đo qua đêm.');end.reportValidity();end.setCustomValidity('');return
    }
    draft={...r,person,date:$('#date').value,zone:$('#timezone').value,sound:$('#sound').value,time,end:end.value,overnight:!!end.value&&night,model:$('#model').value,kind:edit?r.kind:$('#kind').value};
    if(edit){
      if(!$('#why').value.trim())return $('#why').focus();
      draft.revision++;draft.next=null;draft.reason=$('#why').value;draft.edit=true;draft.scenario=draft.blocked?'bad':'ok';processing();
    }else{
      Object.assign(draft,{version:1,revision:1,past:[]});pick();
    }
  }
}
const scenarios=[['ok','CSV hợp lệ'],['bad','CSV thiếu cột'],['warn','Giờ chưa xác nhận'],['offline','Mất mạng'],['expired','Hết phiên đăng nhập'],['denied','Mất quyền'],['error','Lỗi xử lý nền'],['duplicate','Trùng CSV']];
function pick(){
  draft.by=actor();draft.uploaded=today;
  popup('Chọn tệp thử nghiệm',context(draft)+note('Mô phỏng tải và phân tích. Chỉ tên, dung lượng tệp được dùng. Kết quả luôn là số liệu mẫu.')+
    `<label class="drop">${icon('upload',25)}Chọn CSV trên máy · tối đa 1 GiB<input id="csv" type="file" accept=".csv"></label>
    ${actions(btn('sample','Dùng mẫu hợp lệ','outline'),btn('broken','Dùng mẫu lỗi','outline'))}
    <div id="picked" role="status"></div>
    ${field('Ảnh tham chiếu · PNG/JPG, tối đa 10 MiB',input('photo','file','','accept=".png,.jpg,.jpeg"'))}
    <div id="imageError" role="alert"></div>
    ${field('Tình huống mô phỏng',select('case','Tình huống mô phỏng',current?scenarios:scenarios.slice(0,-1),'ok'))}
    ${note(`Xác nhận nộp cho <b>${person} · ${draft.kind} · ${fullDate(draft.date)}</b><br>Người nộp ${draft.by}`,'pending')}
    ${actions(btn('dismiss','Hủy','outline'),btn('send','Nộp và kiểm tra','primary','upload','disabled'))}`);
  $('#csv').onchange=e=>choose(e.target.files[0]);
  $('#photo').onchange=e=>{
    const f=e.target.files[0],invalid=f&&(!/\.(png|jpe?g)$/i.test(f.name)||f.size>10485760||!f.size);
    $('#imageError').innerHTML=invalid?note('Ảnh chưa sẵn sàng. Chọn PNG/JPG hợp lệ hoặc bỏ ảnh.','bad'):'';
    draft.photo=invalid?'':f?.name;$('#modal [data-act="send"]').disabled=!!invalid||!draft.name;
  }
  draft.name='';
}
function choose(f){
  const valid=f&&/\.csv$/i.test(f.name)&&f.size&&f.size<=1073741824;
  draft.name=valid?f.name:'';draft.size=f?.size;
  $('#picked').innerHTML=valid?note(esc(f.name)+' · '+fmt(f.size)+' byte','ok'):note('Chọn lại CSV khác rỗng, tối đa 1 GiB.','bad');
  $('#modal [data-act="send"]').disabled=!valid||!!$('#imageError').textContent;
}
function transfer(step=1){
  clearTimeout(timer);
  const s=draft.scenario;
  if(step===2&&['offline','expired','denied'].includes(s)){
    const msg={offline:'Mất kết nối. Đã nhận 40% số byte.',expired:'Phiên đăng nhập đã hết hạn. Xác minh lại để tiếp tục.',denied:'Quyền nộp đã bị thu hồi. Không ghi dữ liệu. Liên hệ quản trị viên.'};
    return popup('Tải lên gián đoạn',note(msg[s],'bad')+actions(btn('dismiss','Hủy tải','outline'),s==='denied'?'':btn('resume',s==='expired'?'Đăng nhập lại':'Kết nối lại','primary')))
  }
  const percent=step*20;
  popup('Đang nộp CSV',context(draft)+note(esc(draft.name)+' · '+percent+'% · '+fmt(Math.round(draft.size*percent/100))+' / '+fmt(draft.size)+' byte')+
    `<progress class="progress" value="${percent}" max="100"></progress>`+actions(btn('dismiss','Hủy tải','outline'),btn('pause-'+step,'Tạm dừng','primary')));
  timer=setTimeout(()=>step===5?processing():transfer(step+1),440)
}
function processing(i=0){
  const failed=i===2&&draft.scenario==='error';
  if(failed)return popup('Xử lý thất bại',note('Máy xử lý tạm gián đoạn. Thử lại với cùng dữ liệu.','bad')+btn('retry','Thử lại','primary'));
  popup(['Đang chờ xử lý','Đang xác minh và kiểm tra','Đang phân tích'][i],context(draft)+note('Tiến trình nền giả lập · '+esc(draft.name))+'<progress class="progress"></progress>'+btn('cancelJob','Hủy xử lý','outline'));
  timer=setTimeout(()=>i===2||i===1&&['bad','duplicate'].includes(draft.scenario)?finish():processing(i+1),500)
}
function finish(){
  const d=draft;
  if(d.scenario==='duplicate')return popup('CSV trùng',note('Cùng mã băm với CSV đang dùng. Không tạo kết quả trùng.')+btn('details','Về bản hiện tại','primary'));
  d.blocked=d.scenario==='bad';d.warn=!d.blocked&&(d.scenario==='warn'||!d.time);
  Object.assign(d,{n:d.blocked?null:d.kind==='Focus'?156825:6319250,rms:d.blocked?null:d.kind==='Focus'?18:11,method:profile,review:'UNREVIEWED',chosen:false,note:'',reviews:[]});
  if(!current){current={...d,id:++counter};rows.unshift(current)}
  else if(d.edit){d.edit=false;d.past=[snapshot(current),...current.past];Object.assign(current,d)}
  else {d.id=current.id;current.next=snapshot(d)}
  log('Phiên '+current.id+' · '+person+' · '+(d.reason||'Nộp CSV v'+d.version));
  date=d.date;month=date.slice(0,7);page='home';render();details(current.next||current)
}

const runCode=r=>'R'+r.id+'-D'+r.version+'-M'+r.revision+'-V'+r.method;
const demoHash=r=>String(r.id*1000+r.version).padStart(64,'0');
const qc=r=>r.blocked?'BLOCKED':r.warn?'WARN':'PASS';
const metrics=r=>[['raw_row_count',r.n,'row'],['ch1_rms',r.rms,''],['ch2_rms',r.rms/2,''],['domain_score',null,'']];
function details(r=current){
  selected=r;
  const next=current.next===r,old=r!==current&&!next,edit=canEdit()&&r===current;
  const status=old?'Lịch sử · không còn hiện hành':next?'Bản mới · chưa được chọn':'CSV đang dùng';
  const quality=r.blocked?'1 lỗi cấu trúc · dòng 1 thiếu cột ch2. Xuất lại CSV đúng tiêu đề rồi nộp bản thay thế.':r.warn?'1 cảnh báo · chưa xác nhận giờ bắt đầu. Bổ sung mốc thời gian, vẫn xem được thống kê theo hàng.':'Đạt kiểm tra cấu trúc · 0 lỗi.';
  popup('Chi tiết phiên #'+r.id,context(r)+`<div class="between"><strong>${status}</strong>${label(r)}</div>`+
    note(`${esc(r.name)} · ${r.by} nộp ${fullDate(r.uploaded||r.date)}<br>${r.sound} · ${r.zone||'Asia/Ho_Chi_Minh'} · ${esc(r.model||'Chưa rõ thiết bị')}${r.end?'<br>Kết thúc '+fullDate(shift(r.date,+r.overnight))+' · '+r.end:''}`)+
    note('<b>Kiểm tra dữ liệu · '+qc(r)+'</b><br>'+quality,r.blocked?'bad':r.warn?'warn':'ok')+
    (next?actions(btn('details','Về bản đang dùng','outline'),canEdit()&&!r.blocked?btn('select','Chọn CSV này','primary'):''):old?btn('details','Về bản đang dùng','outline'):
    actions(edit?btn('replace','Nộp bản thay thế',r.blocked?'primary':'outline')+btn('edit','Sửa thông tin','outline'):'',current.next?btn('candidate','Xem CSV v'+current.next.version,'link'):''))+
    `<details><summary>Nguồn và phương pháp</summary>${note('SHA-256 giả lập · '+demoHash(r)+'<br>Mã chạy · '+runCode(r)+'<br>Thống kê mô tả · v'+r.method)}
    ${r===current&&(edit||role==='A'||role==='S')?actions(btn('check','Check data','outline'),r.blocked?'':btn('analyze','Analyze data','primary')):''}</details>`+
    (r.blocked?'':`<h3>Phân tích mô tả · v${r.method}</h3>
    <div class="dl">${pair('Số mẫu',fmt(r.n))}${pair('RMS ch1 / ch2',fmt(r.rms)+' / '+fmt(r.rms/2))}${pair('Mã '+(r.kind==='Focus'?'focus':'stage'),'0 · 60% / 1 · 40%')}</div>
    <div><small>Tín hiệu ch1 mẫu · trục ngang theo số thứ tự mẫu</small><svg viewBox="0 0 360 56" width="100%" role="img" aria-label="Trích đoạn 120 mẫu ch1 giả lập"><path d="M0 28H360" stroke="#ddd"/><polyline points="${Array.from({length:120},(_,i)=>[i*3,28+Math.sin(i*.3)*r.rms+Math.cos(i*1.7)*3].join(',')).join(' ')}" stroke="#7352ea" fill="none" stroke-width="1.8"/></svg></div>
    ${note('Chưa xác nhận đơn vị tín hiệu, ý nghĩa mã và cơ sở thời gian. Chưa tính được thời lượng theo nhãn hay điểm.')}
    ${r.photo?note('Ảnh tham chiếu riêng · '+esc(r.photo)+' · ngày '+fullDate(r.uploaded||r.date)):''}
    ${(r.reviews||[]).map(t=>note(esc(t))).join('')}
    ${actions(role==='S'?'':btn('format','Báo cáo','outline','file'),r===current&&['R','A'].includes(role)?btn('review','Duyệt kết quả','outline')+(r.review==='ACCEPTED'&&!r.chosen?btn('official','Chọn chính thức','primary'):''):'')}`)+
    (r===current?current.past.map((x,i)=>btn('past-'+i,'Lịch sử · v'+x.method+' · CSV v'+x.version+' · hồ sơ r'+x.revision+' · '+qc(x),'item')).join(''):'')+
    (r===current&&role==='P'?btn('surveyFor','Khảo sát của phiên','outline','file'):'')+
    (r.reason?note('Lý do thay đổi · '+esc(r.reason)):'')+
    (r===current&&role==='A'?btn('quarantine','Cách ly phiên gán sai','bad'):''));
}
function review(){
  popup('Duyệt kết quả',context(current)+note(`${runCode(current)} · ${qc(current)} · chưa tính điểm. Kiểm tra khả năng sử dụng trước khi quyết định.`)+
    field('Quyết định *',select('decision','Quyết định',[['ACCEPTED','Chấp nhận'],['REJECTED','Từ chối']],'ACCEPTED'))+
    field('Lý do *','<textarea id="reason" required maxlength="500"></textarea>')+
    actions(btn('conflict','Mô phỏng xung đột','outline'),btn('decide','Lưu quyết định','primary')));
}
const modes={preview:'Chưa xác nhận',current:'Đã duyệt · hiện hành',history:'Lịch sử · từng được chọn'};
function format(r){
  selected=r;
  const mode=!official(r)?'preview':current===r?'current':'history';
  popup('Mẫu báo cáo',context(r)+note(runCode(r)+' · '+qc(r))+
    field('Chế độ xuất',select('mode','Chế độ xuất',Object.entries(modes).filter(([k])=>k==='preview'||k===mode),mode))+
    field('Định dạng',select('format','Định dạng',['CSV','XLSX','PDF'],'CSV'))+
    note('CSV tải được với số liệu giả lập. XLSX mô phỏng trang tính. PDF dùng hộp thoại in của trình duyệt.')+
    btn('generate','Tạo bản mẫu','primary'))
}
function generate(){
  const r=selected,mode=$('#mode').value,type=$('#format').value;
  const head=['participant','date','type','runId','status','review','qc','demoSha256','metric','value','unit','reason'];
  const data=metrics(r).map(([k,v,u])=>[r.person,r.date,r.kind,runCode(r),modes[mode],r.review,qc(r),demoHash(r),k,v,u,v==null?'SCORING_METHOD_UNDEFINED':!u?'UNIT_UNKNOWN':'']);
  const csv=[head,...data].map(row=>row.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')).join('\r\n');
  report={csv,name:runCode(r)+'-'+mode+'.csv'};
  popup('Đang tạo báo cáo','<progress class="progress"></progress>'+btn('denyReport','Mô phỏng thu hồi quyền','outline'));
  timer=setTimeout(()=>{
    const sheet=`<h3>Trang 1 · Chỉ số</h3><div class="scroll"><table><thead><tr>${head.slice(8).map(c=>'<th>'+c+'</th>').join('')}</tr></thead><tbody>${data.map(row=>'<tr>'+row.slice(8).map(c=>'<td>'+(c??'—')+'</td>').join('')+'</tr>').join('')}</tbody></table></div><h3>Trang 2 · Nguồn và giới hạn</h3>`;
    const pdf=`<h3>Kết quả mô tả · ${r.kind}</h3><div class="dl">${pair('Số mẫu',fmt(r.n))}${pair('RMS ch1',fmt(r.rms))}${pair('RMS ch2',fmt(r.rms/2))}${pair('Điểm','Chưa có phương pháp')}</div>`;
    popup('Báo cáo '+type+' · Mẫu',note('<b>'+modes[mode]+'</b> · Dữ liệu giả lập','pending')+context(r)+
      (type==='CSV'?'<pre class="scroll">'+esc(csv)+'</pre>':type==='XLSX'?sheet:pdf)+
      note(`SHA-256 giả lập · ${demoHash(r)}<br>${runCode(r)} · ${r.review} · QC ${qc(r)} · phương pháp v${r.method}<br>Chưa xác nhận đơn vị ch1/ch2 và ý nghĩa mã. Chưa thể tính điểm.`)+
      actions(btn('format','Đổi định dạng','outline'),type==='CSV'?btn('download','Tải CSV mẫu','primary'):type==='PDF'?btn('print','In hoặc lưu PDF','primary'):''));
  },850)
}
function download(){
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob(['\uFEFF',report.csv],{type:'text/csv;charset=utf-8'}));
  link.download=report.name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000)
}
document.addEventListener('change',e=>{
  const el=e.target;
  switch(el.id){
    case 'person':person=el.value;render();break;
    case 'kindFilter':filter=el.value;showList();break;
    case 'dayFilter':showList();break;
    case 'audioFilter':case 'compareKind':case 'methodFilter':case 'metricFilter':compare();break;
    case 'plan':planned=+el.value;log('Cập nhật lịch tháng 12');render();break;
  }
});
modal.addEventListener('cancel',()=>clearTimeout(timer));
document.addEventListener('click',e=>{
  const a=e.target.closest('[data-act]')?.dataset.act;
  if(!a)return;
  clearTimeout(timer);
  const [op,arg]=a.split('-');
  if(Object.hasOwn(navs,a)){page=a;current=null;render();return}
  switch(op){
    case 'dismiss':modal.close();return;
    case 'account':return account();
    case 'logout':case 'login':return account(true);
    case 'wrong':case 'locked':$('#loginError').innerHTML=note(a==='wrong'?'Thông tin sai. Chọn lại tài khoản mẫu.':'Tài khoản bị khóa. Liên hệ quản trị viên.','bad');return;
    case 'temp':return popup('Đổi mật khẩu tạm',note('Chỉ mô phỏng đổi mật khẩu và thu hồi phiên cũ. Không nhập mật khẩu thật.')+btn('login','Đổi và đăng nhập lại','primary'));
    case 'role':current=null;return setRole(arg);
    case 'reset':surveyData.clear();seed();access=true;closed=false;logs=[];profile=1;planned=2;count=7;current=null;return setRole('P');
    case 'surveys':return surveyHub(date);
    case 'surveyFor':return surveyHub(current.date);
    case 'who':person=arg;page='home';break;
    case 'prev':case 'next':month=shift(month+'-01',op==='prev'?-1:32).slice(0,7);break;
    case 'today':case 'day':date=a==='today'?today:a.slice(4);month=date.slice(0,7);break;
    case 'range':count=+arg;break;
    case 'clear':filter='Tất cả';break;
    case 'new':current=null;return form();
    case 'edit':return form(true);
    case 'open':case 'export':current=records().find(r=>r.id===+arg);return op==='open'?details():format(current);
    case 'replace':draft={...current,edit:false,version:Math.max(current.version,current.next?.version||0,...current.past.map(r=>r.version))+1,reason:'',past:[],next:null};return pick();
    case 'sample':case 'broken':$('#csv').value='';$('#case').value=a==='sample'?'ok':'bad';return choose({name:draft.kind+(a==='sample'?'-demo':'-error')+'.csv',size:a==='sample'?12000420:280});
    case 'send':draft.scenario=$('#case').value;return transfer();
    case 'pause':return popup('Đã tạm dừng',note('Đã nhận '+(+arg*20)+'%. Giữ nguyên tệp để tiếp tục.')+actions(btn('wrongFile','Chọn nhầm tệp','outline'),btn('resume-'+arg,'Tiếp tục','primary')));
    case 'wrongFile':return popup('Tệp không khớp',note('Sai kích thước hoặc dấu nhận dạng. Chọn lại đúng tệp.','bad')+btn('resume-1','Dùng lại tệp ban đầu','primary'));
    case 'resume':draft.scenario='ok';return transfer(+(arg||2));
    case 'cancelJob':return popup('Đã hủy xử lý',note('Chưa có kết quả mới.')+btn('retry','Chạy lại','primary'));
    case 'retry':if(draft.scenario==='error')draft.scenario='ok';return processing();
    case 'details':return details();
    case 'check':case 'analyze':
      if(profile===current.method)return popup('Đã có kết quả',context(current)+note('Giữ lại kết quả với cùng CSV, hồ sơ và phương pháp. QC · '+qc(current))+btn('details','Xem kết quả','primary'));
      return submitReason('Kiểm tra lại với phương pháp v'+profile,reason=>{
        draft={...current,edit:true,reason,scenario:current.blocked?'bad':'ok'};
        processing()
      });
    case 'candidate':return details(current.next);
    case 'past':return details(current.past[+arg]);
    case 'select':return submitReason('Chuyển từ CSV v'+current.version+' sang v'+current.next.version,reason=>{
      const past=[snapshot(current),...current.past];
      Object.assign(current,current.next,{reason,past,next:null});date=current.date;month=date.slice(0,7);log('Chọn CSV v'+current.version+' · '+reason);render();details();
    },current.next);
    case 'review':return review();
    case 'conflict':return popup('Phiên đã thay đổi',note('409 · Quyết định chưa lưu. Đọc lại bản mới nhất trước khi duyệt.','warn')+btn('details','Tải lại phiên','primary'));
    case 'decide':{
      const reason=$('#reason').value.trim();
      if(!reason)return $('#reason').reportValidity()&&$('#reason').focus();
      current.review=$('#decision').value;current.chosen=false;
      const entry=actor()+' · '+current.review+' · '+reason;
      (current.reviews??=[]).unshift(entry);log(runCode(current)+' · '+entry);render();return details()
    }
    case 'official':return submitReason('Chọn kết quả chính thức',reason=>{current.chosen=true;log('Chọn '+runCode(current)+' · '+reason);render();details()});
    case 'quarantine':return submitReason('Cách ly và ngừng chia sẻ',reason=>{current.hidden=true;log('Cách ly #'+current.id+' · '+reason);modal.close();render();toast('Đã cách ly. Hãy tạo phiên mới cho đúng người.')});
    case 'confirm':if(!$('#reason').value.trim())return $('#reason').reportValidity()&&$('#reason').focus();return callback($('#reason').value.trim());
    case 'format':return format(selected);
    case 'generate':return generate();
    case 'denyReport':return popup('Không thể xuất',note('Quyền đã thay đổi. Liên hệ quản trị viên.','bad'));
    case 'download':return download();
    case 'print':return window.print();
    case 'members':return popup('Phân quyền',note('P01, P02 · Tài khoản cá nhân<br>P03 · Chưa có tài khoản')+note('NV2 · Duyệt và xuất cho P01<br>NV1 · Nộp cho '+(access?'P01 và ':'')+'P03')+note('ADMIN · Quản lý toàn nghiên cứu'));
    case 'publish':profile++;log('Công bố v'+profile+' cho Focus và Sleep. Bản trước đã khóa.');break;
    case 'study':case 'access':current=null;return submitReason(a==='study'?(closed?'Mở lại nghiên cứu':'Đóng nghiên cứu'):(access?'Thu hồi quyền P01':'Phân công P01'),reason=>{
      if(a==='study')closed=!closed;else access=!access;
      log((a==='study'?(closed?'Đóng':'Mở lại'):(access?'Giao P01':'Thu hồi P01'))+' · '+reason);modal.close();render()
    })
  }
  render()
});
render();
