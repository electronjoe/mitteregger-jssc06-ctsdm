"""Original visual analyses of simulated data. No image assets are inputs."""
from dataclasses import replace
from pathlib import Path
import json

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np

from report import read, subset, values as v, one
from study import DRIVE, candidate, second, response, db, run, OUT

ink, soft, line = '#142d45', '#476079', '#d7e1e9'
teal, blue, orange, purple = '#007e73', '#225db0', '#bd4823', '#7f4983'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':ink,
                     'axes.labelcolor':soft,'axes.edgecolor':line,'axes.titleweight':'bold',
                     'axes.titlepad':12,'axes.titlesize':13,'axes.spines.top':False,
                     'axes.spines.right':False,'xtick.color':soft,'ytick.color':soft,
                     'xtick.major.size':0,'ytick.major.size':0,'axes.axisbelow':True,
                     'grid.color':line,'grid.linewidth':.7,'legend.frameon':False,
                     'legend.fontsize':9,'lines.linewidth':2,'mathtext.fontset':'dejavusans'})
points = read('data/anchors')


def sheet(title, sub, height=9):
    fig = plt.figure(figsize=(14,height))
    fig.text(.055,.948,title,ha='left',va='center',size=22,weight='bold')
    fig.text(.055,.899,sub,ha='left',va='center',size=11.8,color=soft)
    return fig


def finish(fig, name, footer):
    fig.text(.055,.028,footer,size=9.6,color=soft)
    fig.savefig('figures/'+name+'.png',dpi=165,facecolor='white',metadata={'Software':'Matplotlib'})
    plt.close(fig)


def panel(fig, box, title, ylabel, xlabel=''):
    a = fig.add_axes(box)
    a.set_title(title,loc='left')
    a.set_ylabel(ylabel,labelpad=7)
    a.set_xlabel(xlabel,labelpad=6)
    a.grid(axis='y')
    return a


def marks(ax, series, yshift=0., label='Journal', **kw):
    data = subset(points,series=series)
    ax.errorbar(v(data,'x'),v(data,'y')-yshift,yerr=v(data,'y_uncertainty'),
                xerr=v(data,'x_uncertainty'),fmt='o',ms=5,mfc='white',mec=ink,ecolor=ink,
                elinewidth=1,capsize=2,label=label,zorder=6,**kw)


