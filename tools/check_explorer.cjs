// Optional offline UI logic check using Node's built-in VM and a small DOM stub.
// No renderer, network, filesystem access or imports inside generated script.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const page=fs.readFileSync('figures/explore.html','utf8');
class Element {
  constructor(){this.style={};this.children=[]}
  replaceChildren(){this.children=[]}
  appendChild(x){this.children.push(x)}
  setAttribute(k,v){this[k]=v}
  querySelector(){return this.children.find(x=>x.className==='sel')}
  focus(){}
}
const els={};
const document={createElement:()=>new Element(), getElementById:id=>els[id]??=new Element()};
for(const [id,v] of [['design','direct'],['edge',10],['level',5]])document.getElementById(id).value=v;
vm.runInNewContext(page.split('<script>')[1].split('</script>')[0],{document},{timeout:5000});
assert.match(els.rows.innerHTML,/88.00 dB/);
assert.match(els.rows.innerHTML,/1.5088/);
for (const design of ['direct','coupled','area','removed']){
  els.design.value=design;
  els.design.oninput();
  const buttons=els.grid.children.filter(x=>x.onclick);
  assert.equal(buttons.length,231);
  for(const b of buttons) {
    b.onclick();
    assert.ok(els.grid.querySelector().title===b.title);
    assert.ok(!els.rows.innerHTML.includes('undefined'));
    assert.ok(els.point.textContent.includes(b.title.split(', ')[1]));
  }
}
console.log('Verified 924 level/edge selections across four feedback configurations.');
