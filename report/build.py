"""Create the standalone, vector-only public report from the compact results."""
from pathlib import Path
from math import ceil
import csv
import json
import sys
from io import BytesIO

import fitz
from matplotlib import get_data_path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from phase4.archive import audit,read,DATA
audit()
REV='1c9254ae407d684b5e8028df6793b85e50b08375'
REPO='https://github.com/electronjoe/mitteregger-jssc06-ctsdm'
DOI='https://doi.org/10.1109/JSSC.2006.884332'
W,H=595,842
X=49
L=W-2*X
ink='#112e43'
teal='#006e64'
muted='#40596a'
paper='#fcfbf7'
tint='#e2f1eb'
rule='#ccdad9'
amber='#ad4723'
white='#ffffff'
fonts=Path(get_data_path())/'fonts/ttf'
for name,f in [('sans','DejaVuSans'),('bold','DejaVuSans-Bold'),('serif','DejaVuSerif')]:
    pdfmetrics.registerFont(TTFont(name,str(fonts/(f+'.ttf'))))
buf=BytesIO()
c=canvas.Canvas(buf,pagesize=(W,H),pageCompression=1,invariant=1)
c.setTitle('Half a clock later | Revisiting the Mitteregger converter')
c.setAuthor('Independent reconstruction project')
c.setSubject('A study for Gerhard Mitteregger and the design team, revised 15 December 2026')

foot=[]
n=0
y=0


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def j(name):
    return json.loads((DATA/(name+'.json')).read_text())


def pick(rows,**keys):
    one,=[r for r in rows if all(str(v)==r[k] for k,v in keys.items())]
    return one


def rect(x,t,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,H-t-h,w,h,stroke=0,fill=1)


def line(x,t,x1,t1,color=rule,width=1):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width)
    c.line(x,H-t,x1,H-t1)


def width(text,font,size):
    return pdfmetrics.stringWidth(text,font,size)


def text(x,t,s,size=11,font='sans',color=ink,align='left',space=None):
    s=str(s)
    a=width(s,font,size)
    if space:
        need(a<=space+1,(n,s,a,space))
    x-=a*{'right':1,'left':0,'center':.5}[align]
    need(x>=0 and x+a<=W and 0<t<H,(n,s,x,t))
    need(all(ord(k) in pdfmetrics.getFont(font).face.charWidths for k in s),(n,'unsupported glyph',s))
    c.setFont(font,size)
    c.setFillColor(HexColor(color))
    c.drawString(x,H-t,s)
    return a


def wrap(s,size,font,w):
    out=[]
    for word in s.split():
        if not out or width(out[-1]+' '+word,font,size)>w:
            out.append(word)
        else:
            out[-1]+=' '+word
    return out


def prose(s,size=11.55,leading=17.2,font='sans',color=ink,x=X,w=L):
    global y
    for row in wrap(s,size,font,w):
        text(x,y,row,size,font,color,space=w)
        y+=leading
    y+=9


def block(title,body):
    global y
    y+=10
    text(X,y,title,14,'bold',ink,space=L)
    y+=23
    prose(body)


def box(title,body):
    global y
    h=46+16*len(wrap(body,11,'sans',L-36))
    top=y-3
    rect(X,top,L,h,tint)
    rect(X,top,3,h,teal)
    text(X+17,top+22,title,11,'bold',teal,space=L-36)
    y=top+41
    prose(body,11,16,x=X+17,w=L-36)
    y=top+h+21


def table(headers,rows,widths,hi=(),compact=False):
    global y
    step=26 if compact else 31
    need(sum(widths)==L,(n,widths))
    t=y-4
    for i,row in enumerate([headers]+rows):
        rect(X,t,L,step,ink if i==0 else tint if i in hi else '#edf2f2' if i%2 else white)
        x=X
        for k,(v,w) in enumerate(zip(row,widths,strict=True)):
            font='bold' if i==0 or (k==0 and i in hi) else 'sans'
            color=white if i==0 else teal if i in hi else ink
            size=9.4 if i==0 else 10.6
            text(x+10 if k==0 else x+w-10,t+step/2+3.6,v,size,font,color,
                 'left' if k==0 else 'right',w-17)
            x+=w
        t+=step
    line(X,t,W-X,t)
    y=t+23


def small(s):
    prose(s,9.65,14.25,color=muted)


def pair(a,b):
    global y
    for k,(big,sub) in enumerate([a,b]):
        x=X+255*k
        line(x,y,x+239,y,teal,1.4)
        text(x,y+32,big,21,'serif',teal,space=239)
        lines=wrap(sub,10.6,'sans',235)
        need(len(lines)<=3,(n,sub))
        for index,s in enumerate(lines):
            text(x,y+54+15*index,s,10.6,'sans',muted)
    y+=105


def uri(x,t,label,target):
    url=target
    if not target.startswith('https:'):
        need((ROOT/target).exists(),target)
        rev='main' if target.startswith(('docs/','report/')) else REV
        url=f'{REPO}/blob/{rev}/{target}'
    a=text(x,t,label,9.2,'bold',teal)
    c.linkURL(url,(x,H-t-3,x+a,H-t+11),relative=0,thickness=0)
    return a+18


