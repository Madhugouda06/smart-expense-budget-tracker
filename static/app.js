const $=id=>document.getElementById(id)
const today=new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,10)
const money=n=>(n/100).toLocaleString('en-IN',{style:'currency',currency:'INR'})
const opts=arr=>arr.map(x=>'<option>'+x+'</option>').join('')
const palette=['#126b55','#ea984d','#7663ad','#51a6b1','#df655f','#90ad4b','#ab628c','#718482']
let data,editing,visible=[],version=0
$('month').value=today.slice(0,7)
$('day').max=today

async function api(path,body,method=body?'POST':'GET'){
  const r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json','X-Pocket':'1'},body:JSON.stringify(body)})
  if(r.status===401&&!path.startsWith('auth')){
    $('home').hidden=true
    $('auth').hidden=false
    document.querySelectorAll('dialog').forEach(d=>d.close())
    return null
  }
  if(!r.ok){
    const doc=new DOMParser().parseFromString(await r.text(),'text/html')
    throw Error(doc.querySelector('p')?.textContent||'Request failed')
  }
  return r.json()
}
window.onunhandledrejection=e=>{e.preventDefault();alert(e.reason.message)}
async function login(mode,name,password){
  await api('auth/'+mode,{name,password})
  $('auth').reset()
  await load()
}
$('auth').onsubmit=e=>{
  e.preventDefault()
  login(e.submitter?.value||'login',$('username').value,$('password').value)
}
$('demo').onclick=()=>login('login','demo','Team2Demo!')
$('logout').onclick=async()=>{await api('logout',{});location.reload()}
$('month').onchange=load
async function load(){
  const v=++version
  const m=$('month').value||today.slice(0,7)
  $('month').value=m
  const result=await api('month?month='+encodeURIComponent(m))
  if(!result||v!==version)return
  data=result
  $('auth').hidden=true
  $('home').hidden=false
  $('who').textContent='HELLO, '+data.name.toUpperCase()
  const {income,spent,balance,by}=summarize(data.entries)
  $('stats').innerHTML=[['Net savings',balance],['Income',income],['Expenses',spent]].map(([label,n])=>
    '<div class="card">'+label+'<b>'+money(n)+'</b></div>').join('')
  $('limits').innerHTML=Object.entries(data.limits).map(([cat,max])=>{
    const used=cat==='Overall'?spent:by[cat]||0
    const color=used>=max?'#ce543c':used>=max*.8?'#eea54c':'#158067'
    return '<div class="row"><b>'+cat+'</b><span class="'+(used>=max*.8?'warn':'good')+'">'+statusText(used,max)+'</span></div>'+
      '<div class="muted">'+money(used)+' of '+money(max)+' · '+money(Math.abs(max-used))+(used>max?' over':' left')+'</div>'+
      '<div class="track"><div style="width:'+Math.min(100,used/max*100)+'%;background:'+color+'"></div></div>'
  }).join('')||'<p>Set an overall or category limit to start tracking your spending.</p>'
  const ranked=Object.entries(by).sort((a,b)=>b[1]-a[1])
  let angle=0
  const parts=ranked.map(([,n],i)=>palette[i]+' '+angle+'deg '+(angle+=360*n/spent)+'deg')
  $('mix').innerHTML=spent?'<div class="ring" style="background:conic-gradient('+parts.join(',')+')"></div>'+
    ranked.map(([c,n],i)=>'<div class="row"><span><span class="dot" style="background:'+palette[i]+'"></span>'+c+'</span>'+money(n)+'</div>').join(''):'No expenses recorded.'
  $('insight').textContent=spent?ranked[0][0]+' accounts for '+Math.round(100*ranked[0][1]/spent)+'% of spending.':''
  render()
}
function render(){
  const q=$('query').value.trim().toLowerCase()
  visible=data.entries.filter(e=>(!$('filter').selectedIndex||e.kind===$('filter').value)&&(e.category+' '+e.note).toLowerCase().includes(q))
  $('list').replaceChildren()
  if(!visible.length)$('list').textContent='No matching entries.'
  for(const e of visible){
    const row=document.createElement('div')
    row.className='line'
    row.innerHTML='<div class="grow"><b></b><div class="muted"></div></div><b></b><div><button class="soft">Edit</button> <button class="soft warn">Delete</button></div>'
    row.querySelector('b').textContent=e.note||e.category
    row.querySelector('.muted').textContent=e.day+' · '+e.category
    const amount=row.children[1]
    amount.className=e.kind==='Income'?'good':''
    amount.textContent=(e.kind==='Income'?'+':'−')+money(e.amount)
    row.querySelector('button').onclick=()=>edit(e)
    row.querySelectorAll('button')[1].onclick=async()=>{
      if(confirm('Delete this entry?')){await api('entries/'+e.id,null,'DELETE');await load()}
    }
    $('list').append(row)
  }
}
$('query').oninput=$('filter').onchange=render
$('kind').onchange=()=>{$('category').innerHTML=opts($('kind').value==='Expense'?data.categories:['Salary','Freelance','Other'])}
function edit(e){
  editing=e?.id
  $('entry').reset()
  $('title').textContent=e?'Edit transaction':'New transaction'
  $('kind').value=e?.kind||'Expense'
  $('kind').onchange()
  if(e){$('category').value=e.category;$('note').value=e.note;$('amount').value=e.amount/100}
  $('day').value=e?.day||($('month').value<today.slice(0,7)?$('month').value+'-01':today)
  $('modal').showModal()
}
$('add').onclick=()=>edit()
$('entry').onsubmit=async e=>{
  e.preventDefault()
  const day=$('day').value
  if(await api('entries'+(editing?'?id='+editing:''),{day,kind:$('kind').value,category:$('category').value,
    amount:Math.round($('amount').value*100),note:$('note').value})){
    $('modal').close()
    $('month').value=day.slice(0,7)
    $('query').value=''
    $('filter').selectedIndex=0
    await load()
  }
}
$('group').onchange=()=>{$('value').value=(data.limits[$('group').value]||0)/100||''}
$('limitBtn').onclick=()=>{
  $('group').innerHTML=opts(['Overall',...data.categories])
  $('group').onchange()
  $('budget').showModal()
}
$('cap').onsubmit=async e=>{
  e.preventDefault()
  await api('budget',{month:$('month').value,category:$('group').value,amount:Math.round($('value').value*100)})
  $('budget').close()
  await load()
}
$('csv').onclick=()=>{
  const quote=x=>'"'+String(x).replace(/^\s*[=+@-]/,"'$&").replaceAll('"','""')+'"'
  const rows=visible.map(e=>[e.day,e.kind,e.category,(e.amount/100).toFixed(2),e.note].map(quote).join(','))
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob(['\ufeffDate,Type,Category,INR,Note\r\n'+rows.join('\r\n')],{type:'text/csv'}))
  a.download='PocketPlan-'+$('month').value+'.csv'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
load()
