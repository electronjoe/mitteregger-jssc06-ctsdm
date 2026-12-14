// Sampled C2 protection. See shield.py for the clock map, table and event formats.
// All products are integer multiples of 1/K^2, rounded once per state per half.
// Requires a C compiler with __int128 (e.g. GCC or Clang).
#include <stdint.h>
#include <stdlib.h>
#include <limits.h>

typedef int64_t I;
typedef __int128 W;
#define K ((I)30 << 50)
#define GUARD (32*K)
#define LSB (K/15)
#define LIMIT (16*LSB)
enum Mode { OFF, ENDPOINT, HOLD, FINITE };
enum Stat {
    STOP, TRIP, ACT2, TRIPS, RELEASES, CLOSED2, PENDING, OVER, FIRST_OVER,
    PEAK1, PEAK2, PEAK3, PEAKV, MID1, MID2, MID3,
    CUT_MIN, CUT_N, SENSE_MIN, SENSE_N, END_CLOSED, END_PENDING,
    NSTAT
};

static inline I nearest(W num, I den) {
    return num >= 0 ? (num+den/2)/den : -((-num+den/2)/den);
}
static inline I mag(I a) { return a < 0 ? -a : a; }
static inline void peak(I *s, I a) { if (mag(a) > *s) *s = mag(a); }
static inline void margin(I *s, I a, int n) {
    if (mag(a) < s[0]) { s[0] = mag(a); s[1] = n; }
}
static inline int word(I v) {
    if (v < -14*LSB) return -15;
    if (v >= 14*LSB) return 15;
    return 2*((v+14*LSB)/(2*LSB))-13;
}
// Matrix columns x1, x2, x3, a, b, u_sin, u_cos.
static inline I dot(const I *row, const I *x) {
    W z = 0;
    for (int i=0; i<7; ++i) z += (W)row[i]*x[i];
    return nearest(z, K);
}

// 'events' covers completed clocks. Optional trace contains the specified slice.
// Number returned is the count of completed clocks or -1 on an invalid ABI.
int shield(const I *spec, const I *map, const I *drive, const int8_t *force,
           I *s, int8_t *events, double *trace) {
    const int H = spec[0], length = H+spec[1], ramp = spec[2], period = spec[3];
    const int mode = spec[4], sensor = spec[5], delay2 = spec[6], dwell2 = spec[7];
    const I high = spec[8], low = spec[9], D = spec[10], pre = spec[11];
    const int begin = spec[12], end = spec[13];
    if (spec[14] != K || spec[15] != NSTAT || spec[16] != 21) return -1;
    int p = pre, sum = 0, due = -1, on = -1;
    I y = 0, z = 0;
    for (int k=0; k<NSTAT; ++k) s[k]=0;
    s[STOP]=s[TRIP]=s[ACT2]=s[FIRST_OVER]=s[CUT_N]=s[SENSE_N]=-1;
    s[CUT_MIN]=s[SENSE_MIN]=INT64_MAX;
    for (int n=0; n<=length; ++n) {
        const int idx = n>=H && !force && events ? ramp+period+(n-H)%period :
                        (n<ramp ? n : ramp+(n-ramp)%period);
        const I *u = drive+3*idx;
        // The initial half-word is included even for a non-idle prehistory.
        const I x = u[0]+(2*sum+p-pre)*(K/30);
        if (n<=H) {
            peak(s+PEAK1,x); peak(s+PEAK2,y); peak(s+PEAK3,z);
            s[END_CLOSED] = on>=0;
            s[END_PENDING] = due>=0;
        }
        if (mag(x)>GUARD || mag(y)>GUARD || mag(z)>GUARD) {
            s[STOP]=n;
            return n;
        }
        if (n==length) return n;
        const I v = z-nearest((W)D*p,15), a = sensor==0 ? y : sensor==1 ? z : v;
        const int j = force ? force[3*n] : word(v);
        const int excursion = mag(v)>LIMIT, observe = n<H, t=2*n;
        int first=0, second=0, trip=0, release=0, reset=0, pending=0;
        if (force) {
            first=force[3*n+1];
            second=force[3*n+2];
        } else if (mode==FINITE) {
            if (on>=0) {
                if (t-on >= dwell2) {
                    if (observe) margin(s+SENSE_MIN,mag(a)-low,n);
                    if (mag(a)<=low) { on=-1; release=1; }
                }
            } else if (due<0) {
                if (observe) margin(s+SENSE_MIN,mag(a)-high,n);
                if (mag(a)>high) { trip=1; due=t+delay2; }
            }
            pending = due>t;
            if (due>=0 && due<=t+1) {
                on=due;
                if (observe && s[ACT2]<0) s[ACT2]=on;
                due=-1;
            }
            first=on>=0 && on<=t;
            second=on>=0;
        } else if (mode!=OFF) {
            if (observe) margin(s+SENSE_MIN,mag(a)-high,n);
            reset=trip=mag(a)>high;
            first=second=(mode==HOLD && reset);
            if (observe && reset && s[ACT2]<0) s[ACT2]=t;
        }
        if (observe) {
            peak(s+PEAKV,v);
            if (n && !force) {
                if (j > -15) margin(s+CUT_MIN,v-(j-1)*LSB,n);
                if (j <  15) margin(s+CUT_MIN,v-(j+1)*LSB,n);
            }
            if (excursion && s[FIRST_OVER]<0) s[FIRST_OVER]=n;
            if (trip && s[TRIP]<0) s[TRIP]=n;
            s[OVER]+=excursion;
            s[TRIPS]+=trip;
            s[RELEASES]+=release;
            s[CLOSED2]+=first+second;
            s[PENDING]+=pending;
        }
        const int flags=first+2*second+4*pending+8*excursion+16*trip+32*release+64*reset;
        if (events) {
            events[2*n]=j;
            events[2*n+1]=flags;
        }
        const I left[]={x,reset ? 0 : y,z,p*LSB,p*LSB,u[1],u[2]};
        const I *l = map+35*first;
        const I mid[]={dot(l,left),dot(l+7,left),dot(l+14,left),
                       j*LSB,p*LSB,dot(l+21,left),dot(l+28,left)};
        if (observe) {
            peak(s+MID1,mid[0]); peak(s+MID2,mid[1]); peak(s+MID3,mid[2]);
        }
        const I *r = map+35*second;
        const I yn=dot(r+7,mid), zn=dot(r+14,mid);
        if (n>=begin && n<end) {
            double *o=trace+21*(n-begin);
            const I values[]={x,y,z,v,a,left[1],mid[0],mid[1],mid[2],
                              dot(r,mid),yn,zn,reset ? 0 : yn,u[1],u[2]};
            for (int i=0;i<15;++i) o[i]=(double)values[i]/K;
            o[15]=n; o[16]=p; o[17]=j; o[18]=flags; o[19]=due; o[20]=on;
        }
        sum-=j;
        p=j;
        y=reset ? 0 : yn;
        z=zn;
    }
    return -1;
}