def delays():
    data = subset(read('delay'),n=32768)
    g = candidate()
    f = sheet('Delay sensitivity with the loop gains held fixed',
              '4 MHz sine   /   zero phase from reset   /   640 MHz clock   /   16 levels   /   ideal behavioral model',9.6)
    a = panel(f,[.073,.579,.389,.22],'A    Linearized loop at unity quantizer gain',
              'Largest pole magnitude','Main DAC delay  /  T')
    for k, label, c, style in [('removed','Direct term removed',orange,'-'),
                                ('direct','Ideal direct',blue,'-'),('coupled','Retuned pair',teal,'--')]:
        r = subset(data, design=k,level=-4)
        a.plot(v(r,'edge'),v(r,'rho'),style,label=label,color=c)
    a.axhline(1,color=soft,lw=1,ls=':')
    a.axvline(.5,color=soft,lw=.85,ls=':')
    a.set(xlim=(.25,.75),ylim=(.24,3.15),yticks=[.5,1,1.5,2,2.5],xticks=[.25,.375,.5,.625,.75])
    a.legend(ncols=3,loc='upper center',columnspacing=1.1,handlelength=1.7)
    a.annotate('0.449',(.5,.449),xytext=(12,-6),textcoords='offset points',color=teal,weight='bold')
    a.annotate('1.509',(.5,1.509),xytext=(12,-15),textcoords='offset points',color=orange,weight='bold')
    a = panel(f,[.562,.579,.393,.22],'B    First 36 clocks at ½ T and −4 dB',
              'Peak |state| so far','Completed clocks')
    for h,label,c,ls in [(replace(g,d=0.),'Removed',orange,'-'),(g,'Direct',blue,'-'),
                         (g.physical(),'Pair',teal,'--')]:
        t = run(h,36,DRIVE,record=True)
        y = np.maximum.accumulate(np.abs(np.vstack([t.trace[1:,:3],t.final])).max(axis=1))
        a.semilogy(np.arange(len(y))+1,y,ls,color=c,label=label)
        a.scatter(len(y),y[-1],c=c,s=22,zorder=5)
    a.axhline(32,color=soft,ls=':',lw=1)
    a.set(xlim=(0,37),ylim=(.015,95),yticks=[.03,.1,1,10,32],yticklabels=['0.03','0.1','1','10','32'])
    a.text(1.5,40,'State limit',color=soft,size=9)
    a.text(30,18,'29 clocks',color=orange,size=9,weight='bold')
    a.legend(loc='lower right',ncols=3)
    palette = mpl.colors.ListedColormap(['#fff0b5','#9fe2d1','#2ab6a0','#00786e','#104958'])
    palette.set_bad('#f4ded8')
    scale = mpl.colors.BoundaryNorm([0,60,75,82,87,100],palette.N,clip=True)
    edges = np.arange(10,31)/40
    levels = sorted(set(int(r['level']) for r in data))
    for x, key, title in [(.073,'direct','C    Ideal direct term'),(.562,'coupled','D    DAC pair with the second edge fixed at T')]:
        a = panel(f,[x,.205,.39,.236],title,'Input level  /  dB','Main DAC delay  /  T')
        z = np.array([[float(one(data,design=key,edge=format(e,'.12g'),level=y)['sndr_db'] or 'nan')
                       for e in edges] for y in levels])
        a.grid(False)
        a.pcolormesh(np.arange(22)-.5,np.arange(12)-.5,z,cmap=palette,norm=scale,
                     edgecolors='white',linewidth=.6)
        a.set(xticks=np.arange(0,21,5),xticklabels=['0.25','0.375','0.5','0.625','0.75'],
              yticks=range(11),yticklabels=levels)
        a.add_patch(Rectangle((9.5,levels.index(-4)-.5),1,1,ec='#ffbb35',fc='none',lw=2))
        for row,col in zip(*np.where(np.isnan(z))):
            a.text(col,row,'×',size=8,ha='center',va='center',color='#a6685b')
    f.text(.075,.097,'SNDR in 20 MHz',weight='bold',va='center',size=11)
    for i,(col,txt) in enumerate(zip([*palette.colors,'#f4ded8'],
                                     ['< 60','60 to 75','75 to 82','82 to 87','≥ 87 dB','×  State limit'])):
        x=.215+i*.116
        f.add_artist(Rectangle((x,.087),.022,.021,fc=col,transform=f.transFigure))
        f.text(x+.028,.097,txt,va='center')
    finish(f,'delay','4,096 settling + 32,768 recorded clocks per cell. Gold outlines mark −4 dB at ½ T. Input dB refers to DAC peak. Completion can occur with unstable linear poles.')


