function summarize(entries){
  let income=0, spent=0, by={}
  for(const e of entries){
    if(e.kind==='Income') income+=e.amount
    else { spent+=e.amount; by[e.category]=(by[e.category]||0)+e.amount }
  }
  return {income,spent,by,balance:income-spent}
}
function statusText(used,max){
  return used>max?'Over budget':used===max?'Limit reached':used>=max*.8?'Near limit':'On track'
}
if(typeof module!=='undefined') module.exports={summarize,statusText}
