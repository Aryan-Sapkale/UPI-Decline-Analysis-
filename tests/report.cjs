const assert = require('node:assert/strict');
const fs=require('node:fs');
const html=fs.readFileSync('./outputs/UPI-Report.html','utf8');
// Stub the output fields for a source-level unit test without a running web browser.
const fields = {};
for (const [,id] of html.matchAll(/id="([^"]+)"/g)) fields[id]={value:'',textContent:'',innerHTML:''};
fields.data.textContent=html.split('type="application/json">')[1].split('</script>')[0];
fields.reduction.value='20';
const d={querySelectorAll:()=>[],getElementById:id=>fields[id]};
const code=html.split('<script>')[1].split('</script>')[0];
const examine=new Function('document',code+`
return {
  selectRole(v){role=v;render()}, selectMode(v){mode=v;renderPlot()},
  filtered,scenario,table
}`);
const api=examine(d);
const f=fields;
assert(f.metrics.innerHTML.includes('51.35%'));
assert(f.story.innerHTML.includes('State Bank of India'));
assert(f.whatif.innerHTML.includes('11.59M'));
assert(f.whatif.innerHTML.includes('6.29M'));
assert(f.ratio.textContent==='1.84×');
api.selectMode('rate');assert(f.story.innerHTML.includes('Baroda U.P.'));
api.selectRole('beneficiary');
assert(f.story.innerHTML.includes('Rajasthan Marudhara'));
assert(f.metrics.innerHTML.includes('41.69%'));
assert(f.bars.innerHTML.includes('13.80%'));
f.reduction.value=0;api.scenario();assert(f.whatif.innerHTML.includes('0.00M'));
f.reduction.value=50;api.scenario();assert(f.whatif.innerHTML.includes('10.09M'));
f.next.onclick();assert(f.count.textContent.includes('9–16'));f.back.onclick();
f.query.value='Bank of India';api.table();assert.equal(api.filtered().length,4);
f.query.value='zzzz';api.table();assert(f.download.disabled);
f.query.value='';api.table();
let downloaded;
const orig=URL.createObjectURL;
URL.createObjectURL=b=>{downloaded=b;return 'local-test'};
d.createElement=()=>({click:()=>{}});
f.download.onclick();URL.createObjectURL=orig;
downloaded.text().then(text=>{
  assert.equal(text.split('\r\n').length,51);
  assert(text.includes('beneficiary'));
  assert(text.includes('"Bank Of India"'));
  console.log('Report logic, field output, scenario arithmetic, pagination, search & CSV content passed.')
});