def architecture():
    f = sheet('One word, two edges, one decision',
              'Normalized state equations   /   T = 1.5625 ns   /   Δ = 781.25 ps   /   signs shown at the receiving stage',8.4)
    a = f.add_axes([.035,.5,.93,.344])
    a.set(xlim=(0,14),ylim=(0,4))
    a.axis('off')
    def box(x,y,w,h,header,eq,c):
        a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.03,rounding_size=0.08',
                                  facecolor=c+'0c',edgecolor=c,lw=1.3))
        a.text(x+w/2,y+.67*h,header,weight='bold',ha='center',va='center',color=c,size=11)
        a.text(x+w/2,y+.31*h,eq,ha='center',va='center',size=12)
    def arrow(x,y,u,w,c=soft):
        a.annotate('',(u,w),(x,y),arrowprops=dict(arrowstyle='-|>',color=c,lw=1.4,shrinkA=1,shrinkB=1))
    box(.65,1.7,2.05,1.16,'Error integral',r'$\dot x_1=u-a$',blue)
    box(3.45,1.7,2.37,1.16,'Local return',r'$\dot x_2=p x_1-\omega^2 x_3$',blue)
    box(6.58,1.7,3.35,1.16,'Last integrator',r'$\dot x_3=x_2+q x_1-r a$',blue)
    box(10.7,1.7,2.65,1.16,'Flash decision',r'$y_n=Q(x_3-D y_{n-1})$',teal)
    for l,r in [(.18,.63),(2.74,3.42),(5.86,6.54),(9.97,10.66),(13.38,13.93)]:
        arrow(l,2.28,r,2.28)
    a.text(.09,2.28,'u',ha='right',va='center')
    a.plot([2.99,2.99,8.1],[2.28,3.58,3.58],color=blue,lw=1.35)
    arrow(8.1,3.58,8.1,2.9,blue)
    a.text(5.45,3.73,'Feedforward from the first stage',ha='center',size=10,color=blue)
    a.plot([10.29,10.29,4.58],[2.28,1.19,1.19],color=purple,lw=1.35)
    arrow(4.58,1.19,4.58,1.67,purple)
    a.text(7.05,.92,'Resonator tap before the flash subtraction',ha='center',size=9.5,color=purple)
    a.plot([13.64,13.64,1.65],[2.28,.33,.33],color=teal,lw=1.35)
    arrow(1.65,.33,1.65,1.67,teal)
    arrow(9.6,.33,9.6,1.67,teal)
    a.text(5.1,.48,'Main hold  a(t)  •  decision delayed by Δ',ha='center',color=teal,size=10)
    a = panel(f,[.15,.142,.798,.277],'Two clocks with the physical feedback pair','','Time  /  T')
    a.set(xlim=(0,2),ylim=(-.5,3.95),xticks=[0,.5,1,1.5,2],
          yticks=[3.25,2.14,1.04,0],yticklabels=['Decision','DAC1 + DAC2   a','DAC3   b','Difference   a − b'])
    a.grid(False)
    a.tick_params(axis='y',pad=10)
    for x in [0,.5,1,1.5,2]:
        a.axvline(x,ls='-' if x%1==0 else ':',color=line)
    for x,k in enumerate(['$y_0$','$y_1$','$y_2$']):
        a.scatter(x,3.26,marker='v',s=57,color=ink,clip_on=False)
        a.text(x+.037 if x<2 else x-.035,3.26,k,ha='left' if x<2 else 'right',va='center',size=12)
    for y,c,edge in [(2.14,blue,.5),(1.04,orange,1.)]:
        a.step([0,edge,edge+1,2],[y-.27,y+.27,y-.27 if edge<1 else y+.27,y-.27],
               where='post',color=c,lw=2.4)
        a.text(edge/2,y-.13,'$y_{-1}$',ha='center',color=c)
        a.text(edge+.5,y+.39,'$y_0$',ha='center',color=c)
        if edge<1:
            a.text(1.75,y-.13,'$y_1$',ha='center',color=c)
    a.fill_between([0,.5,1,1.5,2],[0,.4,0,-.4,0],step='post',color=teal,alpha=.17)
    a.step([0,.5,1,1.5,2],[0,.4,0,-.4,0],where='post',color=teal,lw=2)
    a.text(.75,.09,'$y_0-y_{-1}$',ha='center',color=teal)
    a.text(1.75,-.29,'$y_1-y_0$',ha='center',color=teal)
    finish(f,'architecture','The pair replaces the direct subtraction with −J(a − b) in the last integrator. The ordinary −r a remains. Retuning q and r compensates the local return.')


def transfer():
    f = sheet('The first decision is only part of the test',
              'Two reconstructions of Fig. 2   /   positive feedback magnitude under a subtracting summer   /   zero input for the pulse test')
    a = panel(f,[.079,.559,.388,.248],'A    Noise transfer','Magnitude  /  dB','Frequency  /  MHz')
    freq = np.geomspace(1,320,750)
    for name,h,c,ls in [('Analytic E1',candidate(),blue,'-'),('ODE fit',second(),teal,'--')]:
        vals = [db(response(h,.5,x*1e6)[0]) for x in freq]
        a.semilogx(freq,vals,color=c,ls=ls,label=name)
    marks(a,'ntf',label='Fig. 2 readings')
    a.set(xlim=(.9,350),ylim=(-92,20),xticks=[1,5,10,20,50,100,320],xticklabels=[1,5,10,20,50,100,320])
    a.legend(loc='upper left')
    a = panel(f,[.568,.559,.38,.248],'B    Agreement away from the notch','Model − reading  /  dB','Frequency  /  MHz')
    rows = [r for r in subset(points,series='ntf') if r['relation']!='upper_bound']
    x = v(rows,'x')
    a.bar(range(6),v(rows,'y_uncertainty')*2,bottom=-v(rows,'y_uncertainty'),color='#e9eff4',width=.85,label='Vertical reading range')
    for h,c,marker,label in [(candidate(),blue,'o','E1'),(second(),teal,'D','ODE fit')]:
        a.scatter(range(6),[db(response(h,.5,t*1e6)[0]) for t in x]-v(rows,'y'),color=c,marker=marker,label=label)
    a.axhline(0,color=soft,lw=.8)
    a.set(xticks=range(6),xticklabels=x.astype(int),ylim=(-1.65,2.1))
    a.legend(ncols=3,loc='upper left')
    p = read('pulse')
    a = panel(f,[.079,.149,.388,.25],'C    Residual after a unit DAC pulse',
              'Return − target  /  code','Lag  /  clocks')
    for k,c,label in [('area',orange,'Match isolated area'),('coupled',teal,'Retune coupled loop')]:
        a.plot(v(p,'k'),v(p,k),color=c,label=label)
    a.set(ylim=(-.20,.22),xlim=(0,63))
    a.legend(loc='upper right',ncols=2)
    a = panel(f,[.568,.149,.38,.25],'D    Signal transfer after changing the feedback',
              'Change from direct STF  /  dB','Input frequency  /  MHz')
    x = np.geomspace(.1,320,401)
    for h,c,label in [(candidate().physical(False),orange,'Match isolated area'),(candidate().physical(),teal,'Retune coupled loop')]:
        y = [db(response(h,.5,t*1e6)[1]/response(candidate(),.5,t*1e6)[1]) for t in x]
        a.semilogx(x,y,color=c,label=label)
    a.axvspan(.1,20,color=blue,alpha=.06)
    a.set(xlim=(.1,320))
    a.legend(loc='upper left')
    finish(f,'transfer','Bars show vertical reading error only. The null is clipped in the paper. C and D share E1 coefficients before the stated changes. The blue tint marks the signal band.')