// Optional diagnostics, independent of the decision path. Starting at saved half
// endpoints, refine only intervals that could improve an extremum or contain the
// first threshold contact. These binary64 interpolation checks are numerical.
#include <math.h>
#define DEPTH 19
#define PEAK_TOL 1.e-5
#define CONTACT_EPS 1.e-11

typedef struct {
    const double *coef; // p,q,r,w2,d,j,decay,cos(w_in/2),sin(w_in/2)
    const double *flows;
    double *peaks, *cross;
    int tests;
} Dense;

static double magnitude(const double *x, int k, double d) {
    return fabs(k==3 ? x[2]-d*x[4] : x[k]);
}

static void refine(Dense *g, int mode, double t, double h, int depth,
                   const double *x, const double *z) {
    const double *c=g->coef;
    double p=c[0], q=c[1], r=c[2], w2=c[3], d=c[4], j=c[5], rate=mode*c[6];
    // Bounds on a smooth arc using |u| <= 1.2 and |u'| <= .048.
    // Forward decay is nonexpanding. Eliminate M3 from the M2 inequality.
    double du=1.2+fabs(x[3]), M1=fabs(x[0])+h*du;
    double B=q*M1+fabs((r+j)*x[3]-j*x[4]);
    double M2=(fabs(x[1])+h*(p*M1+w2*(fabs(x[2])+h*B)))/(1-h*h*w2);
    double M3=fabs(x[2])+h*(B+M2), source=p*M1+w2*M3;
    double v2=source+rate*M2;
    double scale=h*h/8;
    double err[]={.048*scale,(p*du+w2*(B+M2)+rate*v2)*scale,
                  (q*du+v2)*scale, (q*du+v2)*scale};
    int again=0;
    double upper[4];
    for (int k=0; k<4; ++k) {
        double m=fmax(magnitude(x,k,d),magnitude(z,k,d));
        if (m>g->peaks[k]) g->peaks[k]=m;
        upper[k]=m+err[k];
        // A closed monotone leak cannot push |x2| above max(start,source/rate).
        if (k==1 && rate>0) upper[k]=fmin(upper[k],fmax(fabs(x[1]),source/rate));
        if (upper[k]>g->peaks[k]+PEAK_TOL) {
            if (depth==DEPTH) g->peaks[4]+=1;
            else again=1;
        }
    }
    for (int i=0; i<g->tests; ++i) {
        double *o=g->cross+5*i;
        int k=(int)o[0];
        if (o[2] || upper[k]<o[1]-CONTACT_EPS) continue;
        double a=magnitude(x,k,d)-o[1], b=magnitude(z,k,d)-o[1];
        if (a>CONTACT_EPS) {
            o[2]=2; o[3]=o[4]=t;  // jump to outside the band
        } else if (depth==DEPTH) {
            o[2]=(a < -CONTACT_EPS && b>CONTACT_EPS) ? 1 : 3;
            o[3]=t; o[4]=t+h;
        } else again=1;
    }
    if (!again) return;
    double m[7];
    const double *f=g->flows+49*(DEPTH*mode+depth);
    for (int i=0; i<7; ++i) {
        m[i]=0;
        for (int k=0; k<7; ++k) m[i]+=f[7*i+k]*x[k];
    }
    refine(g,mode,t,h/2,depth+1,x,m);
    refine(g,mode,t+h/2,h/2,depth+1,m,z);
}

int shield_dense(int n, const double *trace, const double *coef, const double *flows,
                 double *peaks, int tests, double *cross, int depth) {
    if (depth!=DEPTH) return -1;
    Dense g={coef,flows,peaks,cross,tests};
    for (int i=0; i<n; ++i) {
        const double *a=trace+21*i;
        const int flags=(int)a[18];
        if (flags&64) return -2;
        const double p=a[16]/15., j=a[17]/15.;
        double x[]={a[0],a[1],a[2],p,p,a[13],a[14]};
        double m[]={a[6],a[7],a[8],j,p,a[13]*coef[7]+a[14]*coef[8],
                    a[14]*coef[7]-a[13]*coef[8]};
        double z[]={a[9],a[10],a[11],j,p,0,0};
        refine(&g, flags&1, a[15], .5, 0, x, m);
        refine(&g, (flags>>1)&1, a[15]+.5, .5, 0, m, z);
    }
    return 0;
}