def new(section,title,lead,sources):
    global n,y,foot
    n+=1
    foot=sources
    c.bookmarkPage('p'+str(n),fit='XYZ',left=0,top=H,zoom=0)
    c.addOutlineEntry(f'{n:02}  {title}','p'+str(n))
    rect(0,0,W,H,paper)
    if n==1:
        return
    text(X,43,section.upper(),9,'bold',teal)
    text(W-X,43,'HALF A CLOCK LATER',9,'bold',muted,'right')
    line(X,56,W-X,56)
    size=min(26,26*L/width(title,'serif',26))
    need(size>=21,title)
    text(X,99,title,size,'serif',ink,space=L)
    y=133
    prose(lead,13.1,19.5,'sans',teal)
    y+=5


def done():
    print(n,'end of body',round(y))
    need(y<=760,(n,y))
    if n>1:
        line(X,760,W-X,760)
        text(X,781,'EVIDENCE',8.5,'bold',muted)
        x=X+68
        for label,target in foot:
            x+=uri(x,781,label,target)
        need(x-18<=W-X,'links')
        text(X,810,'15 DECEMBER 2026',8.5,'bold',muted)
        if n!=2:
            text(W/2,810,'Reading guide',9,'bold',teal,'center')
            c.linkRect('Go to contents','p2',(225,28,370,46),thickness=0)
        text(W-X,810,f'{n:02}   /   18',9,'bold',muted,'right')
    c.showPage()


def result(name):
    return 'results/phase4/'+name


def trace(vals,x,t,w,h,lo,hi,color):
    coords=[(x+w*i/(len(vals)-1),t+h*(hi-v)/(hi-lo)) for i,v in enumerate(vals)]
    path=c.beginPath()
    path.moveTo(coords[0][0],H-coords[0][1])
    for u,v in coords[1:]:
        path.lineTo(u,H-v)
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(1.8)
    c.drawPath(path)


def guide(page,topic):
    global y
    line(X,y-15,W-X,y-15)
    text(X,y+6,f'{page:02}',11,'bold',teal)
    text(X+37,y+6,topic,11.4,'sans',ink,space=455)
    c.linkRect(topic,'p'+str(page),(X,H-y-13,W-X,H-y+15),thickness=0)
    y+=32


# The switch signal and all plotted circuit values are generated by this project.
samples=[r for r in read('switch_samples') if r['segment']=='e015_trip' and r['policy']=='E015']
trip=next(r for r in samples if r['trip']=='1')
when=int(trip['n'])
sweep=read('guard_sweep')
phase=read('phase_outcomes')
extended=read('long_guard')
flash=read('flash_outcomes')
diag=j('diagnostics')
rc=read('continuation')
diagnosis='docs/phase-iv-results.md'
long=pick(extended,model='pair',phase=55)
back=int(long['return32'])-int(long['first32'])
passed=sum(int(r['rescue']) for r in flash)
trips=sum(int(r['trips']) for r in extended if r['model']=='direct')
survived=sum(r[k+'_on']=='enclosed' for r in phase for k in ['direct','pair'])
need((passed,back,trips,survived)==(124,9,671185,123),'report inputs changed')

new('','Half a clock later','',[])
rect(0,0,W,410,ink)
text(X,57,'AN INDEPENDENT RECONSTRUCTION',9.6,'bold','#92dbbf')
text(W-X,57,'15 DECEMBER 2026',9.6,'bold',white,'right')
text(X,151,'Half a clock later',46,'serif',white)
text(X,197,'Revisiting the feedback loop in your 2006 converter',16,'sans','#d7f1e9')
text(X,241,'For Gerhard Mitteregger and the design team',12.5,'bold',white)
for i,row in enumerate(samples):
    if row['first_closed']=='1':
        rect(X+L*i/63,282,L/63,103,'#204858')
line(X,333,W-X,333,'#588086',.7)
trace([float(r['vc2_V']) for r in samples],X,282,L,103,-.28,.28,'#98e8c8')
text(X,436,'Simulated voltage across the second capacitor. Shading marks four switch closures.',9.6,'sans',muted)
y=502
prose('Which voltage did the detector watch?',20,26,'serif')
prose('Gerhard, that detail changed the outcome of our most revealing test. When we compared the same voltage in both versions of your loop, a difference we first attributed to the design disappeared.',13,20)
y+=28
line(X,y,W-X,y)
y+=26
text(X,y,'THE STUDY WE REVISITED',9,'bold',teal)
y+=24
prose('G. Mitteregger, C. Ebner, S. Mechnig, T. Blon, C. Holuigue and E. Romani',10.8,15)
prose('A 20-mW 640-MHz CMOS Continuous-Time ΣΔ ADC With 20-MHz Signal Bandwidth, 80-dB Dynamic Range and 12-bit ENOB',12,17,'serif')
uri(X,795,'IEEE Journal of Solid-State Circuits  ·  December 2006  ·  41 (12)  ·  2641–2649',DOI)
done()