def measurements():
    f = sheet('Where the measurements need more information',
              'Open circles are journal readings. A and B show zero-phase starts from rest. The digital filter and overload thresholds are unknown.')
    data = read('amplitude')
    direct = subset(data,clamp=0)
    a = panel(f,[.076,.56,.385,.25],'A    Level sweep at 3.68 MHz','SNR  /  dB','Input level  /  dB')
    for key,c,label in [('snr_db',blue,'Ideal loop'),('floor_snr_db',teal,'Fitted noise floor')]:
        a.plot(v(direct,'input_db'),v(direct,key),color=c,label=label)
    marks(a,'snr',label='Fig. 17')
    a.set(xlim=(-95,1),ylim=(-10,99))
    a.axhline(0,color=soft,lw=.8)
    a.legend(loc='upper left')
    b = panel(f,[.565,.56,.386,.25],'B    The knee depends on overload handling',
              'SNR  /  dB','Input level  /  dB')
    for rows,c,label in [(direct,blue,'No protection'),(subset(data,hold=1),orange,'C₂ held at zero')]:
        b.plot(v(rows,'input_db'),v(rows,'snr_db'),'.-',color=c,label=label,ms=4)
    marks(b,'snr',label='Fig. 17')
    b.set(xlim=(-5,0),ylim=(0,100))
    b.legend(loc='lower left',ncols=3,columnspacing=1)
    d = [r for r in subset(read('alias'),design='E1') if float(r['input_mhz'])<=37]
    for side, title, xlabel in [(0,'C    Conversion gain across the output band','Input frequency  /  MHz'),
                                 (1,'D    Folded lines from inputs above 20 MHz','Output alias frequency  /  MHz')]:
        a = panel(f,[.076+side*.489,.148,.385,.25],title,'Gain  /  dB',xlabel)
        rows = [r for r in d if not side or float(r['input_mhz'])>20]
        x = v(rows,'folded_mhz' if side else 'input_mhz')
        if not side:
            a.plot(x,v(rows,'raw_db'),ls=':',color=soft,label='CT + sampler')
        for key,c,label in [('wide_db',blue,'20 MHz FIR'),('early_db',teal,'19 MHz FIR')]:
            a.plot(x,v(rows,key),color=c,lw=1.65,label=label)
        marks(a,'alias' if side else 'signal',label='Fig. 18')
        a.set(xlim=(2.5,20.3) if side else (0,38),ylim=(-135,11))
        a.legend(loc='upper left' if side else 'lower left',ncols=2)
    finish(f,'measurements','A and B assume the same dB origin for the model and paper. Gaps indicate unresolved or escaped runs. C and D show pre-folding line gains, with input = 40 − alias in D.')


