/* Retuned E1 pair. Times in nominal clocks. The virtual state at n has
   applied all earlier main and copy transitions but not the copy due at n.
   The observation includes exactly the fraction of this copy already seen.
   No switch protection. See docs/phase-iv-timing.md. */
#include <math.h>
#include <stddef.h>

static double sinc(double u) { return u == 0.0 ? 1.0 : sin(u)/u; }

long edges(long N, const double *m, const double *g, const double *time,
           const double *forced, double *out, double *trace, double *peak) {
    const double p=g[0], q=g[1], r=g[2], w=g[3], j=g[4], om=g[5], A=g[6], phi=g[7];
    double x[3]={0}, prev=0, older=0;
    for (long n=0; n<N; ++n) {
        const double main=time[3*n], copy=time[3*n+1], e=time[3*n+2];
        const double a=om*n+phi, s=A*sin(a), c=A*cos(a);
        /* Taylor evaluation of x3 on the old-copy branch. |e| <= .01 */
        double v=x[2], t=1;
        double u=x[1]+q*x[0]-r*prev-j*(prev-older);
        double z=p*x[0]-w*w*x[2]+q*(s-prev);
        double d=s-prev, ud=om*c, vd=om*s;
        for (int k=1;k<=8;++k) {
            t*=e/k; v+=t*u;
            double h=p*d-w*w*u+q*ud;
            u=z; z=h; d=ud; ud=-om*vd; vd=om*d;
        }
        if (e>copy) v+=j*(prev-older)*sin(w*(e-copy))/w;
        double code=forced ? forced[n] : (2*fmax(-7.,fmin(8.,floor(v*7.5)+1.))-1)/15.;
        out[n]=code;
        if (trace) {
            for(int i=0;i<3;++i) trace[4*n+i]=x[i];
            trace[4*n+3]=v;
        }
        double y[3];
        for (int i=0; i<3; ++i) {
            const double *b=m+8*i;
            y[i]=b[0]*x[0]+b[1]*x[1]+b[2]*x[2]+b[3]*prev+b[4]*code+b[5]*s+b[6]*c;
        }
        /* Integrate the shifted rectangular differences, with orientation.
           Both edges of a physical DAC and their late tails are accounted for
           by their own successive word changes. */
        if (main) {
            const double amp=main*(code-prev), h=w*main/2, b=w*.5-h, f=sinc(h);
            const double R=r+j;
            y[0]+=amp;
            y[1]+=amp*((p-w*w*R)*sin(b)*f/w+q*(cos(b)*f-1));
            y[2]+=amp*(p/(w*w)+f*((R-p/(w*w))*cos(b)+q*sin(b)/w));
        }
        if (copy) {
            const double h=w*copy/2, amp=copy*j*(prev-older)*sinc(h);
            y[1]+=amp*w*sin(w-h);
            y[2]-=amp*cos(w-h);
        }
        older=prev; prev=code;
        for (int i=0;i<3;++i) {
            x[i]=y[i];
            if (!isfinite(x[i])) return -1;
            if (fabs(x[i])>peak[i]) peak[i]=fabs(x[i]);
        }
        if (!forced && (peak[0]>32 || peak[1]>32 || peak[2]>32)) return n+1;
    }
    return N;
}