new('Reading guide','What changed after review?',
    'We first stopped a run if a simulated stage exceeded 32 in our own units. Continuing those runs changed our interpretation of all five apparent failures.',
    [('Both reviews','docs/phase-iv-review-response.md'),('Measurements',diagnosis),('Claim table',result('claims.csv'))])
pair((f'{back} clocks','Time for one highlighted case to come back inside our numerical limit.'),(f'{passed} of {passed}','Crossings avoided when both models watched the same signal at the same threshold.'))
block('What we could establish','Two timed feedback currents can produce exactly the required correction in our ideal equations. A second test found that one simple protection rule worked across both models under nominal conditions. The result was sensitive to component values.')
block('What stays with the original team','Your measurements of the fabricated chip stand on their own. We reconstructed plausible circuits and could not recover the actual gains, detector settings or noise sources. We found no high-confidence error in the paper.')
y+=13
for page,title in [(3,'What did we reconstruct, and with which tools?'),(5,'Why does the half-clock correction work?'),(8,'Can an overload occur in a bounded loop?'),(10,'Which voltage should trigger protection?'),(13,'How sensitive is the result, and what counts as recovery?'),(15,'How close did we get to the circuit and its measured performance?'),(17,'Which experiment would tell us the most next?')]:
    guide(page,title)
done()

new('The original design','What happens in one clock?',
    'The converter makes a coarse decision every 1.5625 nanoseconds. Feeding that decision back quickly lets the circuit preserve much finer detail over time.',
    [('Circuit model','docs/circuit.md'),('Reported quantities','data/claims.csv'),('Paper',DOI)])
table(['Stage','What it does'],[
    ['Input','Subtracts feedback current from the incoming signal'],
    ['Three integrators','Accumulate the difference continuously'],
    ['Flash','Chooses one of 16 codes at each clock edge'],
    ['Feedback','Turns the code back into currents'],
    ['Digital filter','Keeps the useful band and reduces the output rate']], [134,363],(3,))
block('Why four bits can be enough for each decision','The flash is a bank of 15 comparators. Each asks whether its input is above a threshold. Together they give a four-bit code. The feedback loop moves much of the rounding error above the signal band, where the digital filter can remove it. This is the central idea of a continuous-time sigma–delta converter.')
block('Which values belong to the chip?','The paper reports 640 million decisions and 40 million filtered samples per second. The signal band extends to 20 megahertz (MHz). The modulator used 20 milliwatts and the complete converter 58. Its reported dynamic range, the span of usable signal sizes, was 80 decibels (dB).')
box('Our units','We set the largest positive and negative feedback codes to +1 and −1. One step is 2/15. The model has no calibrated conversion from those units to on-chip voltage.')
done()

new('Reconstruction','How much could we infer?',
    'The paper specified the architecture and timing. We had to estimate the gains that determine how strongly the currents influence each stage.',
    [('Main model','docs/derivation.md'),('Second model','docs/independent.md'),('Numerical check','docs/octave.md')])
table(['Task','Original information','Our approach'],[
    ['Translate the loop','MATLAB method described','Python and SciPy'],
    ['Estimate the gains','Response and timing','Two separate fits'],
    ['Compare decisions','No original code stream','A second solver and Octave'],
    ['Check the circuit','Partial circuit description','Assumed devices in ngspice'],
    ['Verify ideal claims','Published design argument','Lean and interval bounds']], [132,182,183])
block('First we let the two programs disagree','SciPy is a numerical library. We used it to advance the circuit directly from one switching event to the next. We call its main gain set E1. The estimated correction gain was 0.9615. A second program fitted selected response readings and took small time steps. It estimated 0.9429. At half amplitude the two code sequences first differed on the twelfth decision.')
block('Then we gave them the same gains','With matching gains, all 36,864 decisions in another comparison agreed. GNU Octave, a separate calculation package, checked 256 decisions. This supports the numerical implementation. Both programs still share our interpretation of the circuit.')
small('MATLAB and GNU Octave are calculation programs. We used C for the long loops, Lean to check a mathematical proof, and ngspice to simulate circuits.')
done()

new('Feedback timing','Why wait half a clock?',
    'A change of code reaches one feedback path before the other. The two copies disagree for half a clock. Their difference is a short pulse.',
    [('Current paths','docs/circuit.md'),('Transition tests','results/circuit.json'),('Proof assumptions','formal/physical.md')])
top=y+23
for i,txt in enumerate(['Decision','Half clock','One clock','1½ clocks']):
    u=X+148+i*105
    line(u,top,u,top+137)
    text(u,top-9,txt,9.4,'bold',muted,'center')
for i,(label,values) in enumerate([('Earlier copy',[0,1,1]),('Later copy',[0,0,1]),('Difference',[0,1,0])]):
    t=top+33+46*i
    text(X,t-7,label,11.2,'bold',teal if i==2 else ink)
    for a,v in enumerate(values):
        u=X+148+105*a
        if i==2 and v:
            rect(u,t-23,105,23,tint)
        if a:
            line(u,t-23*values[a-1],u,t-23*v,teal if i==2 else ink,2)
        line(u,t-23*v,u+105,t-23*v,teal if i==2 else ink,2)