def spectra():
    f = sheet('A long transform can reveal a repeating code sequence',
              'Zero-phase examples   /   40 MS/s   /   20 MHz FIR   /   Kaiser β = 17   /   −4 dB relative to code peak   /   spectra referenced to integrated carrier power')
    data = read('bins')
    for i,(mhz,n,spread) in enumerate([(4,32768,1.),(16,2097152,1.5)]):
        a = panel(f,[.078+.487*i,.557,.385,.252],
                  f'{"AB"[i]}    {mhz} MHz input  ·  {n:,} output samples','dBc per bin','Frequency  /  MHz')
        rows = subset(data,tone_mhz=mhz,path='wide')
        x = v(rows,'center_mhz')
        a.plot(x,v(rows,'peak_dbc'),color=blue,lw=1.2,label='Model peaks')
        a.plot(x,v(rows,'noise_dbc'),color=teal,lw=.9,label='Model mean residual')
        # Carrier-adjusted line-top readings. Unknown ordinate is removed
        # assuming the same bin-power scaling and nominal tone frequency.
        anchors = subset(points,series='fft'+str(mhz))
        top = max(v(anchors,'y'))
        marks(a,'fft'+str(mhz),top+3.845,label='Line tops')
        a.axhline(-76-10*np.log10(n/2),ls='--',color=orange,lw=1.5,label='Flat 76 dB example')
        a.set(xlim=(-.15,20.3),ylim=(-251,5),xticks=np.arange(0,21,4),yticks=[0,-50,-100,-150,-200,-250])
        if not i:
            a.legend(loc='lower center',ncols=2)
        else:
            a.text(.045,.86,'65-sample output period\nafter settling',transform=a.transAxes,weight='bold')
    a = panel(f,[.078,.148,.385,.252],'C    Before decimation at 640 MHz','Peak  /  dBc per bin','Frequency  /  MHz')
    for mhz,c in [(16,teal),(4,blue)]:
        r = subset(data,tone_mhz=mhz,path='raw')
        a.scatter(v(r,'center_mhz'),v(r,'peak_dbc'),color=c,s=3,alpha=.78,label=f'{mhz} MHz')
    a.axvspan(0,20,color=blue,alpha=.08)
    a.set(xlim=(0,320),ylim=(-255,5))
    a.legend(loc='upper right',ncols=2,facecolor='white',frameon=True,framealpha=.95)
    a = panel(f,[.565,.148,.385,.252],'D    Upper sideband at 16 MHz',
              'Level  /  dB relative to carrier','Offset  /  kHz')
    pll, upper = subset(points,series='pll'), subset(points,series='upper')
    a.set_xscale('log')
    a.errorbar(v(pll,'x'),v(pll,'y')+20*np.log10(16/640)+10*np.log10(40e6/2**21),
               yerr=v(pll,'y_uncertainty'),fmt='s',color=blue,label='Fig. 14 scaled to bin power',capsize=3)
    a.errorbar(v(upper,'x'),v(upper,'y')+4.7-3.845,
               yerr=v(upper,'y_uncertainty')+1.5,fmt='o',mfc='white',color=ink,
               label='Fig. 16 inset estimate',capsize=3)
    a.set(xlim=(.65,1450),ylim=(-160,-101))
    a.legend(loc='upper right')
    finish(f,'spectra','A–C summarize 800 buckets per trace. Raw FFT lengths differ. Line tops assume power scaling. D assumes a common plotted reference and 19.07 Hz bins. See metrology for limits.')


def sensitivities():
    f = sheet('Four hundred femtoseconds can mean different things',
              'Illustrative timing study   /   4 MHz at −4 dB   /   400 fs RMS including settling   /   points show means and whiskers show four-seed ranges',6.6)
    a = panel(f,[.19,.21,.745,.55],'SNDR in the 20 MHz band','','SNDR  /  dB')
    a.grid(False)
    a.grid(axis='x')
    r = read('jitter_summary')
    order = ['quiet','aperture','edge','shared','slow_edge','slow_shared']
    for n,c,offset in [(32768,blue,-.10),(131072,teal,.10)]:
        rows = [one(r,model=k,n=n) for k in order]
        x = v(rows,'mean_db')
        a.errorbar(x,np.arange(6)+offset,xerr=[x-v(rows,'low_db'),v(rows,'high_db')-x],
                   fmt='o',ms=7,capsize=4,color=c,label=f'{n:,} clocks')
    a.set(yticks=np.arange(6),yticklabels=['Quiet reference','Aperture only','DAC edges only','Aperture + edges',
                                            'Slow DAC edges','Slow shared clock'],ylim=(5.6,-.6),xlim=(85.55,88.83))
    a.legend(loc='upper left')
    finish(f,'jitter','Fast offsets are independent across clocks. Slow offsets use a pole at 0.995. Shared offsets are identical at the aperture and DAC edge. All cases use the direct model.')


if __name__=='__main__':
    delays()
    architecture()
    transfer()
    measurements()
    spectra()
    sensitivities()
    from explorer import build
    build()
