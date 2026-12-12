"""Create a self-contained viewer with a finite grid and no remote resources."""
import json
from pathlib import Path
from report import read, subset


def build():
    data = []
    for row in subset(read('delay'), n=32768):
        data.append([row['design'],float(row['edge']),int(row['level']),
                     round(float(row['sndr_db']),2) if row['sndr_db'] else None,
                     round(float(row['rho']),4),int(row['clocks']),
                     *[round(float(row[k]),3) for k in ('x1','x2','x3')],int(row['over'])])
    Path('figures/explore.html').write_text(PAGE.replace('__GRID__',json.dumps(data,separators=(',',':'))))


PAGE = """<!DOCTYPE html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Half-clock delay experiment</title>
<style>
*{box-sizing:border-box}body{background:#f6f9fa;color:#142d45;font:16px/1.55 system-ui,sans-serif;margin:0}
main{max-width:1040px;margin:auto;padding:30px 4%}h1{letter-spacing:-.035em;line-height:1.1;font-size:clamp(30px,5vw,50px);margin:.2em 0}
p{color:#41586c;margin:.6em 0 1.3em}small{color:#006d62;font-weight:700;letter-spacing:.15em}
section{background:white;border:1px solid #d5e2e9;border-radius:12px;padding:18px;margin:1em 0}
.controls{display:flex;gap:2em;flex-wrap:wrap}label{flex:1;min-width:190px;font-weight:600}
select,input{display:block;width:100%;font-size:16px;margin-top:8px;accent-color:#007e73}
select{padding:5px 8px;background:white;border:1px solid #a4bac7;border-radius:5px;color:inherit}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px}
td,th{text-align:right;padding:8px;border-bottom:1px solid #e7edf0;white-space:nowrap}
td:first-child,th:first-child{text-align:left}th{color:#49637a;font-weight:500}
div.scroll{overflow:auto}tr.active{background:#ebf8f4}b{color:#00756a}.bad{color:#ac3d1b}
.grid{display:grid;grid-template-columns:35px repeat(21,1fr);gap:2px;min-width:570px;align-items:center}
.grid button{height:23px;border:0;color:#903a20;font-size:13px;cursor:pointer;padding:0}
.grid button.sel{outline:3px solid #f5a623;z-index:1}.grid span{font-size:12px;text-align:center}
.key{display:inline-block;padding:0 8px;margin:3px 0;border-radius:4px;font-size:14px}
h2{font-size:18px;margin:0 0 12px}.caption{font-size:14px}output{font-weight:bold;color:#006f65}
</style>
<main><small>CTΣΔ &nbsp; / &nbsp; BEHAVIORAL STUDY</small>
<h1>Move the feedback edge</h1>
<p>Each cell is a 4 MHz test of a 16-level converter clocked at 640 MHz. Select a level and an edge to compare architectures using the same drive. All values come from the simulated grid.</p>
<noscript>JavaScript is needed for this offline viewer. Open delay.png for the static comparison.</noscript>
<section><div class="controls">
<label>Model<select id="design"><option value="direct">Ideal direct term</option><option value="coupled">Retuned DAC pair</option><option value="area">Area only</option><option value="removed">Direct term removed</option></select></label>
<label>Edge &nbsp; <output id="ed"></output><input id="edge" type="range" min="0" max="20" value="10"></label>
<label>Level &nbsp; <output id="lev"></output><input id="level" type="range" min="0" max="10" value="5"></label>
</div><p class="caption" id="description"></p>
<div class="scroll"><div id="grid" class="grid"></div></div>
<p class="caption">Rows show input dB relative to DAC peak. Columns show main DAC delay in clocks. Gold marks your selection.</p>
<div id="key"></div></section>
<section><h2>Comparison at this input level</h2><div class="scroll">
<table><thead><tr><th>Feedback</th><th>Edge / T</th><th>SNDR</th><th>Max |pole|</th><th>Clocks</th><th>Max |state|</th><th>Over</th></tr></thead><tbody id="rows"></tbody></table>
</div><p aria-live="polite" id="point"></p></section>
<p class="caption">The zero-delay reference is resynthesized at zero. The last two controls were only tested at ½ T. Dashes mean unsimulated. For the DAC pair, DAC3 stays at T. A shifted first edge changes charge as well as latency.</p>
<p class="caption">SNDR includes distortion through the 20 MHz band. Each run allows 4,096 settling and 32,768 analysis clocks. Over counts decisions beyond 16/15. A sampled state above 32 ends the run. These finite observations and unity-gain poles cannot prove nonlinear stability or predict silicon limits.</p></main>
<script>
const data=__GRID__;
const levels=[-30,-18,-12,-9,-6,-4,-3,-2,-1,0,1];
const labels={direct:'Ideal direct',coupled:'Retuned pair',area:'Area only',removed:'Direct removed',zero:'Zero delay',naive:'Zero design delayed',half:'Half area'};
const notes={direct:'Only the main edge moves. The flash still subtracts D times the previous decision.',coupled:'The pair and two loop coefficients match the ideal sampled feedback at ½ T. DAC3 stays fixed.',area:'Half-clock pulse area matches the isolated final integrator. The local return is active without retuning.',removed:'Remove only the direct gain while keeping the proper filter fixed.'};
const colors=['#f4ded8','#fff0b5','#9fe2d1','#2ab6a0','#00786e','#104958'];
const by=id=>document.getElementById(id);
const find=(k,i,l)=>data.find(r=>r[0]===k && r[1]===i/40 && r[2]===l);
by('key').innerHTML='SNDR (dB) &nbsp;'+['× Limit','< 60','60 to 75','75 to 82','82 to 87','≥ 87'].map((t,i)=>'<span class="key" style="background:'+colors[i]+';color:'+(i>3?'white':'#142d45')+'">'+t+'</span>').join(' ');
function paint(){
 const k=by('design').value,i=Number(by('edge').value)+10,l=levels[by('level').value];
 by('ed').textContent=(i/40).toFixed(3)+' T';
 by('lev').textContent=l+' dB';by('description').textContent=notes[k];
 const grid=by('grid');grid.replaceChildren();
 const label=t=>{const x=document.createElement('span');x.textContent=t;grid.appendChild(x)};
 for(let u=10;u>=0;u--){
  label(levels[u]);
  for(let j=10;j<=30;j++){
   const r=find(k,j,levels[u]),v=r[3],b=document.createElement('button');
   b.style.background=colors[v===null?0:v<60?1:v<75?2:v<82?3:v<87?4:5];
   b.textContent=v===null?'×':'';
   b.title=levels[u]+' dB, '+(j/40)+' T, '+(v===null?'limit at '+r[5]+' clocks':v+' dB SNDR');
   b.setAttribute('aria-label',b.title);
   if(i===j && levels[u]===l){b.className='sel';b.setAttribute('aria-pressed','true')}
   b.onclick=()=>{by('edge').value=j-10;by('level').value=u;paint();grid.querySelector('.sel').focus({preventScroll:true})};
   grid.appendChild(b);
  }
 }
 label('');for(let j=10;j<=30;j++)label(j%5?'':j/40);
 by('rows').innerHTML=Object.keys(labels).map(t=>{
  const r=find(t,t==='zero'?0:i,l);
  if(!r)return '<tr><td>'+labels[t]+'</td><td colspan="6">—</td></tr>';
  return '<tr class="'+(t===k?'active':'')+'"><td>'+labels[t]+'</td><td>'+r[1]+'</td><td>'+
   (r[3]===null?'<span class="bad">Limit</span>':'<b>'+r[3].toFixed(2)+' dB</b>')+'</td><td>'+r[4]+
   '</td><td>'+r[5]+'</td><td>'+Math.max(...r.slice(6,9))+'</td><td>'+r[9]+'</td></tr>';
 }).join('');
 const r=find(k,i,l);
 by('point').textContent=labels[k]+' at '+r[1]+' T ('+(r[1]*1562.5).toFixed(2)+' ps), '+l+' dB. '+
 (r[3]===null?'State limit at clock '+r[5]+'. ':r[3]+' dB SNDR. ')+'Peak magnitudes of x₁, x₂ and x₃ are '+r.slice(6,9).join(', ')+'.';
}
for(const k of ['design','edge','level'])by(k).oninput=paint;
paint();
</script></html>"""
