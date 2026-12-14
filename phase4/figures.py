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
OUT = B/'figures'/'phase4'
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
                          (mid,'Midpoint','both runs stopped',ORANGE,'D'),
                          (hi,'Upper limit','excluded',GRAY,'o')]:
        bar.plot(x,0,m,ms=9,color=c,mfc='white' if x==hi else c,mew=1.8)
        bar.text(x,.48,f'{label}   {x:.3f}',color=c,ha='center',weight='bold')
        bar.text(x,-.69,s,ha='center',color=GRAY)
    axes=[f.add_axes([.113,h,.843,.140]) for h in (.495,.304,.113)]
    a,b,c=axes
    data=[r for r in read('shield_trace') if r['segment']=='e015_trip']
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
    rc=[r for r in read('rc_switch') if r['case']=='autonomous_0.25']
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
    finish(f,'switch','The interval above guarantees timely closure on two starts. Only the lower edge worked here. C₂ uses our 0.1 V/unit scale.')


def transfer():
    f=start(8.45,'02    /    PHASE TRANSFER      •      FROZEN E015 DETECTOR',
            'The same rule fails on five paired-DAC starts',
            'First guard stop in millions of clocks at −0.4 dB. An open circle at the top means the run reached the horizon.')
    tab=read('transfer')
    for i,(top,name) in enumerate([('direct','Direct summer'),('pair','Retuned pair')]):
        ax=f.add_axes([.105,.615-i*.248,.85,.173])
        cases=[r for r in tab if int(r['horizon'])==2**21 and r['level']=='-4' and r['topology']==top]
        end=2**21/1e6
        ax.axhline(end,c=GRAY,ls=':',lw=1)
        for j in [2,7]:
            ax.axvspan(j-.5,j+.5,color=BAND,alpha=.9)
        for policy,color,marker in [('OFF',GRAY,'o'),('E015',GREEN,'o')]:
            for reached in [False,True]:
                s=[r for r in cases if r['policy']==policy and (r['status']=='enclosed')==reached]
                x=col(s,'phase')+(.16 if policy=='E015' else -.16)
                y=np.minimum(end,col(s,'completed')/1e6)
                if not reached and policy=='E015':
                    ax.scatter(x,y,marker='X',s=70,fc=ORANGE,ec=PAPER,lw=.5,zorder=5)
                    for u,v in zip(x,y):
                        ax.text(u,v+.19,str(round(u)),ha='center',color=ORANGE,weight='bold',fontsize=10)
                else:
                    ax.scatter(x,y,marker=marker,s=30 if policy=='OFF' else 41,ec=color,
                               fc='none' if reached else color,lw=1.3,zorder=3)
        ax.set(xticks=[0,8,16,24,32,40,48,56,63],xlim=(-1,64),ylim=(-.09,2.25),
               yticks=[0,1,end],yticklabels=['0','1','2.097'])
        ax.set_title(name,pad=10)
        if i==0:
            handles=[Line2D([],[],marker=m,color=c,ls='',mfc=fc,label=s) for m,c,fc,s in
                     [('o',GRAY,GRAY,'Unprotected'),('o',GREEN,'none','E015 finished'),('X',ORANGE,ORANGE,'E015 stopped')]]
            ax.legend(handles=handles,loc='lower right',bbox_to_anchor=(1,1.0),ncol=3,fontsize=10.5)
        else:
            ax.set_xlabel('Start phase index   •   the two shaded starts informed the choice of detector')
    ax=f.add_axes([.105,.115,.85,.14])
    rows=read('shield_blocks')
    for i,color,m in [(2,GREEN,'o'),(7,BLUE,'s')]:
        subset=[r for r in rows if r['case_id']==f's4-d{i:02d}-m4-i0-E015']
        ax.plot(col(subset,'block'),col(subset,'delta_sndr_db'),marker=m,c=color,lw=1.7,label=f'Phase {i}')
    ax.set_title('After restoration  /  direct summer',pad=8)
    ax.set(ylabel='Δ SNDR (dB)',xticks=range(1,9),ylim=(-3.3,2.4),yticks=[-3,0,2],xlim=(.8,8.2))
    ax.axhline(-3,color=ORANGE,ls='--')
    ax.set_xlabel('Block after return to peak 0.5   •   32,768 clocks each')
    ax.legend(loc='lower right',bbox_to_anchor=(1,1),ncol=2,fontsize=10.5)
    finish(f,'transfer','Δ is relative to a clean phase-matched control. Dashed line marks the −3 dB floor. Guard stops concern the model only.')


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
    f.text(.047,.370,'Rising SNR markers in the synthetic noise study',weight='bold',fontsize=14)
    ax=f.add_axes([.117,.124,.827,.203])
    rows=[r for r in read('spectra_boxes') if r['mode']=='joint' and r['plot_fs']=='0' and r['path']=='wide'][:7]
    ax.axhspan(-1,1,color=BAND)
    ax.axhline(0,color=GREEN,lw=1)
    for n,r in enumerate(rows,1):
        def delta(k):
            return float(r[k])-float(r['target'])
        ink=BLUE if int(r['inside']) else ORANGE
        ax.plot([n]*2,[delta('min_snr'),delta('max_snr')],lw=3.3,color=ink,solid_capstyle='round')
        ax.scatter([n],[delta('center')],s=68,color=ink,ec=PAPER,zorder=4)
    ax.set(ylabel='SNR residual (dB)',ylim=(-1.6,3.65),yticks=[-1,0,1,2,3],xlim=(.5,7.5),xticks=range(1,8),
           xticklabels=[f"{float(r['x_dac']):.1f}" for r in rows])
    ax.set_xlabel('Marker center in dB relative to DAC peak   •   assumed full scale −4 dB, wide filter')
    finish(f,'limits','Dots show median minus target. Bars span the horizontal reading grid. Four of seven touch the ±1 dB reading band.')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    switch()
    transfer()
    evidence()
