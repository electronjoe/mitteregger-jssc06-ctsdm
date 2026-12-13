"""Dense quadrature and finite horizon stress of all reported smooth-input bounds.
The reference uses no checker functions and does not account for interval width.
"""
import json
from fractions import Fraction as Q
import numpy as np
from scipy.linalg import expm

def read(fname):
    with open('results/'+fname+'.json') as f:
        return json.load(f)
e1=read('exact_baseline')['loop']
rpt=read('joint')
def value(n): return float(Q(n))

def calc(design,c0):
    p,q,r,w2,d=[e1[x] for x in ('c','b','a','w2','r')]
    k=1/c0
    j=0.
    if design!='direct':
        w=np.sqrt(w2)
        q+=d*w2
        r-=d*w*np.tan(w/4)
        j=d*w/np.sin(w/2)*(k if design=='coupled' else 1)
        d=0.

    # Original X coordinates throughout dynamic calculation
    M=k*np.array([[0.,0,0],[p,0,-w2],[q,1,0]])
    U=np.zeros((7,7))
    U[:3,:3]=M
    U[:3,3:]=[[-k,0,k,0],[0,0,0,0],[-k*r-j,j,0,0]]
    U[5,6]=1
    H=expm(U*.5)
    F=H@H
    C=np.array([0.,0.,1.,-d])
    B=np.r_[H[:3,3],1.]
    A=np.zeros((4,4))
    A[:3,:3]=F[:3,:3]
    A[:3,3]=H[:3,:3]@H[:3,3:5].sum(axis=1)+H[:3,4]
    A+=np.outer(B,C)
    x10=w2*(1+d)/p
    dc=np.r_[x10,r-q*x10,1+d,1.]
    assert max(abs(A@dc+np.r_[F[:3,5],0]-dc)) < 1e-12
    slope_row=np.array([q*k,k,0.,-k*r])
    P=np.vstack([np.diag([1/k,k,1.,1.]),C,C-[0.,0.,0.,1.],slope_row])
    rows=[P]
    for _ in range(79):
        rows.append(rows[-1]@A)
    rows=np.array(rows)
    assert np.abs(rows[-1]).max() < 1e-18
    out={'error':np.abs(rows@B).sum(axis=0)}
    # Closed form input step from M^3=-(k*w)^2 M
    W=k*np.sqrt(w2)
    t=np.linspace(0.,1.,513)[:,None]
    J=np.array([k,0.,0.])
    R=t*J + 2*(np.sin(t*W/2)/W)**2*(M@J)+(t*W-np.sin(t*W))/W**3*(M@M@J)
    R=np.column_stack((R,np.zeros(len(t))))-dc
    out['slew']=np.abs(rows.reshape(-1,4)@R.T).reshape(len(rows),7,-1).sum(axis=0)
    out['slew']=np.trapezoid(out['slew'], t[:,0], axis=-1)

    # Both signs of each edge, max independently over lags
    D=2/1562.5
    pulse=[]
    for s in (-D,0.,D):
        X1=expm(U*(.5-s))[:3,3]-H[:3,3]
        C1=expm(U*max(-s,0))[:3,4]
        C2=expm(U*(1.-max(s,0)))[:3,4]-F[:3,4]
        main=rows[:,:,:3]@X1
        copy=rows[:,:,:3]@C1
        copy[1:]+=rows[:-1,:,:3]@C2
        pulse.append([main,copy])
    alpha,beta=np.array(pulse).transpose(1,0,2,3)
    out['main']=np.max(abs(alpha),axis=0).sum(axis=0)
    out['independent']=np.max(abs(alpha[:,None]+beta[None,:]),axis=(0,1)).sum(axis=0)
    out['common']=np.max(abs(alpha+beta),axis=0).sum(axis=0)
    out['exact']=np.zeros(7)
    out['copy']=np.max(abs(beta),axis=0).sum(axis=0)
    out['copy_early']=np.abs(beta[0]).sum(axis=0)
    out['copy_late']=np.abs(beta[2]).sum(axis=0)

    # Worst possible aperture under a projected slope constraint and an
    # independent jump. Compute by support function of a box intersected
    # with a strip. Both signs; allowing the old copy for the whole window.
    # Integrated ramp applies to constant derivative of either sign.
    Ap=[]
    for sign in [-1,1]:
        G=expm(U*sign*D)
        f=np.r_[G[2,:3]-[0,0,1],G[2,3]+G[2,4]]
        b=slope_row
        lam=np.r_[0.,f[b!=0]/b[b!=0]]
        Ap.append((abs(lam),abs(f-lam[:,None]*b),abs(G[2,4]),abs(G[2,6])))
    # Independent projected aperture at a given jump budget.
    def aperture(box,slope,jump,rate):
        zbox=box*np.array([k,1/k,1.,1.])
        return max((lam*slope+rem@zbox).min()+jb*jump+vb*rate
                   for lam,rem,jb,vb in Ap)
    out['aperture']=aperture
    return out

def point(row,g):
    eta=value(row['eta'])
    box=np.array(list(map(value,row['box'])))
    peak,slew=map(value,(row['peak'],row['slew']))
    for i in range(15 if row['jump_policy']=='rails' else 1,16):
        jump=2*i/15
        val=g['error']*(1/15+eta) + g['slew']*slew + g[row['edge_policy']]*jump
        ap=0.
        if row['moving_sample']:
            # A few iterations close the aperture over actual point gains
            for _ in range(14):
                ap=g['aperture'](box,val[6]+ap*g['error'][6],jump,slew)
        val+=ap*g['error']
        if val[5]+1/15+eta+ap < jump+2/15: break
    return np.r_[val[:4],val[4]+peak+ap+eta,jump,ap]

for design in ('direct','coupled','held'):
    nom=calc(design,1)
    print(design,'nominal rail timing', {k:round(2*nom[k][4],8) for k in ('main','common','independent','copy','copy_early','copy_late')},flush=True)
    cells=[calc(design,1/k) for k in np.linspace(50/51,50/49,321)]
    for i,row in enumerate(rpt['rows']):
        if row['design']!=design: continue
        abc=[nom] if row['k_cells']==1 else cells
        ub=np.array([value(row['upper'][s]) for s in ('z1','z2','z3','z4','flash_plus_eta','jump','aperture')])
        pts=np.array([point(row,g) for g in abc])
        d=ub-pts.max(axis=0)
        print(i, row['status'], 'peak %.9f'%(pts[:,4].max()), 'gap %.9g'%d[4], 'state gap %.9g'%min(d[:4]),'jump %.3g'%d[5],'ap gap %.9g'%d[6], flush=True)
        assert min(d) > -1e-10,(i,d)