y=top+163
small('One upward step. Only the correction currents are shown. A downward step reverses the pulse. There is no pulse if the code stays the same.')
block('Two ways to deliver the correction','Three digital-to-analog converters (DACs) turn codes into currents. In the direct model we subtract a scaled copy of the previous code just before the flash. In the paired model we send the difference pulse into the final integrator. Each pulse adds the change in the code, so its accumulated charge can represent the correction.')
block('Why a charge calculation alone falls short','At 640 MHz the two edges are 781.25 picoseconds apart. The second and third stages interact throughout that time. Their exchange can keep oscillating after the pulse ends. To cancel this oscillation we needed to adjust more than the pulse strength.')
box('The test on the next page','Ground the analog input, force exactly the same digital sequence in both models and compare what the flash sees at each decision.')
done()

with (ROOT/'results/returns.csv').open() as f:
    pulses=list(csv.DictReader(f))
new('Feedback timing','What exactly did we prove?',
    'With the input grounded and three gains adjusted, the two ideal models give the same flash input at every decision for any sequence of codes.',
    [('Pulse errors','results/returns.csv'),('Derivation','docs/note.md'),('Lean theorem','formal/lean/Feedback.lean')])
prose('We tested a single +1 command followed by zeros. This deliberately bypasses the flash, because zero lies between two legal codes. The entries are paired minus direct in normalized units.')
tbl=[]
for label,k in [('Match charge alone','area'),('Adjust three gains','coupled')]:
    a=pick(pulses,model=k,probe='pulse')
    tbl.append([label]+[f'{float(a[key]):.6f}'.replace('-', '−') if abs(float(a[key]))>=1e-6 else '< 0.000001' for key in ['sample1','sample2','peak']])
table(['How the pair was set','First sample','Second sample','Peak error'],tbl,[175,100,115,107],(2,))
small('Peak is the largest absolute difference over 256 clocks. The adjusted numerical peak was about 4 × 10⁻¹³ model units.')
block('How a finite test became an exact statement','One condition matches the first sample. Two more eliminate the remaining oscillation for either starting phase of that oscillation. The proof uses the fact that the linear response to a sequence of changes is the sum of their separate responses.')
block('Which part a computer checked','Lean checks the logical steps of a mathematical proof. It verified the feedback identity with exact switching times and consistent initial conditions, including the stored previous code. Equal sampled feedback can coexist with different voltages between samples.')
box('An important exception','Apply a unit step to the analog input while imposing identical codes. The first samples differ by about 0.0111. The theorem isolates the feedback contribution. It leaves the signal paths free to differ.')
done()

with (ROOT/'results/retune_summary.csv').open() as f:
    summary=list(csv.DictReader(f))
new('A fair comparison','Could a redesigned loop do without it?',
    'Yes. Removing the correction alone quickly exhausted our original test. Redesigning the gains gave a working alternative with a measurable trade-off.',
    [('Redesign','docs/retune.md'),('64-phase results','results/retune_summary.csv'),('Review','reviews/2026-12-13-a04a3a0.md')])
prose('For each design we started a 4.013 MHz sine at 64 equally spaced points in its cycle, called starting phases. Its peak was 0.631, or −4 dB relative to the maximum DAC code. We tried both an abrupt start and a gradual rise over 4,096 clocks.')
tbl=[]
for label,name in [('Redesigned without correction','retuned_no_direct'),('E1 direct','E1'),('E1 paired currents','E1_pair'),('Redesigned with correction','retuned_direct')]:
    ramp=pick(summary,design=name,start='ramp')
    abrupt=pick(summary,design=name,start='abrupt')
    tbl.append([label,f"{float(ramp['sndr_db_mean']):.1f} dB",f"{abrupt['escapes']} / 64"])
table(['Loop','Slow start, mean SNDR','Abrupt, stops'],tbl,[218,159,120],(2,3))
small('Signal-to-noise-and-distortion ratio (SNDR) measures how clean the output is. Higher is better. All gradual starts completed. We scored the next 32,768 clocks.')
block('Why we changed the comparison','An independent review pointed out that simply removing the correction penalized one design. We let each version readjust its gains while holding timing, the frequency of strongest noise rejection and the peak noise gain fixed. Even the best design found by that search need not be optimal.')
box('What a stop means throughout this report','We ended the original trial if the magnitude of any sampled stage exceeded 32. We chose that number to limit the calculations. A crossing can be temporary. It establishes neither amplifier clipping nor runaway on a chip.')
done()

rs=read('residuals')
new('Bounds and limitations','Can small threshold shifts matter?',
    'A comparator can choose a different code near a threshold. We asked if small shifts can also take the flash outside its nominal input range.',
    [('Threshold proof','formal/offsets.md'),('Trim sensitivity',result('residuals.csv')),('Joint bounds','formal/joint.md')])
