'use strict';
// Chỉ lưu trong bộ nhớ của trang mẫu. Một phiếu trước có thể được chọn cho nhiều phiên.
const surveyData = new Map();
const scale10 = ['1','2','3','4','5','6','7','8','9','10'];
const yesNo = ['Có','Không','Chưa rõ'];
const baselineItems = [
  'Mở tủ lạnh để lấy một thứ nhưng lại lấy thứ khác',
  'Vào phòng định làm một việc nhưng lại làm việc khác',
  'Mất dấu cuộc trò chuyện vì lơ đãng',
  'Để đồ ở sai vị trí',
  'Quên lý do vào phòng khi bị phân tán',
  'Bắt đầu một việc rồi bị phân tán và chuyển sang việc khác',
  'Đọc nhiều đoạn văn rồi quên nội dung',
  'Phạm lỗi do đang làm một việc nhưng nghĩ đến việc khác',
  'Nhầm mục tiêu hành động, chẳng hạn đổ nước vào sai cốc',
  'Phải kiểm tra xem đã làm xong một việc chưa',
  'Làm mất vật dụng thường dùng',
  'Không thấy vật đang tìm dù đang nhìn thẳng vào nó'
];
const questionnaires = {
  baseline:baselineItems.map((q,i)=>['item'+i,q,scale10.slice(0,5)]),
  pre:[
    ['sleepiness','Buồn ngủ'],['fatigue','Mệt mỏi thể chất'],['stress','Căng thẳng'],['focus','Tập trung'],
    ['previousSleep','Ngủ đêm trước (giờ)','number',24],['nap','Ngủ trưa (phút)','number',1440],
    ['coffee','Có uống cà phê?',yesNo],['alcohol','Có dùng đồ uống có cồn?',yesNo],
    ['meds','Dùng thuốc có thể ảnh hưởng giấc ngủ?',yesNo],['event','Có sự kiện ảnh hưởng giấc ngủ?',yesNo],
    ['bed','Dự định đi ngủ lúc','time']
  ],
  Focus:[
    ['focus','Tập trung trong lúc thực hiện'],
    ['mind','Ít nghĩ lan man'],['noise','Ít bị tiếng ồn phân tán'],['ease','Dễ duy trì tập trung'],
    ['trend','Diễn biến tập trung',['Tăng dần','Không thay đổi','Giảm dần','Khác']]
  ],
  Sleep:[
    ['onset','Thời gian vào giấc',['Dưới 20 phút','20–40 phút','40–60 phút','Trên 60 phút','Không rõ']],
    ['problem','Gặp vấn đề khi ngủ?',yesNo],['awake','Tỉnh giữa đêm?',yesNo],['times','Số lần tỉnh nếu nhớ','number',null],
    ['external','Bị ảnh hưởng bởi yếu tố bên ngoài?',yesNo],['wake','Giờ thức cuối','time'],
    ['cause','Lý do thức',['Tự thức','Báo thức','Môi trường','Khác']],
    ['quality','Chất lượng ngủ'],['device','Thiết bị đã dùng',['MENTALade','MiniScreenPro','Cả hai','Không dùng','Chưa rõ']],
    ['agreement','Đồng ý với báo cáo App?',['Đồng ý','Không đồng ý','Khác','Không có báo cáo']],
    ['issue','Thiết bị gặp sự cố?',yesNo],['comfort','Độ thoải mái khi đeo']
  ]
};
const answer=(k)=>surveyData.get(k)?.at(-1);
const preKey=(d,i)=>'pre:'+person+':'+d+':'+i;
const preList=d=>Array.from(surveyData.keys()).filter(k=>k.startsWith(preKey(d,'')));
function surveyStatus(r){
  const post=answer('post:'+r.id);
  if(!post)return '';
  if(!post.prior)return ' · Chưa ghép phiếu trước';
  const history=surveyData.get(post.prior);
  if(post.revision!==r.revision||history?.length!==post.priorVersion)return ' · Cần ghép lại';
  const before=history.at(-1);
  if(r.kind==='Focus'&&before.focus&&post.focus)return ' · Tự đánh giá '+before.focus+' → '+post.focus+'/10';
  return ' · Đã ghép phiếu trước';
}
function surveyHub(d){
  if(role!=='P')return;
  const items=records().filter(r=>r.date===d);
  const base='baseline:'+person, pre=preList(d);
  const row=(key,title,kind,id='')=>`<button type="button" data-key="${key}" data-kind="${kind}" data-id="${id}" class="item"><span>${title}</span>${answer(key)?badge('Đã điền · v'+surveyData.get(key).length,'ok'):badge('Chưa điền','warn')}</button>`;
  popup('Khảo sát · '+fullDate(d),note(`${person} · Nghiên cứu âm thanh<br>Chỉ thử với câu trả lời giả lập. Tải lại trang sẽ xóa dữ liệu.`,'pending')+
    row(base,'Bảng hỏi nền · một lần','baseline')+
    '<h3>Trước thử nghiệm</h3>'+pre.map((k,i)=>row(k,'Phiếu '+(i+1)+' · '+esc(answer(k).recorded.replace('T',' ')),'pre')).join('')+
    btn('addPre',pre.length?'Thêm phiếu trước buổi':'Điền phiếu trước buổi','primary','add',closed?'disabled':'')+
    '<h3>Sau thử nghiệm</h3>'+items.map(r=>row('post:'+r.id,'#'+r.id+' · '+r.kind+' · '+(r.time||'Chưa rõ giờ')+(r.overnight?' · sáng hôm sau':'')+esc(surveyStatus(r)),r.kind,r.id)).join('')+
    (!items.length?note('Chưa có phiên. Sau khi tạo và nộp dữ liệu, quay lại đây để điền phiếu sau.'):note('Chọn đúng mã phiên. Có thể dùng chung một phiếu trước nếu phù hợp với cả hai giờ bắt đầu.')));
  modal.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>surveyForm(d,b.dataset.key,b.dataset.kind,items.find(r=>r.id===+b.dataset.id)));
  modal.querySelector('[data-act="addPre"]').onclick=()=>surveyForm(d,preKey(d,pre.length),'pre');
}
function surveyForm(d,key,kind,r){
  const old=answer(key)||{};
  const stamp=r&&r.overnight?shift(d,1):d;
  const defaults=stamp+'T'+(r?.end||'14:00');
  const question=([id,title,choices=scale10,max])=>{
    const v=old[id]??'';
    const box=Array.isArray(choices)?select(id,title,[['','Chưa trả lời'],...choices],v):
      input(id,choices,v,choices==='number'?'min="0" step="'+(id==='previousSleep'?0.1:1)+'" '+(max?'max="'+max+'"':''):'');
    return field(title,box);
  };
  const questions=[...questionnaires[kind]];
  if(r)questions.push(['audio','Có nghe âm thanh?',yesNo],['help','Hiệu quả âm thanh']);
  const pre=preList(d).map((k,i)=>[k,'Phiếu '+(i+1)+' · '+answer(k).recorded.replace('T',' ')]);
  const scale=kind==='baseline'?'Bản rút gọn câu chữ · 1 hiếm khi, 5 thường xuyên. Dùng để thử giao diện.':'Thang 1–10, từ thấp đến cao theo tên từng mục. Có thể để trống khi chưa rõ.';
  const title=kind==='baseline'?'Bảng hỏi nền':kind==='pre'?'Trước thử nghiệm':'Sau '+kind;
  popup(title,(r?context(r):note(person+' · '+fullDate(d),'pending'))+
    note(scale+' Chỉ nhập dữ liệu giả. Giờ mẫu có thể thay đổi. Các mục có * là bắt buộc.')+
    `<form id="survey" class="stack">
    ${field('Thời điểm điền mẫu *',input('recorded','datetime-local',old.recorded||defaults,'required'))}
    ${r?field('Liên kết phiếu trước',select('prior','Liên kết phiếu trước',[['','Chưa ghép'],...pre],old.prior)):''}
    <div class="fields">${questions.map(question).join('')}</div>
    <div role="alert" id="surveyFeedback"></div>
    ${actions(btn('backSurvey','Quay lại','outline'),closed?'':'<button class="primary">'+(old.recorded?'Lưu phiên bản mới':'Lưu phiếu mẫu')+'</button>')}
    </form>`);
  modal.querySelector('[data-act="backSurvey"]').onclick=()=>surveyHub(d);
  const form=$('#survey');
  if(closed)form.querySelectorAll('input,select').forEach(el=>el.disabled=true);
  function conditional(){
    if(r)$('#help').disabled=$('#audio').value!=='Có';
    if(kind==='Sleep')$('#times').disabled=$('#awake').value!=='Có';
  }
  if(!closed){form.onchange=conditional;conditional()}
  form.onsubmit=e=>{
    e.preventDefault();
    if(closed||role!=='P')return;
    const fields=Array.from(form.querySelectorAll('input,select')).filter(el=>!el.disabled);
    const data=Object.fromEntries(fields.map(el=>[el.id,el.value]));
    const error=msg=>$('#surveyFeedback').innerHTML=note(msg,'bad');
    if(!questions.some(([id])=>data[id]))return error('Hãy điền ít nhất một câu.');
    if(data.awake==='Có'&&data.times==='0')return error('Đã tỉnh giữa đêm thì số lần phải lớn hơn 0 hoặc để trống nếu không nhớ.');
    if(data.awake==='Không')data.times='0';
    if(r?.end&&data.recorded<stamp+'T'+r.end)return error('Phiếu sau phải được điền từ lúc kết thúc phiên. Kiểm tra ngày và giờ.');
    if(data.prior){
      const history=surveyData.get(data.prior);
      data.priorVersion=history.length;
      const delta=(Date.parse(d+'T'+r.time+'Z')-Date.parse(history.at(-1).recorded+'Z'))/60000;
      if(!r.time||!Number.isFinite(delta)||delta<0||delta>360)return error('Cần phiếu điền trong 6 giờ trước lúc bắt đầu. Có thể lưu chưa ghép.');
    }
    data.revision=r?.revision;
    if(!surveyData.has(key))surveyData.set(key,[]);
    surveyData.get(key).push(data);
    surveyHub(d);
  };
}
