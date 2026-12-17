const form=document.querySelector('form'), area=document.querySelector('#results'), submit=document.querySelector('#score');
const friendly={max_dpd_12m:'Maximum days past due (12 months)',foir_after_loan:'Repayment burden',loan_amount:'Loan amount (₹)',monthly_income:'Monthly income (₹)',income_regularity:'Income regularity (0–1)'};
const codes={occupation:['Salaried','Shop-based','Home-based','Gig worker','MSME owner'],income_proof:['Salary slip','Income tax return','Bank statement','Self-declared']};
const title=k=>friendly[k]||k.replaceAll('_',' ').replace(/^./,x=>x.toUpperCase());
function add(parent,tag,text){const n=document.createElement(tag);n.textContent=text;parent.append(n);return n}
let prior=null;
async function load(){submit.disabled=true;const d=await (await fetch('/api/credit')).json();for(const f of d.fields){const l=add(form,'label',title(f.key));const el=add(l,codes[f.key]?'select':'input','');if(codes[f.key])codes[f.key].forEach((v,i)=>add(el,'option',v).value=i);else Object.assign(el,{type:'number',step:'any',min:f.min,max:f.max,required:true});el.name=f.key;el.value=d.example[f.key]}submit.disabled=false}
const pct = value => (value*100).toFixed(2)+'%';
const pp = value => (value>=0?'+':'−')+Math.abs(value).toFixed(2)+' pp';
const visible = items => items.filter(t=>!t.sensitive);
const condition = term => term.condition.replace(term.field,title(term.field));

function termList(parent, terms, method) {
  const list = add(parent,'dl','');
  list.className='terms';
  for(const term of terms){
    add(list,'dt',method==='shap'?title(term.field):condition(term));
    add(list,'dd',pp(term.pp));
  }
}
function details(parent,text){
  const panel=add(parent,'details','');
  add(panel,'summary',text);
  return panel;
}
function renderExplanations(r){
  const s=add(area,'section',''); s.id='shap';
  add(s,'h2','SHAP · main explanation');
  add(s,'p','From a '+pct(r.shap.baseline)+' reference default probability to '+pct(r.probability)+' for this application. Positive contributions raise the estimate; negative contributions lower it. Values are in percentage points (pp).');
  const top=visible(r.shap.terms).slice(0,5);
  termList(s,top,'shap');
  const remainder=r.shap.terms.filter(t=>!top.includes(t)).reduce((sum,t)=>sum+t.pp,0);
  add(s,'p','Remaining contributions combined: '+pp(remainder)+'.');
  add(s,'small','Reference: 20 representative synthetic applications on the approval side of the threshold. Repayment burden is recalculated for each combination.');
  const l=add(area,'section',''); l.id='lime';
  add(l,'h2','LIME · local comparison');
  add(l,'p','A separate linear model approximates the ensemble near this application using 2,000 sampled variations. Each weight describes a condition in that approximation.');
  const limeTop=visible(r.lime.terms).slice(0,5);
  termList(l,limeTop,'lime');
  add(l,'p','Local estimate '+pct(r.lime.approximation)+' · difference from ensemble '+pp(r.lime.error_pp)+' · weighted R² '+r.lime.r2.toFixed(3));
  add(l,'small','R² near 1 means a closer fit across the sampled variations. A low value calls for caution even when the local estimate matches this application.');
  const shared=top.filter(t=>limeTop.some(v=>v.field===t.field));
  add(l,'p','In both top-five lists: '+(shared.length?shared.map(t=>title(t.field)).join(', '):'none')+'.');
  const sensitive=details(area,'Sensitive inputs · officer review');
  for(const method of ['shap','lime']){
    add(sensitive,'h3',method.toUpperCase());
    termList(sensitive,r[method].terms.filter(t=>t.sensitive),method);
  }
  const extra=details(area,'Additional model checks');
  add(extra,'p','Average decrease after replacing each input with reference values and recalculating repayment burden.');
  for(const d of r.drivers)add(extra,'p',title(d.field)+' · '+pp(d.change_pp));
  add(extra,'h3','Group contributions');
  for(const [g,v] of Object.entries(r.groups))add(extra,'p',g+' · '+v.toFixed(3)+' log-odds');
}
form.addEventListener('input',()=>{
  if(prior){area.replaceChildren();add(area,'p','Inputs changed. Re-score to update both explanations.');}
});
form.onsubmit=async e=>{
  e.preventDefault();
  const body=Object.fromEntries([...new FormData(form)].map(([k,v])=>[k,Number(v)]));
  const inputs=[...form.querySelectorAll('input,select')];
  for(const input of inputs)input.disabled=true;
  submit.disabled=true;area.replaceChildren();
  add(area,'p','Scoring the application and calculating SHAP and LIME…');
  try{
    const res=await fetch('/api/credit/score',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    const r=await res.json();
    if(!res.ok)throw Error(r.detail||'Scoring failed');
    area.replaceChildren();
    add(area,'small',r.model+' · XGBoost + LightGBM + MLP · '+r.version.slice(0,12));
    add(area,'h2',r.denied?'Application declined':'Application approved');
    add(area,'p','Predicted default probability '+pct(r.probability)+' · decision threshold '+pct(r.threshold));
    if(prior)add(area,'p','Previous decision: '+(prior.denied?'declined':'approved')+' at '+pct(prior.probability)+'. Change: '+pp((r.probability-prior.probability)*100)+'.');
    renderExplanations(r);
    add(area,'small',r.rows+' model rows · decision record '+r.receipt.slice(0,14));
    prior=r;submit.textContent='Re-score application';area.scrollIntoView();
  }catch(e){area.replaceChildren();add(area,'p',e.message);}
  finally{submit.disabled=false;for(const input of inputs)input.disabled=false;}
};
load().catch(e=>add(area,'p',e.message));