prose('We allow half a code step beyond either outer code. An excursion means the flash input magnitude exceeds 16/15, about 1.067. An excursion and a stage crossing 32 are very different events.')
pair(('4 MHz','Both ideal models stay in range for the entire specified test, however long it runs.'),('16 MHz','Two allowed fixed patterns produce excursions at decisions 89 and 31.'))
block('What the guarantee assumes','Start from rest at phase zero and −4 dB with ideal timing. Each threshold may shift by up to a quarter of one code step at every decision. At 4 MHz we enclosed all reachable states in a region that maps back inside itself after a period. Repeating the argument gives an all-time result. Requiring a further quarter step of clearance remains open.')
block('Why the trim assumption changes the conclusion','A resistor ladder sets the thresholds. Comparator error left after adjustment can imitate a ladder error. For the two selected 16 MHz code histories, we bounded the least segment error needed as we changed that allowance.')
tbl=[]
for radius in ('1/8','3/16','1/4'):
    tbl.append([radius+' step']+[f"{int(pick(rs,model=m,radius_lsb=radius)['lower_nano_lsb'])/1e9:.4f}" for m in ('direct','pair')])
table(['Residual allowed','Direct, steps','Pair, steps'],tbl,[211,143,143],(3,),True)
small('The paper gives a residual below ¼ step. Both histories are possible with a perfect ladder under that limit. The tighter allowances are our assumptions.')
done()

new('Bounds and limitations','An excursion can repeat forever',
    'The flash can exceed its range repeatedly while every stage remains bounded. The distinction is easiest to see with two nearby input amplitudes.',
    [('Phase controls','formal/phase_controls.md'),('Bounds','formal/saturation.md'),('Crossing times',result('phase_outcomes.csv'))])
prose('We used a 3.68 MHz sine and increased its peak in 4,096 steps. Phase 2 means 2/64 of a turn, or 11.25 degrees. Both runs below use the direct model from rest, without protection. At an exact tie the flash chooses the higher code.')
table(['Input peak','Phase 2','Phase 7'],[
    ['−0.6 dB  ·  93.33%','Bounded forever','Bounded forever'],
    ['−0.4 dB  ·  95.50%']+[f"Crossed at {int(phase[i]['direct_off_clocks']):,}" for i in (2,7)]],[155,171,171],(1,))
small('Crossings refer to the first sampled state above 32 in magnitude. Counts include the gradual start. The peak rises by about 2.3% between tests.')
block('What a short simulation would miss','At the higher level the flash first went out of range at decision 3,603 in phase 2. The state did not cross 32 until almost two milliseconds later. Stopping immediately after the first excursion would have hidden that distinction.')
block('How we can say “forever” at the lower level','Interval arithmetic carries a lower and an upper limit through each calculation, rounding outward. For these two starts we found repeating sets of states that stay bounded. Every 4,000-clock block from decision 4,200 contains an excursion. Even between samples the stage magnitudes stay below 8.44 and 8.57 respectively.')
box('What transferred to the pair','At phases 0 and 32 both models stay bounded at the lower level despite recurring excursions. At phases 2 and 7 the corresponding all-time calculation for the pair was inconclusive.')
done()

new('Protection','What should close the switch?',
    'Your paper describes protection across the second capacitor, C₂. We had to choose what the detector watched, how quickly it acted and when it released.',
    [('Detector limits',result('thresholds.json')),('Screen',result('shield.json')),('Switch model','docs/phase-iv-shield.md')])
grid=j('shield')
pair((f"0 of {grid['primary']['count']}",'Planned settings passed the combined test on phases 2 and 7.'),
     (f"{len(grid['exploratory']['joint'])} of {grid['exploratory']['count']}",'Follow-up settings passed after we moved the triggers toward earlier action.'))
block('What the two-start test required','At the lower level, leave the loop alone. At the higher level, act before each unprotected crossing, keep all sampled states within 32 for 2,097,152 clocks, then recover a clean tone after the input drops. Half intervened at the lower level. The other half closed before the original crossing but still exceeded 32.')
block('Why we chose 4.179','E015 was the first follow-up setting that passed. It watches the magnitude of the third stage. Our all-time upper bound on the quieter starts was 4.178163. Rounding up set the trigger at 4.179. It closes immediately, stays closed at least four clocks and reopens when the sensed magnitude is at most 80% of the trigger.')
box('A proof margin can look misleadingly small','Only 0.000837 separates the trigger from our conservative bound. Across all 64 finite quiet runs the largest sampled value was about 3.864. The observed gap was about 0.315. Neither number specifies the required accuracy of the actual detector.')
small('The assumed discharge time constant was one sixteenth of a clock. We selected the follow-up settings after seeing the planned results. The same starts contributed to both tests.')
done()

new('Protection','The first closure, one clock at a time',
    f"At phase 2 and −0.4 dB, the third stage first crossed the trigger about 0.79 clock before the detector sampled it at decision {when:,}.",
    [('Generated samples',result('switch_samples.csv')),('Circuit readings',result('switch_comparison.csv')),('Switch timing','docs/phase-iv-shield.md')])
t=y+18
text(X,t-8,'VOLTAGE ACROSS C₂   /   ILLUSTRATIVE MILLIVOLTS',9,'bold',muted)
for i,row in enumerate(samples):
    if row['first_closed']=='1':
        rect(X+31+(L-45)*i/63,t+8,(L-45)/63,117,tint)
