"""Draw Phase IV figures exclusively from the public numeric tables."""
from pathlib import Path
import csv
import json

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

B = Path(__file__).resolve().parents[1]
D = B/'results'/'phase4'
OUT = B/'.build'/'phase4'
INK, GRAY, PAPER, GRID = '#112d43', '#506577', '#ffffff', '#e3ebee'
GREEN, BLUE, ORANGE, BAND = '#007468', '#375da8', '#ba4821', '#d9efea'
mpl.rcParams.update({'font.size':11.5,'axes.spines.top':False,'axes.spines.right':False,
    'axes.spines.left':False,'axes.edgecolor':GRID,'axes.titleweight':'bold',
    'axes.titlelocation':'left','axes.labelcolor':INK,'text.color':INK,'axes.titlesize':13,
    'xtick.color':GRAY,'ytick.color':GRAY,'xtick.major.size':0,'ytick.major.size':0,
    'xtick.major.pad':6,'ytick.major.pad':6,'axes.axisbelow':True,'axes.grid':True,
    'grid.color':GRID,'axes.grid.axis':'y','legend.frameon':False,
    'font.family':'DejaVu Sans','figure.facecolor':PAPER})


def read(name):
    with (D/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def col(rows,name):
    return np.array([float(r[name]) for r in rows])


def start(h,k,title,sub):
    f=plt.figure(figsize=(12,h))
    for dy,s,size,color,weight in [(.37,k,10,GREEN,'bold'),(.84,title,20,INK,'bold'),
                                    (1.18,sub,12,GRAY,'normal')]:
        f.text(.047,1-dy/h,s,fontsize=size,color=color,weight=weight)
    return f


def finish(f,key,note):
    f.text(.047,.23/f.get_figheight(),note,fontsize=10.5,color=GRAY)
    f.savefig(OUT/(key+'.png'),dpi=156)
    plt.close(f)


def switch():
    f=start(8.2,'01    /    OVERLOAD PROTECTION      •      DIRECT SUMMER',
            'A switch that closes early enough to help',
            '3.68 MHz at −0.4 dB relative to DAC peak. Shading marks the four closures in this 64-clock window.')
    gate=next(r for r in json.loads((D/'thresholds.json').read_text())['grid']
              if r['sensor']=='x3' and r['delay']==0)
    lo,hi,mid=[gate[k] for k in ('lower_inclusive','upper_exclusive','H')]
    bar=f.add_axes([.052,.704,.895,.107])
    bar.set(xlim=(0,30),ylim=(-1,1))
    bar.axis('off')
    bar.plot([lo,hi],[0,0],color=BAND,lw=10,solid_capstyle='butt')
    for x,label,s,c,m in [(lo,'E015  •  lower edge','kept running',GREEN,'o'),
                          (mid,'Midpoint','both crossed 32',ORANGE,'D'),
                          (hi,'Upper limit','excluded',GRAY,'o')]:
        bar.plot(x,0,m,ms=9,color=c,mfc='white' if x==hi else c,mew=1.8)
        bar.text(x,.48,f'{label}   {x:.3f}',color=c,ha='center',weight='bold')
        bar.text(x,-.69,s,ha='center',color=GRAY)
    axes=[f.add_axes([.113,h,.843,.140]) for h in (.495,.304,.113)]
    a,b,c=axes
    data=[r for r in read('switch_samples') if r['segment']=='e015_trip']
    trace=[r for r in data if r['policy']=='E015']
    n0=int(next(r['n'] for r in trace if int(r['trip'])))
    for ax in axes:
        for r in trace:
            t=int(r['n'])-n0
            if int(r['first_closed']):
                ax.axvspan(t,t+1,color=BAND,lw=0,zorder=0)
        ax.set_xlim(-16,48)
        ax.set_xticks(range(-16,49,8))
        ax.axhline(0,color=GRAY,lw=.7,alpha=.6)
    for ax in [a,b]:
        ax.tick_params(labelbottom=False)
    for sign in (-1,1):
        a.axhline(sign*lo,linestyle=':',color=GREEN,lw=1.2)
    for mode,color,style,lw in [('OFF',ORANGE,'--',1.6),('E015',GREEN,'-',2.3)]:
        rows=[r for r in data if r['policy']==mode]
        t=col(rows,'n')-n0
        a.plot(t,col(rows,'x3'),style,lw=lw,color=color,label='Unprotected' if mode=='OFF' else 'E015')
        b.plot(t,1000*col(rows,'vc2_V'),style,lw=lw,color=color)
        c.step(t,col(rows,'word')/15,where='post',linestyle=style,lw=lw*.82,color=color)
    rc=read('switch_comparison')
    b.scatter(col(rc,'n')+1-n0,1000*col(rc,'vc2_end'),s=16,ec=BLUE,fc='white',lw=1.1,zorder=4)
    a.set_ylabel('Sensor $x_3$\n(model units)')
    b.set_ylabel('Across C₂\n(mV)')
    c.set_ylabel('DAC word\n(peak = 1)')
    c.set_ylim(-1.18,1.18)
    c.set_xlabel(f'Clocks from the first trip at decision {n0:,}   •   phase 2 of 64 (zero-based)',labelpad=5)
    handles=a.get_legend_handles_labels()[0]
    handles += [Line2D([],[],color=GREEN,ls=':',label='±4.179'),
                Line2D([],[],color=BLUE,marker='o',mfc='white',ls='',label='Active-RC SPICE')]
    a.legend(handles=handles,loc='lower center',bbox_to_anchor=(.48,.98),ncol=4,fontsize=10.5)
    finish(f,'switch','The interval above guarantees timely closure on two starts. Both runs crossed 32 at the midpoint. C₂ uses our 0.1 V/unit scale.')


def transfer():
    f=start(7.8,'02    /    PROTECTION      •      64 STARTS PER LEVEL',
            'Which signal does the detector watch?',
            'Each point represents a tested threshold. The paired third state is also its flash input. Sampling is once per clock.')
    table=read('guard_sweep')
    for i,(model,sensor,title) in enumerate([('direct','x3','Direct · third stage'),
            ('direct','flash','Direct · flash input'),('pair','x3','Pair · flash input')]):
        rows=[r for r in table if (r['model'],r['sensor'])==(model,sensor)]
        h=col(rows,'H_milli')/1000
        quiet=col(rows,'quiet_peak_micro')[0]/1e6
        peak=col(rows,'peak3_micro')/1e6
        cross=col(rows,'above32')
        for y,values in [(.54,peak),(.175,cross)]:
            ax=f.add_axes([.093+i*.313,y,.257,.213])
            ax.axvline(quiet,ls=':',color=GRAY)
            ax.scatter(h,values,s=48,c=[ORANGE if c else GREEN for c in cross],zorder=3)
            chosen=4179 if sensor=='x3' else 3217
            select=h==chosen/1000
            ax.scatter(h[select],values[select],s=116,edgecolors=INK,facecolors='none',zorder=4)
            if y>.5:
                ax.set_title(title,pad=12)
                ax.set_ylim(0,68)
                ax.axhline(32,ls='--',color=GRAY,zorder=1)
                if i==0:
                    ax.set_ylabel('Peak |x₃|')
            else:
                ax.set(ylim=(-.6,8),yticks=range(0,9,2))
                if i==0:
                    ax.set_ylabel('Runs above 32')
                ax.set_xlabel('Trigger level')
    finish(f,'transfer','Dotted line = quiet peak. Ring = 4.179 on stage 3 or 3.217 at the direct flash. Orange = a crossing at −0.4 dB, even if it returned.')


def evidence():
    f=start(8,'03    /    MODEL LIMITS      •      TWO INDEPENDENT EXPERIMENTS',
            'What kept us from predicting chip performance?',
            'The transistor surrogate and the synthetic noise study each failed a different test. Neither was fitted to the chip.')
    rows=json.loads((D/'devices_summary.json').read_text())['first_transition']
    for i,(m,scale,s,gate) in enumerate([('qerr',100,'Charge error  /  % of reference',1),
                                         ('cerr_ps',1,'Centroid error  /  ps',2)]):
        ax=f.add_axes([.096+i*.478,.545,.388,.17])
        r=rows[:4]
        errs=col(r,m)*scale
        ax.axvspan(-gate,gate,color=BAND)
        ax.axvline(0,color=GRAY,lw=1)
        for y,d in enumerate(errs):
            ink=GREEN if abs(d)<gate else ORANGE
            ax.plot([0,d],[3-y]*2,color=ink,lw=2)
            ax.scatter([d],[3-y],s=60,ec=PAPER,fc=ink,zorder=3)
            ax.annotate(f'{d:+.2f}',(d,3-y),xytext=(8 if d>0 else -8,0),textcoords='offset points',
                        va='center',ha='left' if d>0 else 'right',color=ink,weight='bold')
        ax.set(xlim=(-6.5,3.3) if i==0 else (-4,13),ylim=(-.5,3.5),yticks=range(4),
               yticklabels=['3 M','3 P','2 M','2 P'])
        ax.set_title(s,pad=10)
    f.text(.047,.789,'First nominal transition in the substitute DAC',weight='bold',fontsize=14)
    f.text(.047,.466,'Shading shows the acceptance limits. Adding isolated pulse responses misses both limits on DAC3 M.',color=GRAY)
    f.text(.047,.370,'Predicted signal-to-noise ratio as three assumed noise densities change',weight='bold',fontsize=14)
    ax=f.add_axes([.117,.124,.827,.203])
    for hz,color in [('4000000',GREEN),('16000000',BLUE)]:
        rows=[r for r in read('density') if r['hz']==hz]
        ax.plot(col(rows,'density_factor'),col(rows,'linear_snr_db'),'o-',color=color,label=f'{int(hz)//10**6} MHz')
    ax.legend(loc='upper right')
    ax.set(ylabel='Linear estimate (dB)',xticks=[0,.5,1,1.5,2])
    ax.set_xlabel('Multiplier on amplifier, feedback current and reference density   •   −4 dB, wide filter')
    finish(f,'limits','Resistor and source noise held fixed. These estimates test sensitivity to assumptions. They do not estimate the chip densities.')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    switch()
    transfer()
    evidence()
