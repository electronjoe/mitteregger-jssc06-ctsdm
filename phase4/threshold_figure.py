"""Draw sufficient threshold intervals and the matched restoration controls."""
import json
from .figures import D, OUT, INK, GRAY, BLUE, GREEN, ORANGE, BAND, col, read, start, finish


def draw():
    f=start(8.45,'04    /    DETECTION AND RETURN      •      TWO DIRECT-SUMMER STARTS',
            'Time to act is only the first test',
            'Each line spans a sufficient set of trigger thresholds. Open ends are excluded. Diamonds mark midpoints that crossed 32.')
    ax=f.add_axes([.19,.59,.745,.218])
    grid=json.loads((D/'thresholds.json').read_text())['grid']
    for i,item in enumerate(grid):
        lo,hi,mid=[item[k] for k in ('lower_inclusive','upper_exclusive','H')]
        y=8-i
        shade=GREEN if i==3 else BLUE
        ax.plot([lo,hi],[y,y],color=shade,lw=2)
        ax.scatter([lo,hi],[y,y],s=37,fc=[shade,'white'],ec=shade,lw=1.6,zorder=4)
        ax.scatter(mid,y,s=23,marker='D',color=ORANGE,zorder=5)
        if i in [0,2,3,6]:
            for x,side in [(lo,-1),(hi,1)]:
                ax.text(x+side*.39,y,f'{x:.3f}',va='center',ha='left' if side==1 else 'right',
                        color=INK,fontsize=10.5)
    ax.set(yticks=range(8,-1,-1),yticklabels=['0','½','1']*3,xlim=(-.5,31),ylim=(-.7,8.7))
    ax.set_xlabel('Normalized threshold for each sensor   •   closure delay shown in clocks')
    for y,label in zip((7,4,1),('State 2','State 3','Flash')):
        ax.text(-3.2,y,label,ha='right',va='center',weight='bold',color=INK)
    f.text(.047,.479,'Phase 2 at the end of the loud run',weight='bold',fontsize=14)
    f.text(.047,.439,'Input peak returns to 0.5 at clock zero. The shaded side shows the preceding 16 decisions.',color=GRAY)
    axes=[f.add_axes([.112,h,.843,.126]) for h in (.266,.107)]
    for a in axes:
        a.set(xlim=(-16,48),xticks=range(-16,49,8))
        a.axvspan(-16,0,color=BAND,lw=0)
        a.axvline(0,c=GRAY,ls=':',lw=1.2)
    data=[r for r in read('switch_samples') if r['segment']=='restore']
    for mode,color,ls,desc in [('CLEAN',GRAY,'--','Clean control'),('P029',ORANGE,':','Flash probe P029'),
                               ('E015',GREEN,'-','State 3 rule E015')]:
        rows=[r for r in data if r['policy']==mode]
        t=col(rows,'n')-2**21
        axes[0].plot(t,col(rows,'vc2_V')*1000,ls,c=color,label=desc,lw=2)
        axes[1].step(t,col(rows,'word')/15,where='post',linestyle=ls,c=color,lw=1.7)
    axes[0].set_ylabel('C₂ (mV)')
    axes[0].tick_params(labelbottom=False)
    axes[0].legend(loc='lower left',bbox_to_anchor=(.15,.94),ncol=3,fontsize=10)
    axes[1].set_ylabel('DAC word')
    axes[1].set_xlabel('Clocks from restoration at decision 2,097,152')
    finish(f,'windows','Only the lower-edge trials explored an early state trigger. Different word sequences can still meet the same quality limits.')


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    draw()