for u in (200,0,-200):
    a=t+66.5-117*u/560
    line(X+31,a,W-X-14,a,rule,.7)
    text(X+25,a+3,str(u).replace('-','−'),8.7,'sans',muted,'right')
trace([1000*float(r['vc2_V']) for r in samples],X+31,t+8,L-45,117,-280,280,teal)
for i in range(0,64,8):
    text(X+31+(L-45)*i/63,t+142,str(i-16).replace('-','−'),9.2,'sans',muted,'center')
y=t+168
small('Clocks relative to the first sampled trip. Shading marks four closures totaling 17 clocks. For illustration we assigned 0.1 volt per model unit.')
block('What each detector would have seen',f"At the trigger the third stage was {float(trip['x3']):.3f}. The flash saw {float(trip['flash']):.3f}, after the previous-code correction. With the same 4.179 threshold, a flash detector would have missed that sample. Waiting one extra clock to act changed the first code at 29,612.")
block('A second calculation with a circuit simulator','We connected resistors, capacitors and ideal amplifiers in ngspice. Starting from a supplied state at clock 29,594, the circuit chose all 64 words and all 128 half-clock switch settings correctly. The earlier history remained untested by that comparison.')
box('Starting from rest as a cross-check','We then applied a sine at its crest without the gradual rise. From zero state the circuit triggered at decision 3. Two solver step sizes agreed on all decisions and gates. See page 15 for what happened with a finite amplifier.')
done()

new('Protection','Why the paired model looked worse',
    'The original test applied one threshold to two different signals. Once we used the input to the flash in both models, the gap disappeared at nominal settings.',
    [('Original cases',result('phase_outcomes.csv')),('Flash rule',result('flash_outcomes.csv')),('Trigger sweep',result('guard_sweep.csv'))])
tbl=[]
for label,model,sensor,h in [('Direct · stage 3','direct','x3',4179),('Pair · same number','pair','x3',4179),('Pair · own level','pair','x3',3200),('Direct · flash','direct','flash',3217),('Pair · flash','pair','x3',3217)]:
    a=pick(sweep,model=model,sensor=sensor,H_milli=h)
    need(int(a['quiet_trips'])==0,'quiet')
    tbl.append([label,f'{h/1000:.3f}',f"{int(a['quiet_peak_micro'])/1e6:.3f}",f"{a['rescues']} / {a['off32']}",f"{int(a['peak3_micro'])/1e6:.2f}"])
table(['Detector','Trigger','Quiet peak','Avoided','Peak |x₃|'],tbl,[163,73,89,86,86],(4,5))
small('“Avoided” counts the starts that stayed inside 32 out of those that crossed without protection. Quiet peak refers to the sensed quantity. The last column gives the louder third-stage peak. All five settings left every quiet start alone.')
block('In the pair, the third stage already is the flash input','The threshold 4.179 sat about 8% above the direct quiet peak and 32% above the paired peak. We tried 3.2, the next tenth above the paired peak. Separately we tried the earlier follow-up rule E027, which watches the flash at 3.217 in both models. Both passed the paired crossing test.')
block('The five apparent failures came back',f"At phase 55 the unprotected paired run crossed 32 at clock {int(phase[55]['pair_off_clocks']):,}. E015 crossed at {int(long['first32']):,} and came back inside at {int(long['return32']):,}. We had treated that earlier crossing as evidence of worse behavior. All five paired runs returned. The result depends on the threshold. Neither design has a demonstrated advantage here.")
done()

new('Sensitivity','What changes if the components vary?',
    'At the same two inputs, a small common change in all three integrator time constants changed which starts needed protection.',
    [('Continuation tests',result('continuation.csv')),('Long runs',result('long_guard.csv')),('Model details',diagnosis)])
prose('The product of resistance and capacitance, RC, sets the integration time scale. We varied all three products together. We left the switch discharge rate, trigger and clock unchanged. These are numerical sensitivity tests, with 64 starts per row and level.')
tbl=[]
for pct in (98,99,100,101,102):
    low,high=[pick(rc,study='ramp',model='direct',rc_percent=pct,level_tenths=v,policy='E015') for v in (-6,-4)]
    tbl.append([f'{pct}%',low['off32'],low['acted'],high['off32'],high['rescues']])
table(['RC','Low, off','Low, trips','High, off','High, avoided'],tbl,[65,97,98,105,132],(3,))
small('Direct model. “Off” counts starts that crossed 32 without protection. “Trips” counts starts with at least one E015 action. Low and high are −0.6 and −0.4 dB.')
block('At short RC even the quieter input can be demanding','At 98%, E015 acted on 12 lower-level starts that would have stayed inside unaided. Four higher-level runs still crossed 32. All four returned, one after a peak near 135. At 102%, only seven higher-level controls crossed at all.')
pair(('134,217,728','Clocks per start in the longer, nominal higher-level check. About 210 milliseconds.'),(f'{trips:,}','Direct E015 trips across all 64 starts. No direct state crossed 32.'))
small('The paired model had six starts above 32, including one new crossing at clock 4,069,613. All returned and both models stayed within 64 throughout the extended check. Indefinite higher drive remains open.')
done()

new('Recovery','When can we stop watching?',
    'After reducing the input, we checked two things separately. Would the flash stay in range, and did the signal become clean again?',
    [('Recovery bounds',result('reentry.json')),('Blocks',result('shield_transfer.csv')),('Timing and quality',result('diagnostics.json'))])
rec=list(diag['recovery'].values())
count=sum(a['rescues'] for a in rec)
pair((f'{survived} of 128','Higher-level E015 runs reached the input reduction under the original cutoff.'),
     (f'{count} of {count}','Runs that avoided a crossing also passed the restored-tone test.'))
block('Ten consecutive clean decisions are sufficient','For E015 in either nominal model, start within 32 on every stage, with the switch open and no command waiting. Limit the restored input magnitude to 0.5 and its rate of change to 0.0181 per clock. A clean decision keeps the flash inside 16/15 and the switch open. After ten such decisions the remaining influence of the starting state is small enough to rule out a later excursion under these assumptions.')
bounds=[float(j('reentry')[m]['ten']['bounds']['flash']['total']) for m in ('direct','pair')]
small(f"Rounded upward, the later flash bounds are {ceil(bounds[0]*1e6)/1e6:.6f} direct and {ceil(bounds[1]*1e6)/1e6:.6f} paired. Ten is sufficient. The shortest possible sequence remains unknown.")
block('The experiment kept its original 24-decision test','Of the 123 runs, 113 qualified after 24 clocks, eight after 25, one after 26 and one after 51. The old count of 251 included 128 quiet runs without a trip. Four of the 123 higher-level runs would already have stayed within 32 without protection.')
a,b=[sum(v['pairs_by_end'][k] for v in rec) for k in ('2','3')]
low=min(v['after_first_min_db'] for v in rec)
box('Could a recovered tone pass a quality test?',f"We compared eight blocks of 32,768 samples with clean runs at the same phase. Two consecutive clean blocks had to match gain within 0.25 dB and lose at most 3 dB of SNDR. Of the 119 rescues, {a} passed blocks 1 and 2 and {b} passed 2 and 3. After block one the worst SNDR change was {low:.2f} dB. Differences ran both ways. This test excluded no surviving ramp, though it did distinguish some short bursts.".replace('-','−'))
done()

new('From equations to circuits','What did the circuit tests add?',
    'The ideal circuits agreed with the equations. Giving a simulated amplifier a finite response changed a decision on the very next clock.',
    [('Cold switch',result('cold_switch.csv')),('Held samples',result('diagnostics.json')),('Transistors',result('devices_summary.json'))])
a,b=diag['decision_one']
table(['4 MHz, decision 1','Value at the flash','Code'],[
    ['Exact ideal model',f"{float(a['ideal_x3']):.6f}",a['j']],
    ['Simulated ideal amplifier',f"{float(a['flash']):.6f}",a['j']],
    ['Simulated finite amplifier',f"{float(b['flash']):.6f}",b['j']]], [232,169,96],(3,))
small('Normalized units. The threshold at −2/15 separates the codes. A held sample is the value captured by a simulated switch. It differs slightly from the instantaneous mathematical value.')
block('What was actually independent?','We gave two circuit programs 64 previously withheld words, covering 39 distinct adjacent transitions. Six measured quantities were distinct. Each program agreed with the same equations. Imposed words or switch commands check wiring. The run from rest on page 11 let the circuit make its own decisions.')
block('Why the finite result matters','For a 4 MHz input at −4 dB from rest, a fixed 10 picosecond settling time on the paired feedback copy gives a bound of 1.059144, below 16/15. This allows errors of 0.004 per stage per clock, 0.001 in sensing and 0.004 in thresholds. Our assumed amplifier with 60 dB gain, 2 GHz bandwidth and 20 ohms output resistance exceeded the stage budget.')
nom,changed=[j('devices_summary')['by_condition'][k] for k in ('nominal','changed')]
box('A transistor model from a different process',f"Adding isolated pulse responses missed the charge or timing limit in {nom['excess']} of 28 nominal events and {changed['excess']} of 104 events under changed conditions. A separate four-waveform comparison found an interaction of 1.346 femtocoulombs on one branch. Its cause remains open.")
done()

new('Measured performance','Did we recover the reported 12 bits?',
    'We could explain why the feedback works. We could not match the measured noise and distortion together, so we cannot claim the chip’s effective resolution.',
    [('Tone results',result('spectra_ext_joint.csv')),('Power budget',result('spectra_budget.csv')),('Sensitivity',result('density.csv'))])
t=read('spectra_ext_joint')
tbl=[]
for db in [-6,-5,-4]:
    a=pick(t,mode='joint',plot_fs=0,path='wide',fs_dac=db)
    tbl.append([f'−{-db} dB',f"{float(a['snr4']):.2f}",f"{float(a['snr16']):.2f}",f"−{abs(float(a['thd4'])):.1f}"])
table(['Wide filter','4 MHz SNR','16 MHz SNR','4 MHz distortion'],tbl+[['Paper','76','76','−78']],[120,117,116,144],(4,))
small('All scores in dB. Signal-to-noise ratio (SNR) excludes harmonic distortion. The last column measures unwanted multiples of the test frequency relative to the tone. The simulation omits many physical sources of distortion.')
block('The closest complete result is at the edge','The −6 dB input is the lowest of seven tested drives. It gives the closest complete SNR comparison on this grid. The trend was still falling. Each of two filters reused one curve across 14 scale interpretations. Counting these as 28 independent experiments would overstate the evidence.')
d=read('density')
tbl=[['× '+r['density_factor'],r['linear_snr_db']+' dB'] for r in d if r['hz']=='4000000' and r['density_factor'] in ('0','1','2')]
table(['Three noise densities at −4 dB','Estimated 4 MHz SNR'],tbl,[260,237],(2,),True)
small('A linear estimate, with the resistor and source noise held fixed. We varied the assumed amplifier, feedback-current and reference noise together. A density describes noise amplitude per square root of bandwidth. Doubling it quadruples its power.')
prose('We verified the noise delivered to the first integrator. The real noise densities remain unknown.',11.3,16)
done()

new('What comes next','Which detail would help most?',
    'Gerhard, I would start with a sketch of the overload detector. A few labels could rule out entire families of explanations before another long simulation.',
    [('Sensitivity results',diagnosis),('Open proof',result('induction.json')),('Review response','docs/phase-iv-review-response.md')])
box('1   Which voltage, and at what instant?','Was the detector looking at the third stage, the input to the comparators, or another differential voltage? Could it close the switch between edges? What reopened it? A sketch of one event would be especially useful.')
block('2   Predict the next test before running it','Fix those choices and a voltage limit justified by the actual circuit. Hold back new starting phases and frequencies. Predict the first closure, largest swing, time spent beyond that limit and restored tone quality. Test at both ends of the component adjustment range.')
block('3   Isolate a possible source of interaction','Repeat the four transistor tests with a fixed summing voltage, then with a realistic load. If the interaction shrinks substantially at fixed voltage, the shared load is implicated. If it persists, the switching cells deserve a closer look.')
block('4   Establish a reference for the noise comparison','A calibrated second input level and the digital filter coefficients would narrow the uncertainty in the noise comparison. A short synchronized record of the capacitor voltage, switch state and digital words would answer a different question about protection.')
small('The central unknown is still the mapping from this normalized reconstruction to the fabricated circuit. Each proposed test removes a specific assumption. None requires the entire original design database.')
done()

new('Sources and reproduction','How to check this report',
    'The linked tables, code and proofs can be inspected without the original paper. Each page links the evidence closest to its question.',
    [('Original paper',DOI),('Repository',REPO),('Build guide','docs/reproduction.md'),('Report source','report/build.py')])
block('The original publication','G. Mitteregger, C. Ebner, S. Mechnig, T. Blon, C. Holuigue and E. Romani, IEEE Journal of Solid-State Circuits 41 (12), 2641–2649, December 2006. The identifier is 10.1109/JSSC.2006.884332.')
block('How this work was produced','GPT-6.3 Astra agents developed and checked the reconstruction. Two reviews prompted longer runs and new detector tests. Independent spectral audits checked scoring on shared measurements.')
prose('Use Linux, Python 3.12, GNU Make and a C compiler. Run these commands from the project directory in an isolated Python environment.',11.2,16)
table(['Command','Purpose'],[
    ['python -m pip install -r requirements.txt','Install the calculation tools'],
    ['make test smoke phase4-check','Check core results and assumptions'],
    ['make phase4-certify','Repeat the 514 original enclosures'],
    ['make phase4-extended JOBS4=4','Run the new, longer experiments']], [255,242],(),True)
small('JOBS4=4 assigns four workers. Circuit reruns require ngspice 44.2. Transistor tests also need the external device kit described in the guide.')
box('Evidence version  ·  '+REV[:9],'The data links point to a fixed project revision. The method notes link to the maintained explanations. The all-time interval results depend on the equations, code, compiler and outward rounding. Lean checks the separate ideal feedback identity.')
done()

need(n==18,'page count')
c.save()
pdf=fitz.open(stream=buf.getvalue(),filetype='pdf')
need(len(pdf)==18 and len(pdf.get_toc())==18,'bookmarks')
for p in pdf:
    need(not p.get_images() and p.get_links(),'vector and links')
    for l in p.get_links():
        need(l['kind']==fitz.LINK_URI and l['uri'].startswith(('https://doi.org/',REPO)) or
             l['kind']==fitz.LINK_GOTO and 0<=l['page']<18,('link destination',l))
    for x1,y1,x2,y2,*_ in p.get_text('words'):
        need(0<x1<x2<W and 0<y1<y2<H,'page boundary')
out=ROOT/'docs/half-a-clock.pdf'
if '--check' in sys.argv:
    need(out.read_bytes()==buf.getvalue(),'PDF differs')
else:
    out.write_bytes(buf.getvalue())
print('18 pages, linked contents and page sources. No embedded images.')
